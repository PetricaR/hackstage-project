"""What the studio actually hands over.

Every screen in the app names a pixel size for the brief's format, and Google's asset spec
is the reason those sizes exist. A render that comes back at the model's own resolution — or
worse, at 16:9 for a brief that asked for the 1.91:1 display banner, because that is the
nearest ratio the model accepts — is not the asset the app said it would produce.
"""

import io

import pytest
from PIL import Image

from services import formats, layout, stub
from services.gemini_image import generate_scene


def _size(data: bytes) -> tuple[int, int]:
    with Image.open(io.BytesIO(data)) as image:
        return image.size


def _png(size: tuple[int, int], colour=(20, 40, 90)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, colour).save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("stated", "expected"),
    [
        ("1:1", (1200, 1200)),
        ("4:5", (1080, 1350)),
        ("16:9", (1920, 1080)),
        ("9:16", (1080, 1920)),
        # The one that could not come out right on its own: the model has no 1.91:1, so this
        # arrives as 16:9 and has to be cropped to the published banner size.
        ("1.91:1", (1200, 628)),
        ("Google Display banner", (1200, 628)),
        # A brief that named nothing gets the house standard, not the model's default.
        (None, (1200, 1200)),
    ],
)
def test_a_render_is_delivered_at_its_formats_published_size(stated, expected):
    assert _size(formats.deliver(_png((2048, 2048)), stated)) == expected


def test_delivery_crops_from_the_centre_rather_than_squashing():
    """A 16:9 render cropped to 1.91:1 loses the same sliver off the top and the bottom."""
    source = Image.new("RGB", (1920, 1080), (0, 0, 0))
    # A white band across the vertical middle 80%: the crop takes 4% off each edge, so the
    # band survives intact and the black edges do not.
    source.paste(Image.new("RGB", (1920, 864), (255, 255, 255)), (0, 108))
    buffer = io.BytesIO()
    source.save(buffer, format="PNG")

    delivered = Image.open(io.BytesIO(formats.deliver(buffer.getvalue(), "1.91:1")))

    assert delivered.size == (1200, 628)
    assert delivered.getpixel((600, 314)) == (255, 255, 255), "the middle must be untouched"
    assert delivered.getpixel((600, 2))[0] < 40, "the crop comes off the top"
    assert delivered.getpixel((600, 625))[0] < 40, "and off the bottom, evenly"


@pytest.mark.parametrize(
    ("brief", "expected"),
    [
        ('Post social 1:1 pentru familii, ton proaspăt de sezon', "1:1"),
        ("Display digital în magazin, format 16:9, accent pe origine locală", "16:9"),
        ("Story 9:16, ton premium, CTA „Descoperă în magazin”", "9:16"),
        ("we need a socail post for the nutella promo, 30% off", "1:1"),
        # The ratios are substrings of each other, so the longest has to win the prose scan.
        ("Google Display banner 1.91:1 pentru retargeting", "1.91:1"),
    ],
)
def test_a_brief_that_names_its_format_offline_is_rendered_in_it(brief, expected):
    """A stated format used to survive only if the brief also said "social": everything else
    came back undetermined, settled on the house square, and shipped as a 1:1 — a story
    brief delivered as a feed post, with the layout built for the wrong frame."""
    extraction = stub.extract(brief)
    formats.apply_default(extraction)

    assert extraction.format == expected


def test_delivering_an_already_correct_frame_leaves_the_bytes_alone():
    original = _png((1200, 1200))
    assert formats.deliver(original, "1:1") is original


@pytest.mark.parametrize("stated", list(formats.SPECS))
def test_format_of_reads_a_delivered_frame_back(stated):
    """Every shipped size maps back to the format that produced it.

    Over the whole table rather than a listed subset: the sizes are close enough together
    that adding one can quietly capture another's frame — 21:9 at 1920x823 sits beside
    1.91:1 at 1200x628 and 16:9 at 1920x1080 — and the step that reads a format back off a
    finished frame would then attribute it to the wrong placement.
    """
    spec = formats.spec_for(stated)
    assert formats.format_of((spec.width, spec.height)) == stated


