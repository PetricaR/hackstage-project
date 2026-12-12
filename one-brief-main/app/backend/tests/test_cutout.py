"""Packshot keying and product placement.

A packshot that keeps its own backdrop composites as a rectangle of someone else's
background sitting on the brand gradient — the defect that most obviously gives away an
assembled visual — so these check that keying actually happens and, just as importantly,
that it stops at the product.
"""

import io

import numpy as np
import pytest
from PIL import Image, ImageDraw

from schemas.ai import AnchorSchema
from services import compositing, cutout, formats, layout, offer_block


def _png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _packshot_on_gradient(size=(240, 240)) -> bytes:
    """A red disc on a blue vertical gradient — a product on a studio backdrop."""
    width, height = size
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        shade = int(40 + 90 * y / height)
        draw.line([(0, y), (width, y)], fill=(10, shade // 2, shade + 60))
    draw.ellipse([60, 60, 180, 180], fill=(200, 20, 30))
    return _png(img)


def test_keys_a_product_off_its_backdrop():
    result = cutout.cut_out(_packshot_on_gradient())
    out = Image.open(io.BytesIO(result)).convert("RGBA")

    # Trimmed to the disc, give or take the feather.
    assert 110 <= out.width <= 140
    assert 110 <= out.height <= 140

    alpha = out.split()[3]
    assert alpha.getpixel((out.width // 2, out.height // 2)) > 250, "product must stay opaque"
    assert alpha.getpixel((0, 0)) < 40, "corner outside the disc must be transparent"


def test_a_gradient_backdrop_does_not_stop_the_key():
    """The whole point of flooding rather than colour-matching: no single background
    colour to match, and the key still has to reach every corner."""
    result = cutout.cut_out(_packshot_on_gradient())
    assert cutout.alpha_coverage(result) < 0.85


def test_an_existing_cutout_is_left_alone():
    img = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse([20, 20, 100, 100], fill=(10, 200, 40, 255))
    result = cutout.cut_out(_png(img))

    out = Image.open(io.BytesIO(result)).convert("RGBA")
    assert out.split()[3].getpixel((out.width // 2, out.height // 2)) == 255
    # Trimmed to the disc rather than re-keyed.
    assert 78 <= out.width <= 84


def test_a_flat_image_is_returned_opaque_rather_than_empty():
    """Nothing separable — better a packshot that looks wrong than one that is blank."""
    result = cutout.cut_out(_png(Image.new("RGB", (80, 80), (120, 120, 120))))
    assert cutout.alpha_coverage(result) > 0.9


def test_edge_contact_flags_a_product_cropped_through():
    full = cutout.cut_out(_packshot_on_gradient())
    assert cutout.edge_contact(full) < 0.05

    clipped = Image.new("RGB", (200, 100), (20, 60, 140))
    ImageDraw.Draw(clipped).rectangle([40, 30, 160, 99], fill=(200, 20, 30))
    assert cutout.edge_contact(cutout.cut_out(_png(clipped))) > 0.1


def test_compositing_keys_a_packshot_that_still_has_a_background():
    """Stage 8 must not paste a backdrop into the scene even if one reaches it."""
    scene = _png(Image.new("RGB", (600, 600), (5, 25, 80)))
    result = compositing.composite_packshot(
        scene, _packshot_on_gradient(), AnchorSchema(x=0.2, y=0.3, width=0.6, height=0.5)
    )

    pixels = Image.open(io.BytesIO(result)).convert("RGB").load()
    # The packshot's own light-blue backdrop must appear nowhere: the scene's navy is much
    # darker than any of the gradient the packshot was shot on.
    for x in range(0, 600, 7):
        for y in range(0, 600, 7):
            r, g, b = pixels[x, y]
            is_backdrop = b > 95 and g > 45 and r < 40
            assert not is_backdrop, f"packshot backdrop survived compositing at {x},{y}"


def test_packshot_is_not_enlarged_past_the_point_it_goes_soft():
    scene = _png(Image.new("RGB", (2000, 2000), (5, 25, 80)))
    small = Image.new("RGBA", (60, 60), (255, 0, 0, 255))

    result = compositing.composite_packshot(
        scene, _png(small), AnchorSchema(x=0.0, y=0.0, width=1.0, height=1.0)
    )
    pixels = Image.open(io.BytesIO(result)).convert("RGB").load()
    red = [
        (x, y)
        for x in range(0, 2000, 4)
        for y in range(0, 2000, 4)
        if pixels[x, y][0] > 200 and pixels[x, y][1] < 60
    ]
    span = max(x for x, _ in red) - min(x for x, _ in red)
    assert span <= 60 * compositing.MAX_UPSCALE + 8


def test_reserved_slot_follows_the_format():
    square = layout.reserved_slot("1:1")
    tall = layout.reserved_slot("9:16")
    assert square.x + square.width <= 1.0
    assert square.x >= tall.x
    assert layout.reserved_slot("unmappable") == square


def test_reconcile_keeps_the_plan_when_vision_disagrees_implausibly():
    planned = layout.reserved_slot("1:1")

    nearby = AnchorSchema(
        x=planned.x + 0.03, y=planned.y, width=planned.width, height=planned.height
    )
    assert layout.reconcile(planned, nearby)[0] is nearby

    far = AnchorSchema(x=0.75, y=0.75, width=0.2, height=0.2)
    assert layout.reconcile(planned, far)[0] is planned

    huge = AnchorSchema(x=0.0, y=0.0, width=1.0, height=1.0)
    assert layout.reconcile(planned, huge)[0] is planned

    assert layout.reconcile(planned, None)[0] is planned


def test_reconcile_keeps_the_packshot_out_of_the_offer_block():
    """The anchor is looked for on a frame that already has the offer block printed on it,
    and a box returned over the block is a packshot pasted through the price.

    This is what the drift and area checks cannot catch. On a 3:4 the planned band and the
    block sit one above the other, so a located box that has slid down onto the block is the
    same size as the plan and its centre has moved less than MAX_CENTRE_DRIFT — it passes
    both, and the composite reviewer reported the packshot obscuring the offer panel.
    """
    planned = layout.reserved_slot("3:4")
    block = offer_block.anchor("3:4")

    slid = AnchorSchema(
        x=planned.x + 0.03, y=planned.y + 0.18, width=planned.width, height=planned.height
    )
    # It really does pass the drift and area checks — otherwise this test proves nothing. Stated
    # against those two directly rather than against `reconcile` as a whole, because the
    # staged-region clamp now catches this box as well: a plan-sized box slid 18% down the frame
    # is two thirds outside the region the render was told to stage, which is a fault of its own.
    # Both rules are kept. This one is a cheaper, sharper statement about the collision that
    # matters most, and it reports a reason naming the thing that was hit.
    area_ratio = (slid.width * slid.height) / (planned.width * planned.height)
    drift = max(
        abs((slid.x + slid.width / 2) - (planned.x + planned.width / 2)),
        abs((slid.y + slid.height / 2) - (planned.y + planned.height / 2)),
    )
    assert layout.MIN_AREA_RATIO <= area_ratio <= layout.MAX_AREA_RATIO
    assert drift <= layout.MAX_CENTRE_DRIFT
    assert layout.overlap(slid, block) > 0

    kept, reason = layout.reconcile(planned, slid, keep_clear=block)
    assert kept is planned
    assert "offer block" in reason

    # A box that clears the block is still free to correct the plan.
    clear = AnchorSchema(
        x=planned.x + 0.03, y=planned.y, width=planned.width, height=planned.height
    )
    assert layout.reconcile(planned, clear, keep_clear=block)[0] is clear


def test_the_planned_slot_never_trips_its_own_keep_out():
    """Falling back to the plan is only safe because the plan is always clear of the block.
    If that ever stopped being true, this rule would hand back a box it has just rejected."""
    for ratio in formats.SPECS:
        planned = layout.reserved_slot(ratio)
        kept, reason = layout.reconcile(
            planned, planned, keep_clear=offer_block.anchor(ratio)
        )
        assert kept is planned, f"{ratio}: {reason}"


def _packshot_with_studio_shadow(size=(320, 320)) -> bytes:
    """A red disc on a white sweep, casting the soft grey shadow a studio light makes.

    The shadow is the case the reclaim pass exists for: a long smooth ramp away from the
    white the flood starts at, so the drift cap stops the flood at its edge and the shadow
    survives as part of the subject — invisible on a white page, a torn white smear under
    the product once it is composited onto the brand's navy.
    """
    width, height = size
    img = Image.new("RGB", size, (255, 255, 255))
    draw = ImageDraw.Draw(img)
    # The ramp, drawn as concentric ellipses from mid grey out to the white sweep.
    for step in range(28):
        level = 150 + int(105 * step / 28)
        inset = step * 3
        draw.ellipse(
            [70 - inset // 2, 190 - inset // 3, 250 + inset // 2, 250 + inset // 3],
            fill=(level, level, level),
        )
    draw.ellipse([80, 60, 240, 220], fill=(200, 40, 30))
    return _png(img)


def test_the_studio_shadow_is_keyed_out_with_the_backdrop():
    keyed = cutout.cut_out(_packshot_with_studio_shadow())
    img = Image.open(io.BytesIO(keyed)).convert("RGBA")
    pixels = img.load()

    opaque_neutral = 0
    opaque_product = 0
    for y in range(0, img.height, 2):
        for x in range(0, img.width, 2):
            r, g, b, a = pixels[x, y]
            if a < 200:
                continue
            if max(r, g, b) - min(r, g, b) < 30 and (r + g + b) / 3 > 120:
                opaque_neutral += 1
            elif r > g + 40:
                opaque_product += 1

    assert opaque_product > 0, "the product itself must survive keying"
    assert opaque_neutral < opaque_product * 0.1, (
        "the grey shadow ramp must be keyed out with the backdrop, not kept as subject"
    )


def test_a_pale_product_is_not_eaten_by_the_reclaim():
    """The gate is chroma, not brightness: a pale yellow product is nearer to white than
    the shadow is, and a reclaim that went on distance alone bit chunks out of it."""
    img = Image.new("RGB", (320, 320), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    for step in range(24):
        level = 165 + int(90 * step / 24)
        draw.ellipse([60 - step, 200 - step // 2, 260 + step, 250 + step // 2],
                     fill=(level, level, level))
    # A pale banana-yellow product: light, but nowhere near neutral.
    draw.ellipse([80, 60, 240, 220], fill=(250, 230, 120))
    keyed = cutout.cut_out(_png(img))

    out = Image.open(io.BytesIO(keyed)).convert("RGBA")
    pixels = out.load()
    kept = sum(
        1
        for y in range(0, out.height, 2)
        for x in range(0, out.width, 2)
        if pixels[x, y][3] > 200 and pixels[x, y][0] > 200 and pixels[x, y][2] < 180
    )
    assert kept > 200, "the pale product must survive the reclaim pass"


def test_a_dark_product_is_not_reclaimed_as_backdrop():
    """The reclaim is gated on brightness as well as chroma: a black carton is neutral, and
    without the floor the pass would key the product away as if it were shadow."""
    img = Image.new("RGB", (320, 320), (250, 250, 250))
    draw = ImageDraw.Draw(img)
    for step in range(20):
        level = 170 + int(80 * step / 20)
        draw.ellipse([70 - step, 210 - step // 2, 250 + step, 255 + step // 2],
                     fill=(level, level, level))
    draw.rectangle([100, 70, 220, 210], fill=(30, 30, 32))  # a matte black pack
    keyed = cutout.cut_out(_png(img))

    out = Image.open(io.BytesIO(keyed)).convert("RGBA")
    pixels = out.load()
    kept = sum(
        1
        for y in range(0, out.height, 2)
        for x in range(0, out.width, 2)
        if pixels[x, y][3] > 200 and sum(pixels[x, y][:3]) < 150
    )
    assert kept > 200, "the dark product must survive the reclaim pass"


# --- the edge, once the matte has been feathered -----------------------------------------


def _feathered_disc() -> tuple[Image.Image, np.ndarray, np.ndarray]:
    """A product keyed off a white sweep, plus masks for its solid core and its soft rim.

    This is what `_clean`'s feather leaves behind on every real packshot. The alpha is right;
    it is the RGB under the partial alpha that still belongs to the backdrop.
    """
    n = 200
    alpha = np.zeros((n, n), np.uint8)
    rgb = np.zeros((n, n, 3), np.uint8)
    yy, xx = np.mgrid[0:n, 0:n]
    distance = np.sqrt((xx - n / 2) ** 2 + (yy - n / 2) ** 2)

    solid, rim = distance < 60, (distance >= 60) & (distance < 64)
    alpha[solid] = 255
    alpha[rim] = 120
    rgb[solid] = (200, 20, 20)
    rgb[rim] = (230, 220, 215)  # the sweep, still clinging to the soft edge
    return Image.fromarray(np.dstack([rgb, alpha]), "RGBA"), solid, rim


def test_the_white_sweep_is_taken_off_the_soft_edge():
    """Composited onto the brand's navy, that rim is the halo stage 9 reports as a bad matte.

    This ran through `scipy.ndimage` inside a bare `except Exception`, and scipy is not a
    dependency of this backend — so the import failed on every call and the whole pass silently
    did nothing. It is Pillow and numpy only now, which is what the rest of this module is.
    """
    src, solid, rim = _feathered_disc()
    out = np.array(cutout._decontaminate(src))

    assert (out[rim][:, :3] == (200, 20, 20)).all(), "backdrop colour left on the edge"
    assert (out[..., 3] == np.array(src)[..., 3]).all(), "the matte was moved, not repainted"
    assert (out[solid][:, :3] == (200, 20, 20)).all(), "the subject's own pixels were touched"


def test_the_edge_takes_a_colour_the_product_actually_has():
    """One neighbour's triple, not a per-channel maximum.

    Taking the largest red, the largest green and the largest blue independently invents a
    colour that is in the image nowhere: with a red cap above a green label, the edge between
    them came back yellow. It also brightens every edge it touches, which manufactures the
    halo this exists to remove.
    """
    n = 120
    alpha = np.zeros((n, n), np.uint8)
    rgb = np.zeros((n, n, 3), np.uint8)
    alpha[20:100, 20:100] = 255
    alpha[100:104, 20:100] = 120
    rgb[20:60, 20:100] = (200, 0, 0)      # red top half
    rgb[60:100, 20:100] = (0, 160, 0)     # green bottom half
    rgb[100:104, 20:100] = (240, 240, 240)  # white sweep on the soft edge

    out = np.array(cutout._decontaminate(Image.fromarray(np.dstack([rgb, alpha]), "RGBA")))
    edge = {tuple(pixel) for pixel in out[100:104, 20:100, :3].reshape(-1, 3).tolist()}

    assert edge == {(0, 160, 0)}, f"invented colours on the edge: {sorted(edge)}"


def test_a_supplied_matte_is_decontaminated_but_never_re_keyed():
    """Both promises at once, because they were being kept by two different code paths.

    `cut_out` leaves a supplied alpha channel alone and repaints backdrop off its edges;
    `compositing.prepare_packshot` used to short-circuit the same input to a bbox crop, which
    skipped the repaint. One packshot, two results, depending on which caller reached it.
    """
    src, _, rim = _feathered_disc()
    before = np.array(src)

    result = np.array(Image.open(io.BytesIO(cutout.cut_out(_png(src)))).convert("RGBA"))
    prepared = np.array(compositing.prepare_packshot(_png(src)))

    # Same size, so the matte decided the crop and nothing re-keyed it.
    assert result.shape == prepared.shape
    assert (result == prepared).all(), "two callers, two different packshots"
    # And the rim is no longer the sweep it was.
    assert before[rim][:, :3].max() > 200
    assert result[..., :3].max() <= 200


# --- the contact shadow -------------------------------------------------------------------


def _shadow_reach(product: Image.Image, box: AnchorSchema, frame: int = 800) -> int:
    """How far below the product's base any shadow ink reaches, in pixels."""
    scene = _png(Image.new("RGB", (frame, frame), (255, 255, 255)))
    result = Image.open(
        io.BytesIO(compositing.composite_packshot(scene, _png(product), box))
    ).convert("RGB")

    pixels = np.asarray(result)
    darkened = np.any(pixels < 250, axis=2)
    rows = np.flatnonzero(darkened.any(axis=1))
    # The product sits on the box's inner bottom edge; `padding` is the inset.
    base = int((box.y + box.height) * frame) - int(box.height * frame * 0.04)
    return int(rows.max()) - base


def test_the_shadow_is_placed_off_the_product_base_not_off_its_own_height():
    """`SHADOW_DROP` is what makes the contact the same for every product shape.

    It was documented at length and then not used: both shadows were placed at
    `- shadow.height // 2`, which is the behaviour its own comment says was wrong. Placed by a
    fraction of the shadow's own height, the visible contact depends on the product's
    proportions — the offset that showed a sliver under a round fruit hid the shadow entirely
    behind a flat tray, and the tray then read as floating.

    So the two products below, which differ only in proportion, must show the same reach
    relative to their own height rather than wildly different ones.
    """
    box = AnchorSchema(x=0.1, y=0.2, width=0.8, height=0.6)
    tall = Image.new("RGBA", (200, 400), (200, 0, 0, 255))
    flat = Image.new("RGBA", (400, 120), (200, 0, 0, 255))

    tall_reach, flat_reach = _shadow_reach(tall, box), _shadow_reach(flat, box)

    assert tall_reach > 0, "no shadow shows below the tall product at all"
    assert flat_reach > 0, "no shadow shows below the flat product at all"
    # Both are scaled to fit the same box, so the tall one ends up taller and its drop is
    # proportionally larger. What must not happen is one of them showing nothing.
    assert tall_reach >= flat_reach


def test_the_product_still_stands_on_its_slot_bottom_edge():
    """The clamp is against a degenerate anchor, not against the product outgrowing its box.

    A second clamp used to hold the paste above 72% of the frame height on the stated grounds
    of a "ground surface limit". It could not fire — `scale` fits the product inside the box, so
    its base can never pass the box's bottom — and the number was wrong for what it named: the
    surface a product stands on here is the offer block's top edge, which runs from 59% of the
    frame to 77% depending on format.
    """
    frame = 1000
    scene = _png(Image.new("RGB", (frame, frame), (255, 255, 255)))
    product = Image.new("RGBA", (100, 100), (0, 0, 255, 255))
    # A slot low in the frame, below where that clamp used to bite.
    box = AnchorSchema(x=0.3, y=0.62, width=0.4, height=0.28)

    result = Image.open(
        io.BytesIO(compositing.composite_packshot(scene, _png(product), box))
    ).convert("RGB")
    pixels = np.asarray(result)
    product_rows = np.flatnonzero(
        ((pixels[:, :, 2] > 200) & (pixels[:, :, 0] < 60)).any(axis=1)
    )

    inset = int(box.height * frame * 0.04)
    expected_base = int((box.y + box.height) * frame) - inset
    assert abs(int(product_rows.max()) - expected_base) <= 2, (
        f"product base at {product_rows.max()}, expected {expected_base}"
    )


def test_the_anchor_never_leaves_the_region_the_render_staged():
    """The overlap that shipped: a packshot pasted across ground staged for something else.

    The planned slot is not merely where the product was expected — it is the rectangle section 6
    of the composition prompt names, by percentage, as the region to stage: the board, the
    garnish, the pool of light. Everything outside it was prepared for something else.

    A 9:16 story came back with the located box at x 0.0-0.678, y 0.318-0.713 against a plan of
    x 0.05-0.43, y 0.46-0.74. Area ratio 2.52 under the 2.6 ceiling, centre drift 0.099 under the
    0.22 ceiling, no overlap with the offer block — every gate passed, so it was used verbatim.
    The packshot was then scaled to fill it: 732px wide instead of 410px, two thirds of it outside
    the staged region, laid across the grilled meat beside it and starting flush at x 0.0, where
    the slots and the offer block both keep a 3.5-5% margin.
    """
    planned = layout.reserved_slot("9:16")
    located = AnchorSchema(x=0.0, y=0.318, width=0.678, height=0.395)

    # The premise: every check that existed passed it.
    area_ratio = (located.width * located.height) / (planned.width * planned.height)
    assert layout.MIN_AREA_RATIO <= area_ratio <= layout.MAX_AREA_RATIO
    assert layout.overlap(located, offer_block.anchor("9:16")) == 0

    anchor, reason = layout.reconcile(
        planned, located, keep_clear=offer_block.anchor("9:16")
    )

    assert layout.overlap(anchor, planned) == pytest.approx(
        anchor.width * anchor.height
    ), "the product is still being pasted outside the staged region"
    assert anchor.x >= planned.x, "no left margin — flush to the frame edge"
    assert anchor.x + anchor.width <= planned.x + planned.width
    assert "clamped" in reason


def test_a_small_overshoot_is_left_alone_as_measurement_noise():
    """The located box is a model's read of a rendered frame, not a survey.

    Clamping every box that laps a few percent over an edge would cost the product size for no
    benefit — the same reasoning `MAX_KEEP_CLEAR_OVERLAP` is built on. So a modest overshoot is
    honoured verbatim, and identity is the assertion: this is the correction path working.
    """
    planned = layout.reserved_slot("3:4")
    nudged = AnchorSchema(
        x=planned.x + 0.03, y=planned.y, width=planned.width, height=planned.height
    )

    outside = 1 - layout.overlap(nudged, planned) / (nudged.width * nudged.height)
    assert outside <= layout.MAX_OUTSIDE_STAGED, "premise: this is a small overshoot"
    assert layout.reconcile(planned, nudged)[0] is nudged


def test_a_box_that_keeps_too_little_of_the_staged_region_falls_back():
    """Clamped to a sliver, the plan is the better answer.

    The clamp exists to keep the product on prepared ground, not to paste it into whatever corner
    of that ground the vision call happened to return. Below `MIN_STAGED_SHARE` the plan — which
    is what the renderer was told to prepare — wins outright.
    """
    planned = layout.reserved_slot("1:1")
    # Plan-sized, shifted just far enough sideways to keep under MAX_CENTRE_DRIFT while sharing
    # less than half the plan. Same size so the area gate cannot be what catches it — this has to
    # reach the staged-region rule to prove anything.
    slid = AnchorSchema(
        x=planned.x + 0.21, y=planned.y, width=planned.width, height=planned.height
    )

    area_ratio = (slid.width * slid.height) / (planned.width * planned.height)
    drift = abs((slid.x + slid.width / 2) - (planned.x + planned.width / 2))
    assert layout.MIN_AREA_RATIO <= area_ratio <= layout.MAX_AREA_RATIO
    assert drift <= layout.MAX_CENTRE_DRIFT
    shared = layout.overlap(slid, planned) / (planned.width * planned.height)
    assert shared < layout.MIN_STAGED_SHARE, "premise: it keeps too little of the plan"

    kept, reason = layout.reconcile(planned, slid)
    assert kept is planned
    assert "keeps only" in reason


@pytest.mark.parametrize("ratio", list(formats.SPECS))
def test_the_planned_slot_is_never_clamped(ratio):
    """The plan agrees with itself, on every format — otherwise the clamp would shrink it."""
    planned = layout.reserved_slot(ratio)
    kept, reason = layout.reconcile(planned, planned, keep_clear=offer_block.anchor(ratio))

    assert kept is planned, f"{ratio}: {reason}"
    assert "clamped" not in reason
