"""One brief, several deliverables.

A retailer does not want a campaign, it wants the campaign as a square, a story, a site hero
and a leaflet page. Those are not crops of one another — a story cropped from a square loses
its headline — so each is rendered, reviewed and composited for its own frame.

What must NOT vary between them is the campaign itself. The idea, the words and the packshot
are decided once, before any of them start: deciding them per format would triple the model
calls and let the square and the story go out with different headlines, which is worse than
either of them being wrong.
"""

import pytest

from services import formats
from services.pipeline import _wanted_formats

BRIEF_TEXT = """
Pepene roșu românesc la 1,99 lei/kg, reducere de sezon.
Post social 1:1 pentru familii. Perioada 22 iulie - 4 august.
"""


@pytest.fixture
async def matched(client, brand, png_bytes):
    """A brief taken as far as stage 6, ready to compose."""
    await client.post(
        "/api/products",
        data={"brand_id": brand["id"], "name": "Pepene roșu românesc"},
        files={"file": ("packshot.png", png_bytes((400, 400), (20, 150, 60)), "image/png")},
    )
    await client.post(
        f"/api/brands/{brand['id']}/references",
        files=[("files", ("ref.png", png_bytes((512, 512)), "image/png"))],
    )
    brief_id = (
        await client.post("/api/briefs", json={"brand_id": brand["id"], "raw_text": BRIEF_TEXT})
    ).json()["id"]
    await client.post(f"/api/briefs/{brief_id}/extract")
    await client.post(f"/api/briefs/{brief_id}/match")
    return brief_id


# --- which formats get rendered --------------------------------------------------------


@pytest.mark.parametrize(
    ("requested", "brief_format", "expected"),
    [
        (None, "1:1", ["1:1"]),
        (["9:16"], "1:1", ["1:1", "9:16"]),
        # The brief's own format is what the marketer described and what the references were
        # ranked against. Asking for a story must not silently drop it.
        (["9:16"], "16:9", ["9:16", "16:9"]),
        # Placement names, not just ratios.
        (["hero desktop", "newsletter"], "1:1", ["1:1", "21:9", "5:4"]),
        # Duplicates and the brief's own format asked for again collapse.
        (["1:1", "1:1", "9:16"], "1:1", ["1:1", "9:16"]),
        # Unrecognisable names are dropped here; the endpoint rejects them before this.
        (["carrier pigeon"], "1:1", ["1:1"]),
        (None, None, ["1:1"]),
    ],
)
def test_which_formats_a_compose_covers(requested, brief_format, expected):
    assert sorted(_wanted_formats(requested, brief_format)) == sorted(expected)


def test_the_order_is_the_studios_own(monkeypatch):
    """So the gallery reads square, banner, portrait, story — not whatever order the
    marketer happened to tick the boxes in."""
    wanted = _wanted_formats(["9:16", "3:2", "1.91:1"], "1:1")

    assert wanted == [ratio for ratio in formats.SPECS if ratio in wanted]


# --- through the API -------------------------------------------------------------------


async def test_a_visual_comes_back_for_every_requested_format(client, matched):
    response = await client.post(
        f"/api/briefs/{matched}/compose", json={"formats": ["9:16", "hero desktop"]}
    )
    assert response.status_code == 202

    visuals = (await client.get(f"/api/briefs/{matched}/visuals")).json()

    # In the studio's own format order, not the order they were asked for.
    assert [v["format"] for v in visuals] == ["1:1", "9:16", "21:9"]
    assert all(v["status"] == "composed" for v in visuals), [v["error"] for v in visuals]


async def test_each_format_is_delivered_at_its_own_published_size(client, matched):
    import io

    from PIL import Image

    from core import storage

    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16", "4:5"]})

    for visual in (await client.get(f"/api/briefs/{matched}/visuals")).json():
        spec = formats.spec_for(visual["format"])
        data = storage.get(visual["final_image_asset_id"])
        assert Image.open(io.BytesIO(data)).size == (spec.width, spec.height), visual["format"]


async def test_the_campaign_is_the_same_in_every_format(client, matched):
    """The frame changes. The idea, the words and the match do not."""
    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16", "4:5"]})

    visuals = (await client.get(f"/api/briefs/{matched}/visuals")).json()

    assert len({v["concept"]["hook"] for v in visuals}) == 1, "one campaign, one idea"
    assert len({tuple(v["copy_deck"]["headline_lines"]) for v in visuals}) == 1, "one headline"
    assert len({tuple(v["matched_reference_ids"]) for v in visuals}) == 1, "one match"


async def test_the_prompts_differ_because_the_frames_do(client, matched):
    """Same words, different layout instruction — which is the whole reason these are
    rendered separately rather than cropped."""
    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16"]})

    prompts = {
        v["format"]: v["composition_prompt"]
        for v in (await client.get(f"/api/briefs/{matched}/visuals")).json()
    }

    assert prompts["1:1"] != prompts["9:16"]
    assert "1:1" in prompts["1:1"] or "square" in prompts["1:1"].lower()


async def test_recomposing_overwrites_a_format_rather_than_adding_another(client, matched):
    """Otherwise the gallery fills up with every attempt anyone ever made at the same asset."""
    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16"]})
    first = (await client.get(f"/api/briefs/{matched}/visuals")).json()

    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16"]})
    second = (await client.get(f"/api/briefs/{matched}/visuals")).json()

    assert len(second) == len(first) == 2
    assert {v["id"] for v in second} == {v["id"] for v in first}, "the same rows, rewritten"


