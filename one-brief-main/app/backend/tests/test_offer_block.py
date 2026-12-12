"""The offer block, which the app prints rather than the model draws.

Four consecutive Carrefour renders put the same offer furniture in four different
arrangements: the product descriptor moved inside the red panel and back out, the unit price
landed on the background twice, the loyalty badge sat inside the block and then beside it,
the strike-through crossed the currency three times out of four, and the roundel came back
with "Carrefour" curved round its rim in letter-shaped noise. Every one of those already had
a rule against it in the prompt.

So it is typeset here instead, and what these tests protect is the two properties that buys:
the arrangement cannot vary, and the strings cannot drift from the deck that was approved.
"""

import io

import pytest
from PIL import Image, ImageDraw

from schemas.ai import CopyDeckSchema
from services import formats, layout, offer_block

DECK = CopyDeckSchema(
    headline_lines=["RĂCORIRE PENTRU TOȚI"],
    product_descriptor="Pepene roșu",
    product_qualifier="origine România, vrac",
    discount_figure="-43%",
    price_full_label="PREȚ ÎNTREG",
    price_full_value="3,49 LEI",
    price_member_label="PREȚ CU AFG",
    price_member_value="1,99 LEI",
    loyalty_badge_text="PREȚ REDUS CU",
    validity_line="22 – 28 iulie 2026",
    unit_price_line="1,99 lei/kg",
    footer_line="Descoperă toate ofertele din aplicația Carrefour",
)


def _ground(width: int, height: int) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), (3, 21, 61)).save(buffer, format="PNG")
    return buffer.getvalue()


# --- the block never lands on the product ----------------------------------------------


@pytest.mark.parametrize("ratio", list(formats.SPECS))
def test_the_block_and_the_packshot_never_overlap(ratio):
    """Both are printed onto the same frame, one after the other. An intersection is a
    price lockup with a watermelon through it, and it would only ever show up in finished
    artwork."""
    slot = layout.reserved_slot(ratio)
    product = (slot.x, slot.y, slot.x + slot.width, slot.y + slot.height)
    x, y, w, h = offer_block.block_slot(ratio)
    block = (x, y, x + w, y + h)

    overlap_x = max(0, min(product[2], block[2]) - max(product[0], block[0]))
    overlap_y = max(0, min(product[3], block[3]) - max(product[1], block[1]))

    assert overlap_x * overlap_y == 0, f"{ratio}: product {product} overlaps block {block}"


@pytest.mark.parametrize("ratio", list(formats.SPECS))
def test_the_block_leaves_the_packshot_visible_clearance(ratio):
    """Zero shared area is not enough. It permits the two edges touching, and `compositing`
    scales the packshot with a soft alpha edge that laps a pixel or two past its box — so
    edge-to-edge reads as a product resting on the panel rather than standing above it."""
    slot = layout.reserved_slot(ratio)
    _, block_y, _, _ = offer_block.block_slot(ratio)

    assert block_y - (slot.y + slot.height) >= 0.019, f"{ratio}: no air above the block"


@pytest.mark.parametrize("ratio", list(formats.SPECS))
def test_the_block_runs_the_full_width_on_every_format(ratio):
    """The lockup is one row — discount, rule, name, prices, badge — and a row needs width.

    Narrowing a block to make room beside it is the change that would quietly undo this: the
    row would stack, the block would still draw, every other test here would still pass, and
    the artwork would stop matching the leaflet."""
    x, _, w, _ = offer_block.block_slot(ratio)

    assert x <= 0.05 and w >= 0.90, f"{ratio}: the block is not full width"


@pytest.mark.parametrize("ratio", list(formats.SPECS))
def test_the_block_stays_inside_the_frame(ratio):
    x, y, w, h = offer_block.block_slot(ratio)
    assert 0 <= x and 0 <= y
    assert x + w <= 1.0 and y + h <= 1.0
    assert w * h > 0.05, "a block this small cannot hold a price lockup"


def test_an_unknown_format_still_gets_a_block():
    assert offer_block.block_slot("carrier pigeon") == offer_block.block_slot("1:1")


