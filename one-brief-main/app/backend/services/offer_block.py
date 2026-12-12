"""The offer block, typeset rather than generated.

Everything else in a campaign visual is meant to be different every time — the ground, the
light, the way the product is staged, the headline. The offer block is meant to be identical
every time. It is the same red panel with the same lockup in it week after week, and only
the numbers change.

Asking an image model for that does not work, and the reason is not that the prompt was too
vague. Across four consecutive Carrefour renders the product descriptor moved inside the
panel and back out of it, the unit price landed on the background twice, the loyalty badge
sat inside the block and then beside it, the strike-through crossed the currency three times
out of four, and the roundel came back with "Carrefour" curved round its rim as letter-shaped
noise. Every one of those already had a rule against it in the prompt. A model sampling a
layout will sample a different one, and no amount of further instruction changes that.

So the block is drawn here, from the copy deck, with Pillow — the same reasoning that makes
`services.compositing` paste the product's real pixels rather than let the model redraw the
pack. Two things follow that the prompt could never buy:

  * The type is set, not drawn. PREȚ keeps its comma-below because a font has one, and no
    stray tick appears between REDUS and CU because nothing is inventing letterforms.
  * The figures are the copy deck's, character for character. A price cannot drift here; it
    is the same string the marketer approved, rendered.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core.config import settings
from schemas.ai import AnchorSchema

# Sampled off the brand's own rendered artwork rather than guessed. The block is a flat red
# panel, the loyalty badge a yellow rounded square, and the type on both is white or navy.
CARREFOUR_RED = (176, 24, 40)
CARREFOUR_YELLOW = (248, 216, 40)
CARREFOUR_NAVY = (3, 21, 61)
WHITE = (255, 255, 255)

#: Where the block sits, as fractions of the frame: (x, y, width, height).
#:
#: A full-width band near the bottom on every format, which is what the brand's own approved
#: artwork does (`app/gallery/carrefour-ro-ceafa-iberic-1x1.png`: x 4.1%, y 68.2%, 92.0% wide,
#: 21.9% tall). It replaces a half-width block that sat bottom-left with the product beside
#: it, and the reason is the lockup rather than the panel: the offer reads left to right as
#: one row — discount, rule, product name, prices, badge — and a row needs width. Squeezed
#: into half a square canvas that row has to stack, and stacked it stops being the thing a
#: shopper recognises from the leaflet.
#:
#: Two numbers generate the table:
#:
#:   * Every block's bottom edge is at y+h = 0.900. `_FOOTER_HEIGHT` sets the footer line at
#:     0.945, so 0.900 leaves 4.5% of clear air between the two. On the shortest frame the
#:     studio ships (1.91:1 at 628px) that is 28px, which is just clear of the ~18px the
#:     footer's own `_fit` call lands on there.
#:   * The side margin is 3.5–4.5%, matching the brand's stated clear space. It widens on the
#:     frames wide enough not to miss the pixels and tightens on the three narrowest bands,
#:     where every pixel of inner width is being spent on the row.
#:
#: Heights are then chosen to land the band between 194 and 276 delivered pixels, which is
#: what the six-row price column needs. Below about 190px the member price falls under 40px
#: of cap height and stops reading across an aisle, which is the one thing this block is for.
#: 1.91:1 gets 31% of its height for that reason and it is arithmetic, not a design choice —
#: a short frame pays for the same band in a much larger fraction of itself.
#:
#: None of these ever overlaps the product's rectangle in `services.layout`: the two are
#: printed onto the same frame and a collision puts the packshot through the price. With the
#: block full width the product no longer stands beside it — it is banded above it on every
#: format. `test_offer_block` holds both tables to that.
_BLOCKS: dict[str, tuple[float, float, float, float]] = {
    #            x      y      w      h        band px   inner px
    "1:1": (0.045, 0.685, 0.910, 0.215),  # 258      1092
    "4:5": (0.045, 0.720, 0.910, 0.180),  # 243       982
    "9:16": (0.045, 0.770, 0.910, 0.130),  # 249       982
    "5:4": (0.045, 0.640, 0.910, 0.260),  # 249      1092
    "3:4": (0.035, 0.685, 0.930, 0.215),  # 258       837   narrow
    "2:3": (0.035, 0.670, 0.930, 0.230),  # 276       744   narrow
    "1.91:1": (0.040, 0.590, 0.920, 0.310),  # 194      1104
    "16:9": (0.040, 0.665, 0.920, 0.235),  # 253      1766
    "4:3": (0.040, 0.635, 0.920, 0.265),  # 238      1104
    "3:2": (0.040, 0.610, 0.920, 0.290),  # 231      1104
    "21:9": (0.035, 0.615, 0.930, 0.285),  # 234      1785
}

#: Below this many pixels of inner width, the validity line lifts out of the price column and
#: runs as its own strap across the top of the band.
#:
#: The row's proportions are scale-invariant — every column is a fraction of the inner width —
#: so shrinking the frame shrinks everything together and nothing breaks. What does not scale
#: is the copy: the validity line is 24 characters fixed by the calendar, and in a price column
#: worth 30% of a 744px band that is 14px type on an 800px tile. Only 2:3 (744px) and 3:4
#: (837px) fall under; 4:5 and 9:16 both have 982px and set it in the column as normal.
_NARROW_BAND_PX = 880

#: The footer line, which is not part of the block but is just as fixed.
_FOOTER_HEIGHT = 0.055

#: The stage-4 technique fields that describe this block rather than the artwork around it,
#: and the brand-DNA fields that do the same.
#:
#: They are read off the references as instructions — "'-44%' in oversized white italic
#: condensed caps at the left end of the offer panel", "validity range '08 iulie – 14 iulie'
#: at the panel's top-right" — and while the model was drawing the block that is exactly what
#: they were for. Once the studio prints it they are instructions to build the thing the
#: studio is about to print over, and the model follows them: the Ariel visual came back with
#: a crimson panel carrying another campaign's -44% and another campaign's July dates, and
#: the real block was then pasted on top of it. Two panels, two loyalty badges, two footer
#: lines overprinted on each other.
#:
#: So `services.prompts` withholds these when the block is typeset. What stays is everything
#: about the frame the block sits in — the archetype, the colour roles, the type system —
#: because the layout still has to leave the right room in the right place.
TECHNIQUE_ELEMENTS = (
    "discount_badge_handling",
    "price_lockup",
    "date_and_legal",
    "footer_treatment",
)

DNA_FIELDS = ("price_lockup_rules", "loyalty_badge")


def block_slot(format_hint: str | None) -> tuple[float, float, float, float]:
    """The rectangle the offer block occupies, for a given output format."""
    from services import formats
    from services.gemini_image import aspect_for

    ratio = formats.canonical(format_hint) or formats.DEFAULT
    return _BLOCKS.get(ratio) or _BLOCKS.get(aspect_for(format_hint)) or _BLOCKS["1:1"]


# --- fonts -----------------------------------------------------------------------------

# Faces to fall back through when the brand's own file is not in `brand_font_dir`. The
# result is legible and internally consistent; it is not the brand's face, and on the one
# element this module exists to make consistent that difference shows.
_FALLBACKS = (
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


@lru_cache(maxsize=64)
def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """A font file at a size, or the closest thing available.

    Cached because a block sets a dozen strings and Pillow re-reads the file on every call.
    """
    candidates = [Path(settings.brand_font_dir) / name, *(Path(p) for p in _FALLBACKS)]
    for path in candidates:
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def display(size: int) -> ImageFont.FreeTypeFont:
    return _font(settings.brand_font_display, size)


def bold(size: int) -> ImageFont.FreeTypeFont:
    return _font(settings.brand_font_bold, size)


def regular(size: int) -> ImageFont.FreeTypeFont:
    return _font(settings.brand_font_regular, size)


def brand_font_available() -> bool:
    """Whether the brand's own faces are on disk, rather than a substitute."""
    directory = Path(settings.brand_font_dir)
    return all(
        (directory / name).is_file()
        for name in (
            settings.brand_font_display,
            settings.brand_font_bold,
            settings.brand_font_regular,
        )
    )


