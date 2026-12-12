"""Whether stage 8 pastes a packshot into the layout at all.

Compositing exists to put the product's real pixels into the artwork, and that is only an
improvement when there is a real photograph to put there and somewhere to put it. An Ariel
brief went out with both halves of that wrong: no photograph of the product could be found,
so the cascade generated a depiction — an unbranded blue bottle, because the generation
prompt forbids printed lettering it would only garble — and the layout had meanwhile drawn
the three Ariel bottles itself. Stage 8 pasted the blank bottle over the finished artwork.
The result advertised a branded detergent with a picture of a bottle of nothing, standing in
front of a perfectly good rendering of the real thing.

So the gate here is on both facts at once. Either alone is fine: a photograph goes into an
occupied slot (the layout drew something it should not have, and the real product covers
it), and a depiction goes into an empty one (labelled, reviewable, better than a hole).
"""

import pytest

from schemas.ai import AnchorSchema, CopyDeckSchema, VisualQualityCheckSchema
from services import packshot_sourcing, pipeline

DECK = CopyDeckSchema(headline_lines=["AI STOCUL DE DETERGENT"], footer_line="Descoperă")
SLOT = AnchorSchema(x=0.12, y=0.26, width=0.76, height=0.38)


class Renders:
    """Stands in for the image model and the scene reviewer."""

    def __init__(self, verdicts):
        self.verdicts = list(verdicts)
        self.rendered = []

    async def generate_scene(self, prompt, reference_images, logo_image=None, **kwargs):
        self.rendered.append(prompt)
        return f"render-{len(self.rendered)}".encode()

    async def verify_scene(self, scene_bytes, deck, slot, **kwargs):
        return self.verdicts[len(self.rendered) - 1]