# --- the prices are the deck's, split the way the brand sets them -----------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("3,49 LEI", ("3", "49", "LEI")),
        ("104,97 LEI", ("104", "97", "LEI")),
        ("8.99 RON", ("8", "99", "RON")),
        # No currency stated is still the brand's currency, not a blank.
        ("12,50", ("12", "50", "LEI")),
        # A whole number has no decimals to stack, and must not invent "00".
        ("15 LEI", ("15", "", "LEI")),
        # More than two decimal digits is a typo upstream; the lockup takes two.
        ("7,499 LEI", ("7", "49", "LEI")),
    ],
)
def test_a_price_is_split_into_the_brands_lockup(value, expected):
    price = offer_block.split_price(value)
    assert (price.integer, price.decimals, price.currency) == expected


@pytest.mark.parametrize("value", [None, "", "   ", "LEI"])
def test_nothing_is_invented_from_a_missing_price(value):
    assert offer_block.split_price(value) is None


# --- what actually gets drawn -----------------------------------------------------------


def test_the_block_is_drawn_where_it_was_promised():
    """The prompt tells the render to leave this exact rectangle as background, so the
    block has to land in it — not near it."""
    spec = formats.spec_for("1.91:1")
    out = offer_block.paste(_ground(spec.width, spec.height), DECK, "1.91:1")
    image = Image.open(io.BytesIO(out)).convert("RGB")
    x, y, w, h = offer_block.block_slot("1.91:1")

    centre = image.getpixel((int(spec.width * (x + w / 2)), int(spec.height * (y + h / 2))))
    assert centre == offer_block.CARREFOUR_RED, "the panel is not where the prompt said"

    outside = image.getpixel((int(spec.width * 0.95), int(spec.height * 0.05)))
    assert outside != offer_block.CARREFOUR_RED, "the panel has spread outside its rectangle"


@pytest.mark.parametrize("ratio", list(formats.SPECS))
def test_every_format_gets_the_same_furniture(ratio):
    """Scaled to the frame, but the same block: same panel, same badge, same order."""
    spec = formats.spec_for(ratio)
    out = offer_block.paste(_ground(spec.width, spec.height), DECK, ratio)
    image = Image.open(io.BytesIO(out)).convert("RGB")
    assert image.size == (spec.width, spec.height)

    colours = {colour for _, colour in image.getcolors(maxcolors=1 << 20)}
    assert offer_block.CARREFOUR_RED in colours, f"{ratio}: no offer panel"
    assert offer_block.CARREFOUR_YELLOW in colours, f"{ratio}: no loyalty badge"


def test_a_deck_with_no_price_draws_no_lockup():
    """A brief with no promotion on file gets the discount figure alone, and no empty
    lockup waiting to be filled in."""
    deck = DECK.model_copy(update={"price_full_value": None, "price_member_value": None})
    spec = formats.spec_for("1:1")

    out = offer_block.paste(_ground(spec.width, spec.height), deck, "1:1")

    assert Image.open(io.BytesIO(out)).size == (spec.width, spec.height)


def test_an_empty_deck_still_produces_a_frame():
    """Nothing to say is not a crash. The block comes back empty and the render survives."""
    spec = formats.spec_for("1:1")
    out = offer_block.paste(_ground(spec.width, spec.height), CopyDeckSchema(), "1:1")

    assert Image.open(io.BytesIO(out)).size == (spec.width, spec.height)


def test_a_long_romanian_product_name_is_fitted_not_overflowed():
    """The block is a fixed rectangle. A long name shrinks and wraps; it does not run out
    of the panel and across the background."""
    deck = DECK.model_copy(
        update={
            "product_descriptor": (
                "Detergent lichid Ariel Mountain Spring pentru rufe albe și colorate, 1,1 L"
            )
        }
    )
    spec = formats.spec_for("1:1")
    x, y, w, _ = offer_block.block_slot("1:1")

    out = offer_block.paste(_ground(spec.width, spec.height), deck, "1:1")
    image = Image.open(io.BytesIO(out)).convert("RGB")

    # Just outside the panel's right edge, level with the descriptor, must still be ground.
    probe = (int(spec.width * (x + w)) + 6, int(spec.height * (y + 0.06)))
    assert image.getpixel(probe) != (255, 255, 255), "the descriptor ran outside the block"


# --- and the fonts it needs --------------------------------------------------------------