# --- measuring -------------------------------------------------------------------------


def _width(draw: ImageDraw.ImageDraw, text: str, font) -> int:
    return int(draw.textlength(text, font=font))


def _fit(draw: ImageDraw.ImageDraw, text: str, font_for, limit: int, start: int, floor: int):
    """The largest size at or below `start` that sets `text` within `limit`.

    Type is fitted to its space rather than the space surrendered to the type — the block is
    a fixed rectangle and a long Romanian product name has to live inside it.
    """
    size = start
    while size > floor:
        font = font_for(size)
        if _width(draw, text, font) <= limit:
            return font
        size -= 1
    return font_for(floor)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, limit: int) -> list[str]:
    lines: list[str] = []
    words = text.split()
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if _width(draw, candidate, font) <= limit or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


@dataclass(frozen=True)
class _Price:
    """A price split the way the brand sets it: the figure, then the currency beside it."""

    integer: str
    decimals: str
    currency: str
    separator: str = ","

    @property
    def figure(self) -> str:
        """The number as the deck wrote it, separator and all."""
        if not self.decimals:
            return self.integer
        return f"{self.integer}{self.separator}{self.decimals}"


def split_price(value: str | None) -> _Price | None:
    """`'104,97 LEI'` -> integer 104, decimals 97, currency LEI, separator ','.

    The brand's lockup is one large number with the currency small and raised against its
    right shoulder. Splitting here rather than in the prompt is what makes that arrangement
    reproducible instead of a description the model interprets afresh each time.

    The separator is carried rather than assumed. A deck that wrote "8.99 RON" means a dot,
    and a lockup that sets it as a comma has changed a figure the marketer approved — which
    is the one thing this module exists to make impossible.
    """
    if not value or not value.strip():
        return None
    text = value.strip()
    digits = "".join(ch for ch in text if ch.isdigit() or ch in ",.")
    currency = text.replace(digits, "").strip() or "LEI"
    if not digits:
        return None
    for separator in (",", "."):
        if separator in digits:
            integer, _, decimals = digits.partition(separator)
            return _Price(integer.strip(), decimals.strip()[:2], currency.upper(), separator)
    return _Price(digits, "", currency.upper())