@pytest.mark.parametrize("stated", list(formats.SPECS))
def test_every_format_is_renderable_and_delivered_at_its_published_size(stated):
    """The three steps have to agree for a format to be shippable at all: the model must
    accept the ratio, the slot table must have a rectangle for it, and the crop must land on
    the published size."""
    from services.gemini_image import _ASPECT_BY_RATIO, aspect_for

    spec = formats.spec_for(stated)
    aspect = aspect_for(stated)
    assert stated in _ASPECT_BY_RATIO, "no render ratio mapped for this format"

    numerator, denominator = (int(part) for part in aspect.split(":"))
    rendered = _png((2048, round(2048 * denominator / numerator)))
    assert _size(formats.deliver(rendered, stated)) == (spec.width, spec.height)

    slot = layout.reserved_slot(stated)
    assert 0 <= slot.x < 1 and 0 <= slot.y < 1
    assert slot.x + slot.width <= 1.0 and slot.y + slot.height <= 1.0
    assert slot.width * slot.height > 0.10, "a slot this small cannot hold a hero product"


@pytest.mark.parametrize("stated", ["1:1", "4:5", "16:9", "9:16", "1.91:1"])
async def test_the_offline_scene_is_rendered_in_the_briefs_own_format(stated):
    """The stub stands in for the image model, so it has to get the frame shape right.

    A square placeholder for a 16:9 brief means the offline pipeline composites into a frame
    the real one would never produce, and the demo path stops demonstrating anything.
    """
    spec = formats.spec_for(stated)
    assert _size(await generate_scene("prompt", [], format_hint=stated)) == (
        spec.width,
        spec.height,
    )


@pytest.mark.parametrize("stated", ["1:1", "4:5", "16:9", "9:16"])
async def test_the_offline_anchor_agrees_with_the_planned_slot(stated):
    """Stage 8 pastes into whichever rectangle stage 7b returns, so a stub that returns a
    fixed box has the wide formats compositing into the wrong side of the frame."""
    from services.gemini_vision import locate_product_slot

    scene = await generate_scene("prompt", [], format_hint=stated)
    located = await locate_product_slot(scene)
    planned = layout.reserved_slot(stated)

    assert located == planned
    assert layout.reconcile(planned, located)[1] == "located"


async def test_the_reviewer_sees_the_render_not_the_delivery_crop(monkeypatch):
    """Stage 7 reviews at the resolution it rendered at, and delivers only the winner.

    The reviewer's job in that loop is to read type — a comma below a Ț, a tick that has
    drifted between two words. Those marks are a couple of pixels tall once a 2K frame has
    been scaled down to a 1200px deliverable, and judged at that size the reviewer both
    invented defects and missed real ones: it reported TOTI and PRET as missing their
    diacritics on a frame that had them, while the headline really did read TĂRĂ for ȚARĂ
    and went unmentioned. The loop ranks attempts on that count, so a miscount keeps the
    wrong frame.
    """
    from schemas.ai import AnchorSchema, CopyDeckSchema, VisualQualityCheckSchema
    from services import gemini_image, pipeline

    monkeypatch.setattr(pipeline.settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(pipeline.settings, "use_stub_gemini", False)
    monkeypatch.setattr(pipeline.settings, "scene_max_attempts", 1)

    rendered = _png((2048, 1152))          # what a 2K 16:9 render measures
    seen: list[tuple[int, int]] = []

    async def render(*args, deliver=True, **kwargs):
        assert deliver is False, "the loop must ask for the undelivered frame"
        return rendered

    async def review(scene_bytes, deck, slot, **kwargs):
        seen.append(_size(scene_bytes))
        return VisualQualityCheckSchema(passed=True, score=9)

    monkeypatch.setattr(pipeline.gemini_image, "generate_scene", render)
    monkeypatch.setattr(pipeline.gemini_vision, "verify_scene", review)

    chosen, _ = await pipeline._render_scene(
        "prompt", [], None, "1.91:1",
        CopyDeckSchema(headline_lines=["X"]),
        AnchorSchema(x=0.1, y=0.1, width=0.5, height=0.5),
    )

    assert seen == [(2048, 1152)], "the review must read the full render"
    assert _size(chosen) == (2048, 1152), "the loop returns the render; delivery is downstream"
    assert _size(formats.deliver(chosen, "1.91:1")) == (1200, 628)
    assert gemini_image  # imported for the signature the loop depends on