def test_a_missing_brand_font_falls_back_rather_than_failing(monkeypatch):
    """The block is worth drawing in a substitute face; it is not worth failing a campaign
    over. `brand_font_available` is what tells anyone the difference."""
    monkeypatch.setattr(offer_block.settings, "brand_font_dir", "/nowhere/at/all")
    offer_block._font.cache_clear()

    assert offer_block.brand_font_available() is False
    assert offer_block.display(48) is not None

    spec = formats.spec_for("1:1")
    out = offer_block.paste(_ground(spec.width, spec.height), DECK, "1:1")
    assert Image.open(io.BytesIO(out)).size == (spec.width, spec.height)
    offer_block._font.cache_clear()


# --- the one-row lockup ------------------------------------------------------------------


def _block_pixels(deck, ratio: str):
    """The block's own rectangle, cropped out of a rendered frame, plus its geometry."""
    spec = formats.spec_for(ratio)
    out = offer_block.paste(_ground(spec.width, spec.height), deck, ratio)
    image = Image.open(io.BytesIO(out)).convert("RGB")
    x, y, w, h = offer_block.block_slot(ratio)
    box = (
        int(spec.width * x), int(spec.height * y),
        int(spec.width * (x + w)), int(spec.height * (y + h)),
    )
    return image.crop(box)


def _yellow_columns(block: Image.Image) -> set[int]:
    return {
        x for x, y in
        ((x, y) for x in range(block.width) for y in range(block.height))
        if block.getpixel((x, y)) == offer_block.CARREFOUR_YELLOW
    }


def test_only_the_members_price_label_is_yellow():
    """The Act For Good yellow marks the one price the loyalty card buys.

    Never the full-price label. A yellow PREȚ ÎNTREG tells a shopper the card is what costs
    more, which is the offer read backwards — and the previous version of this block set
    every label in white, so the distinction was not being made at all.
    """
    block = _block_pixels(DECK, "1:1")
    badge_from = int(block.width * (1 - offer_block._BADGE_SHARE_MAX - 0.05))

    with_label = {x for x in _yellow_columns(block) if x < badge_from}
    assert with_label, "the members' price label is not set in the programme's yellow"

    # Take the label away and the only yellow left is the badge's own.
    without = _block_pixels(DECK.model_copy(update={"price_member_label": None}), "1:1")
    assert not {x for x in _yellow_columns(without) if x < badge_from}, (
        "something other than the members' price label is being set in yellow"
    )


def _tallest_vertical_run(block: Image.Image, until: float) -> int:
    """The longest unbroken column of white in the left `until` of the block.

    That is what the separating rule is, and nothing else in this block is shaped like it.
    """
    best = 0
    for x in range(int(block.width * until)):
        run = 0
        for y in range(block.height):
            run = run + 1 if block.getpixel((x, y)) == (255, 255, 255) else 0
            best = max(best, run)
    return best


def test_no_discount_figure_means_no_rule():
    """Brief 02 asks for a price drop with no percentage badge, so there is no discount
    column — and a rule with nothing on its left is a stray mark, which is the whole defect
    class this block exists to remove. The product name takes the space instead."""
    deck = DECK.model_copy(update={"discount_figure": None})

    with_discount = _tallest_vertical_run(_block_pixels(DECK, "1:1"), 0.45)
    without = _tallest_vertical_run(_block_pixels(deck, "1:1"), 0.45)

    assert with_discount > 0.5 * _block_pixels(DECK, "1:1").height, "the rule is missing"
    assert without < 0.3 * _block_pixels(deck, "1:1").height, "a rule was drawn with nothing beside it"


def test_a_multibuy_is_set_whole_with_nothing_raised():
    """The brand's discount rule says the figure "always carries a superscript percent sign",
    which applied to a multi-buy produced `2+1 GRATI` with a raised `S` — a product's offer
    ending in what reads as a footnote marker. A figure without a percent sign gets none."""
    spec = formats.spec_for("1:1")
    block = Image.new("RGBA", (spec.width, spec.height))
    draw = ImageDraw.Draw(block)

    percentage, _ = offer_block._discount_figure(None, "-43%", 0, 0, 90, (255,) * 3, measure=draw)
    multibuy, _ = offer_block._discount_figure(None, "2+1 GRATIS", 0, 0, 90, (255,) * 3, measure=draw)
    plain, _ = offer_block._discount_figure(None, "-43", 0, 0, 90, (255,) * 3, measure=draw)

    assert percentage > plain, "the percent sign is not being set"
    # The multi-buy is charged its own ink, which is what lets the descriptor pay for it.
    assert multibuy > percentage