def verdict(score=9, occupied=False, passed=True):
    return VisualQualityCheckSchema(
        passed=passed,
        score=score,
        issues=[] if passed else ["the reserved rectangle is not empty"],
        copy_defects=[],
        reserved_area_occupied=occupied,
    )


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setattr(pipeline.settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(pipeline.settings, "use_stub_gemini", False)

    def install(renders):
        monkeypatch.setattr(pipeline.settings, "scene_max_attempts", len(renders.verdicts))
        monkeypatch.setattr(pipeline.gemini_image, "generate_scene", renders.generate_scene)
        monkeypatch.setattr(pipeline.gemini_vision, "verify_scene", renders.verify_scene)
        return renders

    return install


async def _kept(live, verdicts):
    """The attempt `_render_scene` marked as the one it returned."""
    live(Renders(verdicts))
    _, attempts = await pipeline._render_scene("prompt", [], None, "1:1", DECK, SLOT)
    return next(a for a in attempts if a.get("kept"))


# --- what the reviewer's verdict carries through to stage 8 ---------------------------


async def test_an_occupied_slot_is_reported_on_the_kept_attempt(live):
    kept = await _kept(live, [verdict(occupied=True, passed=False, score=3)])

    assert kept["reserved_area_occupied"] is True


async def test_an_empty_slot_is_reported_on_the_kept_attempt(live):
    kept = await _kept(live, [verdict()])

    assert kept["reserved_area_occupied"] is False


async def test_the_verdict_read_is_the_kept_render_not_the_last(live):
    """The second render was worse and was thrown away — so was its verdict."""
    kept = await _kept(
        live,
        [
            verdict(score=7, occupied=False, passed=False),
            verdict(score=2, occupied=True, passed=False),
        ],
    )

    assert kept["attempt"] == 1
    assert kept["reserved_area_occupied"] is False


# --- the gate itself -------------------------------------------------------------------


class Packshot:
    """Just enough Product for `_worth_compositing`."""

    def __init__(self, photograph, name="a product"):
        self.packshot_is_photograph = photograph
        self.name = name


@pytest.fixture
def known_by(monkeypatch):
    """Pin what the pack-or-contents classifier says, and count whether it was consulted."""
    calls = []

    def install(by_packaging):
        async def classify(name):
            calls.append(name)
            return by_packaging

        monkeypatch.setattr(pipeline.packshot_sourcing, "is_identified_by_packaging", classify)
        return calls

    return install


@pytest.mark.parametrize(
    "photograph,by_packaging,expected,why",
    [
        (True, True, True, "a photograph is the product's own pixels, which is the point"),
        (True, False, True, "and that holds whatever kind of product it is"),
        (False, False, True, "a generated punnet of redcurrants is recognisably redcurrants"),
        (False, True, False, "a generated Ariel bottle is a blank jug, not the product"),
    ],
)
async def test_when_compositing_is_worth_it(known_by, photograph, by_packaging, expected, why):
    known_by(by_packaging)

    assert await pipeline._worth_compositing(Packshot(photograph)) is expected, why


async def test_a_photograph_is_not_put_to_the_classifier(known_by):
    """It costs a call, and there is no question to ask: real pixels always win."""
    calls = known_by(True)

    assert await pipeline._worth_compositing(Packshot(photograph=True)) is True
    assert calls == [], "the classifier is only for depictions"


async def test_a_stale_depiction_is_caught_even_though_this_run_did_not_source_it(known_by):
    """The Ariel row that shipped the blank bottle twice: generated on one brief, stored,
    and resolved straight from the database on the next. Asking at composite time is what
    makes the rule reach it."""
    known_by(True)
    stored = Packshot(photograph=False, name="Detergent lichid Ariel Mountain Spring, 1,1 L")

    assert await pipeline._worth_compositing(stored) is False


async def test_no_product_is_nothing_to_composite():
    assert await pipeline._worth_compositing(None) is False


@pytest.mark.parametrize("had_depiction", [True, False])
@pytest.mark.parametrize("asked_for", [True, False])
def test_the_note_always_asks_for_the_rendering_to_be_checked(had_depiction, asked_for):
    """Whatever the reason nothing was composited, the layout drew the product itself and
    nobody has held that up against the real pack."""
    note = pipeline._nothing_composited_note(
        had_depiction=had_depiction, asked_for=asked_for
    )

    assert "rendered by the image model, not photographed" in note


@pytest.mark.parametrize("had_depiction", [True, False])
def test_the_note_reports_a_miss_only_when_something_was_looked_for(had_depiction):
    """A miss and a choice are different facts, and only one of them is a defect.

    Choosing "Pure AI Hero Visual Staging" sends `product_id="__none__"`, which returns from
    `_resolve_product` before the sourcing cascade is ever built. The visual still came back
    flagged "No photograph of this product could be found" — untrue, and unactionable: there is
    nothing for the marketer to do about a search that never ran because they asked for it not
    to. The warning about checking the rendering still applies and is asserted above.
    """
    assert "could be found" in pipeline._nothing_composited_note(
        had_depiction=had_depiction, asked_for=False
    )
    assert "could be found" not in pipeline._nothing_composited_note(
        had_depiction=had_depiction, asked_for=True
    )


def test_the_note_says_a_stand_in_was_rejected_when_one_was():
    assert "was not used" in pipeline._nothing_composited_note(
        had_depiction=True, asked_for=False
    )
    assert "was not used" not in pipeline._nothing_composited_note(
        had_depiction=False, asked_for=False
    )


# --- and the rung that produced the depiction in the first place -----------------------


async def test_a_product_known_by_its_pack_is_not_generated(monkeypatch):
    """Rung 3 renders a product with no lettering on it. For Ariel that is a blank bottle,
    which is not a stand-in for the product — it is a different product."""
    monkeypatch.setattr(packshot_sourcing.settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(packshot_sourcing.settings, "use_stub_gemini", False)
    monkeypatch.setattr(packshot_sourcing.settings, "enable_packshot_generation", True)

    async def by_packaging(name):
        return True

    rendered = False

    async def must_not_render(*args, **kwargs):
        nonlocal rendered
        rendered = True
        return b""

    monkeypatch.setattr(packshot_sourcing, "is_identified_by_packaging", by_packaging)
    from services import gemini_image

    monkeypatch.setattr(gemini_image, "generate_scene", must_not_render)

    result = await packshot_sourcing.generate_packshot("Detergent lichid Ariel Mountain Spring")

    assert result is None
    assert not rendered, "the render must be skipped, not made and discarded"


async def test_produce_is_still_generated(monkeypatch):
    """The rung is right for a product whose identity is its contents — a depiction of
    redcurrants is recognisably redcurrants."""
    monkeypatch.setattr(packshot_sourcing.settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(packshot_sourcing.settings, "use_stub_gemini", False)
    monkeypatch.setattr(packshot_sourcing.settings, "enable_packshot_generation", True)

    async def by_contents(name):
        return False

    async def render(*args, **kwargs):
        import io

        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (900, 900), (200, 40, 60)).save(buf, "PNG")
        return buf.getvalue()

    monkeypatch.setattr(packshot_sourcing, "is_identified_by_packaging", by_contents)
    from services import gemini_image

    monkeypatch.setattr(gemini_image, "generate_scene", render)

    result = await packshot_sourcing.generate_packshot("Coacăze roșii românești, caserolă 250g")

    assert result is not None
    assert result.source == packshot_sourcing.PackshotSource.GENERATED
    assert result.is_photograph is False


# --- and the row it must not leave behind ----------------------------------------------


class Recorder:
    """A session that records what was added without needing a database."""

    def __init__(self):
        self.added = []

    def add(self, obj):
        self.added.append(obj)

    async def commit(self):
        pass

    async def refresh(self, obj):
        pass


class Extraction:
    def __init__(self, products):
        self.products = products


async def _source(monkeypatch, sourced):
    async def cascade(name):
        return sourced

    async def inspect(*args):
        return None

    monkeypatch.setattr(packshot_sourcing, "source_packshot", cascade)
    monkeypatch.setattr(pipeline.cutout, "inspect", lambda data: None)
    session = Recorder()
    product = await pipeline._source_missing_product(
        session, "brand-1", Extraction(["Detergent lichid Ariel Mountain Spring, 1,1 L"])
    )
    return product, session


def _sourced(source, photograph):
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (800, 800), (200, 220, 255)).save(buf, "PNG")
    return packshot_sourcing.SourcedPackshot(
        image_bytes=buf.getvalue(),
        source=source,
        is_photograph=photograph,
        note="note",
        matched_name="Ariel Mountain Spring",
    )


async def test_a_depiction_is_used_but_never_registered(monkeypatch):
    """The row is the app's record of what a product looks like. A row saying an Ariel
    bottle looks like a blank blue jug outlasts the brief it was invented for — and wins,
    because every later brief resolves to it before the cascade is consulted."""
    product, session = await _source(
        monkeypatch, _sourced(packshot_sourcing.PackshotSource.GENERATED, photograph=False)
    )

    assert product is not None, "the composition still gets to use it"
    assert product.packshot_is_photograph is False
    assert session.added == [], "nothing may be written to the database"


async def test_a_photograph_is_registered(monkeypatch):
    """The whole point of the cascade: find it once, and the next brief resolves at once."""
    product, session = await _source(
        monkeypatch, _sourced(packshot_sourcing.PackshotSource.CARREFOUR, photograph=True)
    )

    assert product is not None
    assert session.added == [product]


async def test_an_unavailable_classifier_does_not_stop_the_cascade(monkeypatch):
    """Fail open: the labelled depiction is still worth having for the products it suits."""
    monkeypatch.setattr(packshot_sourcing.settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(packshot_sourcing.settings, "use_stub_gemini", False)

    # `is_identified_by_packaging` imports the client inside the call, so the module
    # attribute is what has to be replaced — patching the name on `packshot_sourcing`
    # would leave the real client in place and put this test on the network.
    from services import gemini_client

    def unavailable():
        raise RuntimeError("no classifier today")

    monkeypatch.setattr(gemini_client, "get_client", unavailable)

    assert await packshot_sourcing.is_identified_by_packaging("orice") is False


async def test_the_classifier_is_not_called_at_all_without_a_key(monkeypatch):
    """Stub mode has no classifier and no generation to gate — it must not try."""
    monkeypatch.setattr(packshot_sourcing.settings, "use_stub_gemini", True)

    from services import gemini_client

    def must_not_be_called():
        raise AssertionError("the classifier was called in stub mode")

    monkeypatch.setattr(gemini_client, "get_client", must_not_be_called)

    assert await packshot_sourcing.is_identified_by_packaging("orice") is False