async def test_asking_for_a_new_format_keeps_the_ones_already_rendered(client, matched):
    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16"]})
    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["4:5"]})

    visuals = (await client.get(f"/api/briefs/{matched}/visuals")).json()

    assert {v["format"] for v in visuals} == {"1:1", "9:16", "4:5"}


async def test_the_single_visual_view_still_returns_the_briefs_own_format(client, matched):
    """The workspace is built around one visual, and the one it means is the one the brief
    asked for — not whichever row happens to sort first."""
    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16", "21:9"]})

    visual = (await client.get(f"/api/briefs/{matched}/visual")).json()

    assert visual["format"] == "1:1"


async def test_an_unknown_format_is_refused_before_anything_renders(client, matched):
    response = await client.post(
        f"/api/briefs/{matched}/compose", json={"formats": ["A4 print", "9:16"]}
    )

    assert response.status_code == 422
    assert "A4 print" in response.json()["detail"]
    # And nothing was composed off the back of the request.
    assert len((await client.get(f"/api/briefs/{matched}/visuals")).json()) == 1


async def test_composing_without_naming_formats_is_unchanged(client, matched):
    """The default is one asset, in the brief's own format. Extra renders are a decision."""
    await client.post(f"/api/briefs/{matched}/compose", json={})

    visuals = (await client.get(f"/api/briefs/{matched}/visuals")).json()

    assert len(visuals) == 1
    assert visuals[0]["format"] == "1:1"


async def test_deleting_the_campaign_takes_every_format_with_it(client, matched):
    from core import storage

    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16", "4:5"]})
    visuals = (await client.get(f"/api/briefs/{matched}/visuals")).json()
    assets = {v["final_image_asset_id"] for v in visuals} | {
        v["scene_image_asset_id"] for v in visuals
    }
    assert len(visuals) == 3

    assert (await client.delete(f"/api/briefs/{matched}")).status_code == 204

    assert (await client.get(f"/api/briefs/{matched}/visuals")).json() == []
    assert not any(storage.exists(a) for a in assets if a), "every format's artwork must go"


async def test_recomposing_does_not_leave_the_old_render_on_disk(client, matched):
    """A regenerate stores fresh blobs and repoints the row at them. The files it replaced
    are then unreachable — no row names them, so no delete ever finds them — and a brief
    regenerated a few times leaves a pile of 2K PNGs in the store that only a hand-written
    script could ever identify."""
    from core import storage

    def assets(visuals):
        return {
            asset_id
            for visual in visuals
            for asset_id in (visual["scene_image_asset_id"], visual["final_image_asset_id"])
            if asset_id
        }

    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16"]})
    first = assets((await client.get(f"/api/briefs/{matched}/visuals")).json())
    assert first and all(storage.exists(a) for a in first)

    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16"]})
    second = assets((await client.get(f"/api/briefs/{matched}/visuals")).json())

    assert second.isdisjoint(first), "the second run reused the first run's asset ids"
    assert all(storage.exists(a) for a in second), "the new render is not in the store"
    assert not [a for a in first if storage.exists(a)], "the superseded render is still there"


async def test_a_failed_render_keeps_the_artwork_it_could_not_replace(
    client, matched, monkeypatch
):
    """The clean-up above must not fire on the way out of a failure. The row still points at
    the last good render, and that is still the deliverable — deleting its files would turn a
    failed regenerate into a lost campaign."""
    from core import storage
    from services import pipeline

    await client.post(f"/api/briefs/{matched}/compose", json={})
    good = (await client.get(f"/api/briefs/{matched}/visual")).json()

    async def explode(*args, **kwargs):
        raise RuntimeError("the renderer fell over")

    monkeypatch.setattr(pipeline.gemini_image, "generate_scene", explode)
    await client.post(f"/api/briefs/{matched}/compose", json={})
    monkeypatch.undo()

    after = (await client.get(f"/api/briefs/{matched}/visual")).json()
    assert after["status"] == "failed"
    assert after["final_image_asset_id"] == good["final_image_asset_id"]
    assert storage.exists(good["final_image_asset_id"])
    assert storage.exists(good["scene_image_asset_id"])


async def test_every_format_is_marked_composing_before_the_request_returns(
    client, matched, monkeypatch
):
    """A background task runs after the response is sent, so between the 202 and the task's
    first commit the rows still say whatever the last run left on them. A client that polls
    in that window used to read 'composed', conclude the render it had just asked for was
    already finished, and stop polling in front of the previous artwork."""
    from services import pipeline

    async def not_yet(*args, **kwargs):
        return None

    await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16"]})
    assert all(
        v["status"] == "composed"
        for v in (await client.get(f"/api/briefs/{matched}/visuals")).json()
    )

    monkeypatch.setattr(pipeline, "compose_visual", not_yet)
    response = await client.post(f"/api/briefs/{matched}/compose", json={"formats": ["9:16"]})

    assert response.status_code == 202
    visuals = (await client.get(f"/api/briefs/{matched}/visuals")).json()
    assert [v["status"] for v in visuals] == ["composing", "composing"]
    assert all(v["error"] is None and v["progress"] is None for v in visuals)


async def test_compose_hands_back_the_row_the_client_will_poll(client, matched):
    """`POST /compose` returns one visual and the client polls `GET /visual` for its
    progress. Those have to be the same row: returning whichever the query happened to put
    first left the client watching a status that belonged to a different format."""
    response = await client.post(
        f"/api/briefs/{matched}/compose", json={"formats": ["9:16", "hero desktop"]}
    )

    started = response.json()
    polled = (await client.get(f"/api/briefs/{matched}/visual")).json()

    assert started["id"] == polled["id"]
    assert started["format"] == "1:1", "the brief's own format, not whichever row came first"
    assert started["status"] == "composing"
