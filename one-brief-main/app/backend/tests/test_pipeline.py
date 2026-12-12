"""End-to-end pipeline tests, running against the Gemini stub."""

import pytest

from services import pipeline

BRIEF_TEXT = (
    "we need a socail post for the Nutella promo next week, 30% off, target families, "
    "shop now, fun energetic feel"
)


async def test_health_reports_stub_mode(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["gemini"] == "stub"


def test_one_image_model_draws_everything():
    """Every image this app makes comes off the same model, and there is one setting saying so.

    The touch-up used to have a lighter model of its own. That reads as a saving until a frame
    comes out wrong and the first question — what drew this? — has two answers depending on
    which pass you are looking at. The second half of this test is the part that matters: it
    fails when someone adds a new image call with a model setting of its own, which is the only
    way the split can come back.
    """
    from core.config import Settings, settings

    assert settings.gemini_image_model == "models/gemini-3.1-flash-image"
    image_settings = [name for name in Settings.model_fields if "image_model" in name]
    assert image_settings == ["gemini_image_model"]


async def test_full_pipeline(client, brand, png_bytes):
    # --- Stages 4 + 5: reference library and Brand DNA ---
    upload = await client.post(
        f"/api/brands/{brand['id']}/references",
        files=[
            ("files", ("ref1.png", png_bytes((512, 512)), "image/png")),
            ("files", ("ref2.png", png_bytes((400, 500), (10, 80, 160)), "image/png")),
        ],
    )
    assert upload.status_code == 202
    assert len(upload.json()) == 2

    references = (await client.get(f"/api/brands/{brand['id']}/references")).json()
    assert all(r["analyzed"] for r in references), "background analysis should have run"
    assert references[0]["layout_archetype"]

    dna = (await client.get(f"/api/brands/{brand['id']}/dna")).json()
    assert dna["palette"]
    assert dna["version"] >= 1

    # --- Stage 8 supply: a real packshot ---
    product = await client.post(
        "/api/products",
        data={"brand_id": brand["id"], "name": "Nutella 750g"},
        files={"file": ("packshot.png", png_bytes((300, 600), (90, 50, 20)), "image/png")},
    )
    assert product.status_code == 201

    # --- Stage 1: brief input ---
    created = await client.post(
        "/api/briefs", json={"brand_id": brand["id"], "raw_text": BRIEF_TEXT}
    )
    assert created.status_code == 201
    brief_id = created.json()["id"]
    assert created.json()["status"] == "draft"

    # --- Stage 2: refinement ---
    refined = (await client.post(f"/api/briefs/{brief_id}/refine")).json()
    assert refined["status"] == "refined"
    assert refined["refined_text"]

    # --- Stage 3: structured extraction ---
    extracted = (await client.post(f"/api/briefs/{brief_id}/extract")).json()
    assert extracted["extraction"] is not None
    assert extracted["extraction"]["objective"]
    assert extracted["status"] in {"ready", "needs_input"}

    # --- Stage 6: matching ---
    matches = (await client.post(f"/api/briefs/{brief_id}/match")).json()
    assert len(matches) == 2
    assert matches[0]["score"] >= matches[1]["score"], "results must be ranked"
    contributed = {e for m in matches for e in m["contributes"]}
    assert "layout_archetype" in contributed, "every element should be sourced from a reference"

    # --- Stages 7 + 8: composition and packshot compositing ---
    compose = await client.post(f"/api/briefs/{brief_id}/compose", json={})
    assert compose.status_code == 202

    visual = (await client.get(f"/api/briefs/{brief_id}/visual")).json()
    assert visual["status"] == "composed", visual.get("error")
    assert visual["scene_image_asset_id"]
    assert visual["final_image_asset_id"]
    assert visual["final_image_asset_id"] != visual["scene_image_asset_id"], (
        "the final visual must differ from the scene — the packshot was composited in"
    )
    assert visual["product_anchor_bbox"]
    # The prompt has to reserve the product's space without ever describing it as a shape:
    # asked for a region, the image model draws a panel there and the packshot lands in a
    # visible box.
    prompt = visual["composition_prompt"]
    assert "THE GROUND IS CONTINUOUS" in prompt
    # The wording of the list differs depending on whether the offer block is the model's to
    # draw, but the ground carries no container either way.
    for shape in ("panel", "card", "tile", "window", "inset", "plate", "frame", "box"):
        assert f"no {shape}" in prompt or f" {shape}," in prompt, shape

    # Stage 6b decided the words before the artwork was rendered, and the prompt asks for
    # exactly those — nothing in the visual should be copy the image model made up.
    deck = visual["copy_deck"]
    assert deck["headline_lines"]
    assert deck["footer_line"]
    for headline in deck["headline_lines"]:
        assert f">> {headline}\n" in visual["composition_prompt"]

    # The finished visual is fetchable as an image
    asset = await client.get(f"/api/assets/{visual['final_image_asset_id']}")
    assert asset.status_code == 200
    assert asset.headers["content-type"] == "image/png"


# --- the offer the copy deck is allowed to typeset -------------------------------------


class FakeProduct:
    """Just enough Product for `_current_promotion`."""

    def __init__(self, name, promotion=None):
        self.name = name
        self.promotion = promotion or {}


IN_WINDOW = {"price": 7.99, "promotion_end": "2099-12-31T23:59:00"}
CLOSED = {"price": 7.99, "promotion_end": "2020-01-01T23:59:00"}


async def test_the_feed_is_reread_rather_than_trusting_a_stored_price(monkeypatch):
    """A Product row outlives the week its price was true for. Composing the same brief
    next Tuesday must typeset next Tuesday's price."""
    from services import packshot_sourcing, pipeline

    async def fresh(name, promo_date=None):
        return {"price": 6.49, "promotion_end": "2099-12-31T23:59:00"}

    monkeypatch.setattr(packshot_sourcing, "promotion_for", fresh)
    promotion = await pipeline._current_promotion(FakeProduct("Ceafă", IN_WINDOW))
    assert promotion["price"] == 6.49, "the live feed outranks what was stored"


async def test_an_expired_price_is_dropped_rather_than_typeset(monkeypatch):
    """An empty price lockup is a visible gap someone fixes before sign-off. A week-old
    price is a wrong number typeset at full confidence and shipped."""
    from services import packshot_sourcing, pipeline

    async def miss(name, promo_date=None):
        return None

    monkeypatch.setattr(packshot_sourcing, "promotion_for", miss)
    assert await pipeline._current_promotion(FakeProduct("Ceafă", CLOSED)) is None


async def test_a_still_valid_stored_price_survives_a_feed_outage(monkeypatch):
    from services import packshot_sourcing, pipeline

    async def miss(name, promo_date=None):
        return None

    monkeypatch.setattr(packshot_sourcing, "promotion_for", miss)
    promotion = await pipeline._current_promotion(FakeProduct("Ceafă", IN_WINDOW))
    assert promotion["price"] == 7.99


async def test_a_failing_feed_costs_the_price_not_the_brief(monkeypatch):
    from services import packshot_sourcing, pipeline

    async def explode(name, promo_date=None):
        raise ConnectionError("feed down")

    monkeypatch.setattr(packshot_sourcing, "promotion_for", explode)
    assert await pipeline._current_promotion(FakeProduct("Ceafă")) is None


async def test_no_product_means_no_promotion():
    from services import pipeline

    assert await pipeline._current_promotion(None) is None


async def test_extraction_raises_questions_instead_of_inventing(client, brand):
    """A brief missing most fields must produce nulls + questions, never guesses."""
    created = await client.post(
        "/api/briefs", json={"brand_id": brand["id"], "raw_text": "make something nice"}
    )
    brief_id = created.json()["id"]
    await client.post(f"/api/briefs/{brief_id}/refine")
    result = (await client.post(f"/api/briefs/{brief_id}/extract")).json()

    extraction = result["extraction"]
    assert result["status"] == "needs_input"
    assert extraction["open_questions"], "undetermined fields must raise questions"
    # Anything unanswered stays null rather than being filled with a plausible guess.
    assert extraction["channel"] is None
    assert extraction["cta"] is None


async def test_two_extractions_of_the_same_brief_do_not_collide(client, brand, monkeypatch):
    """A second ⌘↵ while the first run is in flight used to 500 on the unique key — after
    the model call had already done all the work. Stage 3 keeps one row per brief, so the
    second writer folds into it rather than inserting a duplicate."""
    import asyncio

    from services import gemini_text

    original = gemini_text.extract_brief

    async def slow(refined_text, answers=None):
        # Hold both requests open past each other's read of the row, which is what the
        # real model call does for seconds at a time.
        await asyncio.sleep(0.05)
        return await original(refined_text, answers)

    monkeypatch.setattr(gemini_text, "extract_brief", slow)

    created = await client.post(
        "/api/briefs", json={"brand_id": brand["id"], "raw_text": BRIEF_TEXT}
    )
    brief_id = created.json()["id"]
    await client.post(f"/api/briefs/{brief_id}/refine")

    first, second = await asyncio.gather(
        client.post(f"/api/briefs/{brief_id}/extract"),
        client.post(f"/api/briefs/{brief_id}/extract"),
    )

    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert (await client.get(f"/api/briefs/{brief_id}")).json()["extraction"] is not None


async def test_answering_questions_resolves_them(client, brand):
    created = await client.post(
        "/api/briefs", json={"brand_id": brand["id"], "raw_text": "make something nice"}
    )
    brief_id = created.json()["id"]
    await client.post(f"/api/briefs/{brief_id}/refine")
    before = (await client.post(f"/api/briefs/{brief_id}/extract")).json()
    questions = before["extraction"]["open_questions"]
    assert questions

    answered = await client.post(
        f"/api/briefs/{brief_id}/answers",
        json={"answers": {questions[0]: "Social, 1:1, in English"}},
    )
    after = answered.json()
    assert len(after["extraction"]["open_questions"]) < len(questions)
    assert after["extraction"]["answers"][questions[0]] == "Social, 1:1, in English"


async def test_compose_before_match_is_rejected(client, brand):
    created = await client.post(
        "/api/briefs", json={"brand_id": brand["id"], "raw_text": BRIEF_TEXT}
    )
    brief_id = created.json()["id"]
    response = await client.post(f"/api/briefs/{brief_id}/compose", json={})
    assert response.status_code == 409


async def test_match_before_extract_is_rejected(client, brand):
    created = await client.post(
        "/api/briefs", json={"brand_id": brand["id"], "raw_text": BRIEF_TEXT}
    )
    response = await client.post(f"/api/briefs/{created.json()['id']}/match")
    assert response.status_code == 409


async def test_brief_for_unknown_brand_is_rejected(client):
    response = await client.post(
        "/api/briefs", json={"brand_id": "does-not-exist", "raw_text": "hello"}
    )
    assert response.status_code == 404


@pytest.mark.parametrize("content_type", ["text/plain", "application/pdf"])
async def test_non_image_uploads_are_rejected(client, brand, content_type):
    response = await client.post(
        f"/api/brands/{brand['id']}/references",
        files=[("files", ("notes.txt", b"not an image", content_type))],
    )
    assert response.status_code == 415


# --- what the workspace is told about where the job has got to ---------------------------


def test_progress_counts_only_the_steps_this_run_has():
    """Counted against all six, a composition with nothing to composite stalls the bar.

    `anchor`, `composite` and `preflight` all live inside the `will_composite` branch of
    `_compose_one_format`, so a brief with no photograph — or one where the marketer chose to
    have the product rendered — finishes at the layout. Reported as "3 of 6", the workspace sat
    at 42% with three cards greyed out as still to come for a job that had already returned.
    """
    every = pipeline._active_steps(True)
    assert [name for name, _ in pipeline.COMPOSE_STEPS] == list(every)

    layout_only = pipeline._active_steps(False)
    assert layout_only == ("packshot", "copy", "scene")

    finished = pipeline._progress("scene", steps=layout_only)
    assert finished["index"] == 3
    assert finished["total"] == 3
    assert finished["steps"] == ["packshot", "copy", "scene"]

    # And with a packshot coming, nothing changes from what it used to report.
    mid = pipeline._progress("anchor", steps=every)
    assert (mid["index"], mid["total"]) == (4, 6)


def test_progress_still_names_the_step_it_was_given():
    """The label is the step's, not the position's — the workspace splits it on the dash."""
    detailed = pipeline._progress("scene", "render 2 of 3", pipeline._active_steps(False))
    assert detailed["step"] == "scene"
    assert detailed["label"] == "Rendering the layout — render 2 of 3"