# --- drawing ---------------------------------------------------------------------------


def _price_lockup(
    draw: ImageDraw.ImageDraw | None,
    price: _Price,
    x: int,
    y: int,
    integer_size: int,
    colour,
    struck: bool,
    measure: ImageDraw.ImageDraw | None = None,
) -> tuple[int, int]:
    """One price, set as the brand sets it. Returns the width and height it took.

    The whole figure is set large — `7,99`, separator and decimals included — with only the
    currency small and raised against its right shoulder. The decimals used to be stacked
    under the currency in a two-line block, which is not what the brand's own approved
    artwork does: there the number reads as one number, and only `LEI` is small.

    A strike-through, when the offer calls for one, crosses the FIGURE only. Ruling through
    the currency is the single most repeated defect in the generated versions of this block,
    and it turns a legible offer into a crossed-out one. It matters more now than it did:
    with the decimals inline they share the struck run, so a rule a few pixels too long
    reaches the currency rather than an empty stack.

    Pass `draw=None` to measure without drawing — the column is laid out from its measured
    width before anything is committed to the canvas.
    """
    ruler = measure or draw
    assert ruler is not None, "measuring needs a draw context"

    figure = price.figure
    figure_font = display(integer_size)
    currency_font = bold(max(10, int(integer_size * 0.30)))

    figure_width = _width(ruler, figure, figure_font)
    if draw is not None:
        draw.text((x, y), figure, font=figure_font, fill=colour)

    # Measured off the glyphs rather than off the nominal size: a display face's cap height
    # is nowhere near its point size, and the currency has to sit on the figure's shoulder
    # while the rule crosses its middle.
    left, cap_top, _, baseline = figure_font.getbbox(figure)
    gap = max(4, integer_size // 12)
    currency_x = x + figure_width + gap

    currency_width = 0
    if price.currency:
        if draw is not None:
            draw.text(
                (currency_x, y + cap_top - currency_font.getbbox(price.currency)[1]),
                price.currency, font=currency_font, fill=colour,
            )
        currency_width = _width(ruler, price.currency, currency_font)

    if struck and draw is not None:
        # Across the figure's own width and no further. `thickness` is a sixteenth of the
        # size and `gap` a twelfth, so the rule's right end always stops short of where the
        # currency starts — that inequality is what keeps the promise above.
        rule_y = y + (cap_top + baseline) // 2
        thickness = max(2, integer_size // 16)
        draw.line(
            [(x + left - thickness, rule_y), (x + figure_width + thickness, rule_y)],
            fill=colour,
            width=thickness,
        )

    return figure_width + gap + currency_width, baseline - cap_top


def _discount_figure(
    draw: ImageDraw.ImageDraw | None,
    text: str,
    x: int,
    y: int,
    size: int,
    colour,
    measure: ImageDraw.ImageDraw | None = None,
) -> tuple[int, int]:
    """The discount, set with its percent sign small and raised. Returns width and height.

    Only when the string actually ends in one. The brand's discount rule was read off
    references that happened to be percentage offers, so it says the figure "always carries a
    superscript percent sign" — and applied to a multi-buy that produces `2+1 GRATI`+raised
    `S`, a figure whose last letter reads as a footnote marker. A string that does not end in
    `%` is set whole, at one size, with nothing raised and nothing added.
    """
    ruler = measure or draw
    assert ruler is not None, "measuring needs a draw context"

    stem, percent = (text[:-1].rstrip(), "%") if text.endswith("%") else (text, "")
    stem_font = display(size)
    stem_width = _width(ruler, stem, stem_font)
    _, cap_top, _, baseline = stem_font.getbbox(stem)
    if draw is not None:
        draw.text((x, y), stem, font=stem_font, fill=colour)

    if not percent:
        return stem_width, baseline - cap_top

    percent_font = display(max(8, int(size * 0.48)))
    gap = max(3, size // 20)
    if draw is not None:
        draw.text(
            (x + stem_width + gap, y + cap_top - percent_font.getbbox(percent)[1]),
            percent, font=percent_font, fill=colour,
        )
    return stem_width + gap + _width(ruler, percent, percent_font), baseline - cap_top


def _loyalty_badge(
    draw: ImageDraw.ImageDraw, text: str, x: int, y: int, size: int
) -> None:
    """The yellow loyalty badge: the wording set straight, once, and a plain roundel.

    No type is curved around the roundel's rim. Curved small type is what came back as
    "Carrefour" written twice in letter-shaped noise, and an empty rim is always better.
    """
    draw.rounded_rectangle(
        [x, y, x + size, y + size], radius=int(size * 0.16), fill=CARREFOUR_YELLOW
    )
    centre_x = x + size // 2
    inset = int(size * 0.08)

    # The wording takes the top third, wrapped to fit and shrunk until it does. Whatever it
    # needs, the roundel starts below it — the two never share a row.
    # Shrunk until it fits two lines, never clipped to two lines. Slicing the wrap to `[:2]`
    # made this loop unreachable and silently dropped the rest of the wording — "PREȚ REDUS CU
    # CARDUL" set as "PREȚ REDUS", which is the same defect `render` refuses to make of the
    # product qualifier, on the one mark that states who the price is for.
    label_font = bold(max(8, int(size * 0.135)))
    lines = _wrap(draw, text.upper(), label_font, size - inset * 2)
    while len(lines) > 2 and label_font.size > 8:
        label_font = bold(label_font.size - 1)
        lines = _wrap(draw, text.upper(), label_font, size - inset * 2)
    line_height = int(label_font.size * 1.12)

    text_y = y + inset
    for line in lines:
        draw.text(
            (centre_x - _width(draw, line, label_font) // 2, text_y),
            line,
            font=label_font,
            fill=CARREFOUR_NAVY,
        )
        text_y += line_height

    # The roundel fills what is left, and its words are set straight across the middle. The
    # rim stays plain: curved small type is what came back as "Carrefour" written twice in
    # letter-shaped noise, and an empty rim is always better than a ring of nonsense.
    available = (y + size - inset) - text_y
    # The wording is set at whatever size it takes; the roundel takes what is left. When that
    # is nothing — a badge small enough, or wording long enough, that the two lines have used
    # the square up — the roundel is left off rather than drawn past the badge's edge. A mark
    # hanging over the price beside it is worse than a mark that is not there.
    if available < 14:
        return
    ring = max(6, min(available, size - inset * 2) // 2)
    centre_y = text_y + ring + max(0, (available - ring * 2) // 2)
    draw.ellipse(
        [centre_x - ring, centre_y - ring, centre_x + ring, centre_y + ring],
        fill=CARREFOUR_NAVY,
    )
    mark_font = bold(max(6, int(ring * 0.42)))
    words = ("ACT", "FOR", "GOOD")
    step = int(mark_font.size * 1.05)
    top = centre_y - (step * len(words)) // 2
    for offset, word in enumerate(words):
        draw.text(
            (centre_x - _width(draw, word, mark_font) // 2, top + offset * step),
            word,
            font=mark_font,
            fill=CARREFOUR_YELLOW,
        )


# --- the price column --------------------------------------------------------------------

#: The price column's rows, top to bottom: which deck field, at what fraction of the block's
#: height, in which face and colour, and whether it is a price lockup rather than plain text.
#: Measured off the brand's approved artwork rather than chosen.
#:
#: Exactly one of them is yellow, and it is the members' price label. The yellow is the Act
#: For Good programme's colour and it marks the one price the card buys. Never the full-price
#: label: a yellow PREȚ ÎNTREG tells a shopper the loyalty card is what costs more, which is
#: the same reading failure `gemini_text` strips an inverted price pair to avoid.
_PRICE_ROWS: tuple[tuple[str, float, str, tuple, bool], ...] = (
    ("validity_line", 0.075, "regular", WHITE, False),
    ("price_full_label", 0.100, "bold", WHITE, False),
    ("price_full_value", 0.155, "display", WHITE, True),
    ("price_member_label", 0.100, "bold", CARREFOUR_YELLOW, False),
    ("price_member_value", 0.390, "display", WHITE, True),
    ("unit_price_line", 0.100, "regular", WHITE, False),
)

_FACES = {"display": display, "bold": bold, "regular": regular}

#: How tightly the column's rows sit. They are never stretched to fill the height they are
#: given — stretched leading is what stops a lockup reading as the same lockup week to week.
_PRICE_LEADING = 1.12

#: The smallest the members' price may be set. Under this it stops being readable at arm's
#: length, which is the only job the figure has.
_PRICE_INTEGER_MIN = 22


def _price_column(
    draw: ImageDraw.ImageDraw,
    deck,
    height: int,
    scale: float,
    skip: frozenset[str] = frozenset(),
) -> list[tuple]:
    """The column's rows at `scale`, each measured. Nothing is drawn.

    A row whose deck field is empty is simply not in the list, which is what makes every
    "no validity line" / "no unit price" / "no price at all" case fall out for free instead
    of needing a branch of its own.
    """
    member = split_price(getattr(deck, "price_member_value", None))
    rows: list[tuple] = []

    for field, fraction, face, colour, is_price in _PRICE_ROWS:
        if field in skip:
            continue
        value = getattr(deck, field, None)
        if not value:
            continue
        size = max(8, int(height * fraction * scale))

        if is_price:
            price = split_price(value)
            if price is None:
                continue
            # Struck only on the full price, and only when there is a members' price to
            # strike it in favour of. Never rule through the only price you have.
            struck = field == "price_full_value" and member is not None
            size = max(_PRICE_INTEGER_MIN, size)
            width, ink = _price_lockup(None, price, 0, 0, size, colour, struck, measure=draw)
            rows.append(("price", price, size, colour, struck, width, ink))
        else:
            font = _FACES[face](size)
            text = value.upper() if field.endswith("_label") else value
            rows.append(
                ("text", text, font, colour, False, _width(draw, text, font), int(size))
            )

    return rows


def _price_column_size(rows: list[tuple]) -> tuple[int, int]:
    if not rows:
        return 0, 0
    return (
        max(row[5] for row in rows),
        sum(int(row[6] * _PRICE_LEADING) for row in rows),
    )


def _draw_price_column(draw: ImageDraw.ImageDraw, rows: list[tuple], x: int, top: int) -> None:
    y = top
    for kind, value, font_or_size, colour, struck, _, ink in rows:
        if kind == "price":
            _price_lockup(draw, value, x, y, font_or_size, colour, struck)
        else:
            draw.text((x, y), value, font=font_or_size, fill=colour)
        y += int(ink * _PRICE_LEADING)


# --- the block ---------------------------------------------------------------------------

#: How the row's width is shared out. The two right-hand columns carry the figures the block
#: exists for, so they are awarded first and the descriptor takes what is left — a long
#: Romanian product name shrinks the name, never the price.
_BADGE_SHARE_MAX = 0.17  # a badge wider than a sixth of the row stops reading as a mark
_DISCOUNT_SHARE_MAX = 0.30  # a ceiling; the column is charged its measured ink, not this
_PRICE_SHARE_MIN = 0.24
_PRICE_SHARE_MAX = 0.36
#: With no discount figure or no badge beside it, the price may take one notch more. One
#: notch, not the whole frame: brief 02 asks for a price that is "discret dar lizibil".
_PRICE_SHARE_ALONE = 0.40
_DESCRIPTOR_SHARE_MIN = 0.18  # a product name below this is unreadable at any size
_DISCOUNT_MIN = 16


def render(deck, size: tuple[int, int]) -> Image.Image:
    """The offer block at `size`, as an RGBA image ready to paste.

    One horizontal row, left to right: the discount figure, a thin rule, the product name,
    the price column, the loyalty badge. That is the arrangement on the brand's own approved
    artwork, and it is the arrangement a shopper already knows from the leaflet.

    Two structural ideas carry every awkward case:

      * **The row is a list of optional columns**, measured and then laid left to right. A
        column that is not present is simply not in the list, so it leaves no hole and needs
        no branch. A brief with no discount figure — which is brief 02, and the reason this
        matters — gets the product name where the discount would have been, and no rule,
        because a rule with nothing on its left is a stray mark.
      * **The price column is a list of optional rows**, measured and then centred. Same
        reasoning on the other axis.

    The two straps are what a fixed rectangle costs. The legal disclosure is set along the
    bottom inside the panel, because OUG 34/2022 wants it legible and next to the price and
    on the ground below the block it would land on photography. On the narrowest bands the
    validity line lifts out of the price column into a strap of its own — see
    `_NARROW_BAND_PX`.
    """
    width, height = size
    block = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(block)
    draw.rounded_rectangle(
        [0, 0, width - 1, height - 1], radius=int(height * 0.13), fill=CARREFOUR_RED
    )

    # Separate pads on the two axes. One `int(width * 0.05)` used for both is the obvious
    # thing to write and it is fatal on a band: 5% of a 1766px-wide 16:9 block is 88px of
    # vertical padding out of 253px of height, and the row has nowhere left to go.
    pad_x = max(8, int(width * 0.045))
    pad_y = max(6, int(height * 0.085))
    inner = width - pad_x * 2

    # --- the two straps, measured and reserved before the row gets its height ---
    validity = getattr(deck, "validity_line", None)
    strapped = frozenset({"validity_line"}) if (inner < _NARROW_BAND_PX and validity) else frozenset()

    legal = getattr(deck, "legal_line", None)
    legal_height = int(height * 0.10) if legal else 0

    row_top = pad_y + (int(height * 0.11) if strapped else 0)
    row_height = max(1, height - pad_y - legal_height - row_top)

    if strapped:
        font = _fit(draw, validity, regular, inner, max(9, int(height * 0.085)), 8)
        draw.text((pad_x, pad_y), validity, font=font, fill=WHITE)

    if legal:
        font = _fit(draw, legal, regular, inner, max(9, int(height * 0.075)), 7)
        draw.text((pad_x, height - pad_y - legal_height), legal, font=font, fill=WHITE)

    # --- columns, awarded right to left ---
    badge_text = getattr(deck, "loyalty_badge_text", None)
    badge_side = min(int(row_height * 0.80), int(inner * _BADGE_SHARE_MAX)) if badge_text else 0

    discount = getattr(deck, "discount_figure", None)
    price_cap = _PRICE_SHARE_ALONE if (not discount or not badge_text) else _PRICE_SHARE_MAX

    rows = _price_column(draw, deck, height, 1.0, skip=strapped)
    natural, _ = _price_column_size(rows)
    price_width = 0
    if rows:
        price_width = int(
            min(max(natural, _PRICE_SHARE_MIN * inner), price_cap * inner)
        )
        # Shrink the whole column together until its widest row fits what it was awarded.
        # Scaling one factor rather than each row keeps the size relationships between the
        # label, the struck price and the members' price, which are what make the lockup
        # recognisable.
        scale = 1.0
        while scale > 0.45:
            widest, stack = _price_column_size(rows)
            if widest <= price_width and stack <= row_height:
                break
            scale -= 0.06
            rows = _price_column(draw, deck, height, scale, skip=strapped)
        price_width = max(price_width, _price_column_size(rows)[0])

    gap = max(4, pad_x // 2)
    taken = badge_side + (gap if badge_side else 0) + price_width + (gap if price_width else 0)

    discount_width = 0
    discount_size = 0
    if discount:
        room = int(min(_DISCOUNT_SHARE_MAX * inner, inner - taken - _DESCRIPTOR_SHARE_MIN * inner))
        discount_size = int(row_height * 0.72)
        while discount_size > _DISCOUNT_MIN:
            discount_width = _discount_figure(
                None, discount, 0, 0, discount_size, WHITE, measure=draw
            )[0]
            if discount_width <= room:
                break
            discount_size -= 2
        discount_width = _discount_figure(
            None, discount, 0, 0, discount_size, WHITE, measure=draw
        )[0]

    # --- and now laid out, left to right ---
    column = pad_x

    if discount:
        _discount_figure(
            draw, discount, column, row_top + (row_height - discount_size) // 2,
            discount_size, WHITE, measure=draw,
        )
        column += discount_width + gap

    descriptor = getattr(deck, "product_descriptor", None)
    qualifier = getattr(deck, "product_qualifier", None)
    descriptor_room = max(1, width - pad_x - column - taken)

    # The rule separates the discount from whatever is on its right. Drawn only when there is
    # a discount column AND something for it to be separated from — a rule at the end of a
    # row is the "stray mark between two words" defect in another costume.
    if discount and (descriptor or rows):
        rule_x = column - gap // 2
        draw.line(
            [(rule_x, row_top + int(row_height * 0.14)),
             (rule_x, row_top + int(row_height * 0.86))],
            fill=WHITE, width=max(2, int(row_height * 0.035)),
        )

    if descriptor:
        # Fitted on the longest single word first, so no word can overflow at any wrap, then
        # shrunk until the wrapped name AND the qualifier under it fit the height as well as
        # the width. Both halves of that are load-bearing: a qualifier set at a fixed ratio
        # of the name's size and never measured is how "Wau, 100g, produs în Spania" ended up
        # printed across the price, and a stack centred in a row it is taller than spills out
        # of the top of the panel rather than being clipped by it.
        font = _fit(
            draw, max(descriptor.split(), key=len), bold, descriptor_room,
            int(row_height * 0.30), 10,
        )
        # Every line of both strings is measured, and the type shrinks until all of them fit.
        # Nothing is clipped to a line count: capping the qualifier at two lines set
        # "Wau, 100g, produs în Spania" as "Wau, 100g, produs în" and dropped the country of
        # origin, which is a claim the marketer made about the product and not a line the
        # layout gets a vote on. Set it smaller, or set it on more lines — never less of it.
        lines, qualifier_lines, qualifier_font, stack = [], [], None, 0
        while True:
            lines = _wrap(draw, descriptor, font, descriptor_room)
            qualifier_font = regular(max(9, int(font.size * 0.88))) if qualifier else None
            qualifier_lines = (
                _wrap(draw, qualifier, qualifier_font, descriptor_room)
                if qualifier_font is not None
                else []
            )
            stack = int(font.size * 1.18) * len(lines) + int(
                (qualifier_font.size * 1.25) * len(qualifier_lines) if qualifier_font else 0
            )
            if stack <= row_height or font.size <= 10:
                break
            font = bold(font.size - 1)

        text_y = row_top + max(0, (row_height - stack) // 2)
        for line in lines:
            draw.text((column, text_y), line, font=font, fill=WHITE)
            text_y += int(font.size * 1.18)
        for line in qualifier_lines:
            draw.text((column, text_y), line, font=qualifier_font, fill=WHITE)
            text_y += int(qualifier_font.size * 1.25)

    if rows:
        _, stack = _price_column_size(rows)
        price_x = width - pad_x - badge_side - (gap if badge_side else 0) - price_width
        _draw_price_column(draw, rows, price_x, row_top + max(0, (row_height - stack) // 2))

    if badge_side:
        _loyalty_badge(
            draw,
            badge_text,
            width - pad_x - badge_side,
            row_top + (row_height - badge_side) // 2,
            badge_side,
        )

    return block


def paste(scene_bytes: bytes, deck, format_hint: str | None) -> bytes:
    """Draw the offer block, and the footer line, onto a rendered scene.

    The scene was rendered with this rectangle held empty — see section 6 of the composition
    prompt — so this lands on continuous background rather than over anything.
    """
    scene = Image.open(io.BytesIO(scene_bytes)).convert("RGBA")
    x, y, w, h = block_slot(format_hint)
    size = (max(1, int(scene.width * w)), max(1, int(scene.height * h)))
    block = render(deck, size)
    scene.alpha_composite(block, (int(scene.width * x), int(scene.height * y)))

    footer = getattr(deck, "footer_line", None)
    if footer:
        draw = ImageDraw.Draw(scene)
        font = _fit(
            draw, footer, bold, int(scene.width * 0.9),
            max(11, int(scene.height * 0.030)), 10,
        )
        # Centred, which is where the brand's approved artwork sets it. It used to be flushed
        # right, against a block that stopped at half the frame's width — under a full-width
        # band a right-flushed footer lines up with the block's right edge and reads as part
        # of it rather than as the permanent line it is.
        draw.text(
            ((scene.width - _width(draw, footer, font)) // 2,
             scene.height - int(scene.height * _FOOTER_HEIGHT)),
            footer,
            font=font,
            fill=WHITE,
        )

    buffer = io.BytesIO()
    scene.convert("RGB").save(buffer, format="PNG")
    return buffer.getvalue()


def anchor(format_hint: str | None) -> AnchorSchema:
    """The block's rectangle, in the same shape the prompt and the layout code speak."""
    x, y, w, h = block_slot(format_hint)
    return AnchorSchema(x=x, y=y, width=w, height=h)