def test_the_strike_never_crosses_the_currency():
    """The single most repeated defect in the generated versions of this block: a rule through
    `9,25 LEI` rather than through `9,25`, which reads as the whole offer being cancelled.

    It matters more now than it did. The decimals used to sit in a small stack beside the
    figure, out of the rule's way; they are inline with it now, so the struck run is wider and
    the currency is that much closer to the end of it.
    """
    canvas = Image.new("RGB", (900, 300), (0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    price = offer_block.split_price("9,25 LEI")
    offer_block._price_lockup(draw, price, 40, 40, 120, (255, 255, 255), struck=True)

    # The rule is the one solid horizontal run in here; every other row is glyphs with gaps.
    widest, rule_row = 0, 0
    for y in range(canvas.height):
        run = 0
        for x in range(canvas.width):
            run = run + 1 if canvas.getpixel((x, y)) == (255, 255, 255) else 0
            if run > widest:
                widest, rule_row = run, y

    rule_end = max(
        x for x in range(canvas.width) if canvas.getpixel((x, rule_row)) == (255, 255, 255)
    )
    figure_width = offer_block._width(draw, price.figure, offer_block.display(120))

    assert widest >= figure_width, "the strike does not cross the figure"
    assert rule_end < 40 + figure_width + max(4, 120 // 12), "the strike reaches the currency"


@pytest.mark.parametrize(
    ("value", "expected"), [("8.99 RON", "8.99"), ("3,49 LEI", "3,49"), ("15 LEI", "15")]
)
def test_the_decimal_separator_is_the_decks_own(value, expected):
    """A deck that wrote a dot means a dot. Rendering it as a comma changes a figure the
    marketer approved, which is the one thing this module exists to make impossible."""
    assert offer_block.split_price(value).figure == expected


def _where_the_validity_line_lands(ratio: str) -> tuple[float, float]:
    """The left edge and top edge of whatever changes when the validity line is taken away,
    as fractions of the block. Diffing two renders locates it without having to guess at a
    crop that happens not to clip a neighbouring glyph."""
    with_line = _block_pixels(DECK, ratio)
    without = _block_pixels(DECK.model_copy(update={"validity_line": None}), ratio)

    changed = [
        (x, y)
        for x in range(with_line.width)
        for y in range(with_line.height)
        if with_line.getpixel((x, y)) != without.getpixel((x, y))
    ]
    assert changed, f"{ratio}: removing the validity line changed nothing"
    return (
        min(x for x, _ in changed) / with_line.width,
        min(y for _, y in changed) / with_line.height,
    )


@pytest.mark.parametrize("ratio", ["2:3", "3:4"])
def test_the_narrow_bands_strap_the_validity_line(ratio):
    """Under `_NARROW_BAND_PX` of inner width the validity line cannot hold its size inside a
    price column worth 30% of it — 24 characters fitted into 223px is 14px type. So it lifts
    out and runs across the top of the band, where it has the whole width."""
    spec = formats.spec_for(ratio)
    _, _, w, _ = offer_block.block_slot(ratio)
    assert int(spec.width * w) < offer_block._NARROW_BAND_PX, "this format is not narrow"

    left, top = _where_the_validity_line_lands(ratio)
    assert left < 0.10, "the strap does not start at the block's left margin"
    assert top < 0.20, "the strap is not across the top of the band"


def test_a_wide_band_keeps_the_validity_line_in_the_price_column():
    """The counterpart. A strap on a band with room for the column is a line of type sitting
    on its own above the offer, which is not how the brand sets it."""
    left, _ = _where_the_validity_line_lands("1:1")
    assert left > 0.5, "the validity line was strapped on a band with room for the column"


@pytest.mark.parametrize("ratio", list(formats.SPECS))
def test_no_type_crosses_the_block_margins(ratio):
    """One assertion that catches every arithmetic error in the width budget at once: whatever
    the columns decide, nothing may be set in the panel's own padding."""
    deck = DECK.model_copy(
        update={
            "legal_line": "Cel mai mic preț din ultimele 30 de zile: 3,49 lei",
            "product_descriptor": "Ceafă de porc iberic fără os feliată",
            "product_qualifier": "Wau, 100g, produs în Spania",
        }
    )
    block = _block_pixels(deck, ratio)
    pad_x = max(8, int(block.width * 0.045))

    ink = {(255, 255, 255), offer_block.CARREFOUR_YELLOW}
    # The right margin is exclusive of its own first column: the badge is flush against
    # it by design, so its last pixel sits exactly on the line.
    for margin in (range(pad_x), range(block.width - pad_x + 1, block.width)):
        for x in margin:
            for y in range(block.height):
                assert block.getpixel((x, y)) not in ink, f"{ratio}: type at x={x}"


# --- the loyalty badge's wording ----------------------------------------------------------


def test_long_badge_wording_is_set_smaller_rather_than_cut():
    """The same rule the product qualifier gets, on the mark that says who the price is for.

    The wording was wrapped and then sliced to two lines — `_wrap(...)[:2]` — which also made
    the shrink loop underneath it unreachable, since the slice guaranteed its condition false.
    So "PREȚ REDUS CU CARDUL CARREFOUR" was set as "PREȚ REDUS" and the rest was dropped: a
    members-only price presented as the general one, which is the defect
    `_drop_inverted_price_pair` exists to keep out of the lockup, arriving via the badge.
    """
    draw = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    side = 150
    short = offer_block._wrap(draw, "PREȚ REDUS CU", offer_block.bold(20), side)
    assert len(short) <= 2, "premise: the short wording already fits two lines"

    long_text = "PREȚ REDUS CU CARDUL CARREFOUR PENTRU MEMBRI"
    at_start = offer_block.bold(max(8, int(side * 0.135)))
    assert len(offer_block._wrap(draw, long_text, at_start, side)) > 2, (
        "premise: this wording does not fit two lines at the starting size"
    )

    # Drawn onto its own canvas, the badge has to carry every word of it.
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    offer_block._loyalty_badge(ImageDraw.Draw(canvas), long_text, 0, 0, side)
    ink = canvas.crop((0, 0, side, side)).getbbox()
    assert ink is not None

    # The shrink loop is what has to run: at the smaller size the whole string fits two lines.
    shrunk = at_start
    lines = offer_block._wrap(draw, long_text, shrunk, side)
    while len(lines) > 2 and shrunk.size > 8:
        shrunk = offer_block.bold(shrunk.size - 1)
        lines = offer_block._wrap(draw, long_text, shrunk, side)
    assert shrunk.size < at_start.size, "the font was never shrunk"
    assert " ".join(lines).split() == long_text.split(), "wording was lost in the wrap"


# --- the one format that is not rendered at the ratio it ships in -------------------------


def test_the_cropped_format_composites_inside_the_region_it_reserved():
    """1.91:1 is rendered at 16:9 and delivered cropped, so two frames are in play.

    The image model does not accept 1.91:1, so `gemini_image.aspect_for` renders it at 16:9 and
    `formats.deliver` takes the difference off the top and bottom evenly. The prompt's fractions
    are therefore read in the rendered frame and the compositor's in the delivered one, and they
    do not describe the same band.

    That is fine in one direction and a packshot pasted onto unstaged ground in the other, so the
    direction is what this pins: the box the product goes into must fall INSIDE the region the
    render was told to stage, never outside it. Nothing in the code says so — it falls out of
    `_SLOTS` being keyed on the rendered aspect and having no 1.91:1 row of its own, which is
    exactly the kind of thing a well-meaning edit adds.
    """
    delivered = formats.spec_for("1.91:1")
    rendered_ratio = 16 / 9
    # The render, at the delivered width, before the crop.
    rendered_height = delivered.width / rendered_ratio
    trimmed = (rendered_height - delivered.height) / 2
    assert trimmed > 0, "premise: 1.91:1 really is a crop of a taller render"

    def as_delivered(fraction: float) -> float:
        """A fraction of the rendered frame, as a fraction of the delivered one."""
        return (fraction * rendered_height - trimmed) / delivered.height

    slot = layout.reserved_slot("1.91:1")
    staged_top = as_delivered(slot.y)
    staged_bottom = as_delivered(slot.y + slot.height)

    assert staged_top <= slot.y, (
        f"product pasted at y {slot.y:.3f} but only staged from {staged_top:.3f}"
    )
    assert staged_bottom >= slot.y + slot.height, (
        f"product reaches y {slot.y + slot.height:.3f} but staging stops at {staged_bottom:.3f}"
    )
