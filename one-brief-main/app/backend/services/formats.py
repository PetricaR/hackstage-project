"""The output formats this studio ships, and the one it falls back to.

A brief that doesn't name a format used to stop the pipeline and ask. It is the one open
question that never had a useful answer: the marketer picks whatever the placement wants,
and the placement is almost always Google — where the accepted asset sizes are published and
not negotiable. So the house standard is Google's own image-asset spec:

  1:1     1200x1200   square         required by Google Ads on every campaign
  1.91:1  1200x628    landscape      required by Google Ads on every campaign
  4:5     1080x1350   portrait       Meta's native feed portrait
  16:9    1920x1080   wide           in-store screens and YouTube
  9:16    1080x1920   story          Stories, Shorts, Reels, TikTok
  21:9    1920x823    ultra-wide     carrefour.ro desktop hero
  3:2     1200x800    card           site and app tiles
  2:3      800x1200   card portrait  site and app tiles
  5:4     1200x960    near-square    newsletter and app cards
  3:4      900x1200   portrait       catalogue, digital leaflet
  4:3     1200x900    landscape      catalogue, digital leaflet

`DEFAULT` is the square: it is one of Google's two required assets, it survives every crop
Google applies, and it is the format the Carrefour Romania references are mostly drawn in,
so the matching engine has the most to work from.

Every ratio here is either one the image model renders natively or a small centred crop off
one that it does. 1.91:1 is the crop that matters most: the model does not accept it, so it
renders at 16:9 (1.78:1) and is delivered at 1200x628, taking 4% of the frame height off the
top and bottom evenly — which the reserved product slot is sized with margin for. 21:9 is
native, so the desktop hero is not a crop of anything.

What is deliberately NOT here, and why:

  * True print. A4 at 300dpi is 2480x3508, and the renderer tops out below that at the
    configured image size — a leaflet page would be upscaled and its type would not hold on
    paper. The catalogue entries above are digital catalogue sizes. Print needs a 4K render
    at minimum and probably a separate path for the type layer.
  * The small IAB units — 300x250, 728x90, 300x600. Not because the ratios are unreachable
    (8:1 and 1:4 both render) but because there is no artwork to be had at that size: a
    728x90 leaderboard leaves about 90px of height for a logo, a headline, a price lockup
    and a legal line. These are built by re-laying-out a master, which is a different
    feature from generating one.
"""

import io
from dataclasses import dataclass

from PIL import Image

DEFAULT = "1:1"


@dataclass(frozen=True)
class FormatSpec:
    """A format we ship, as Google specifies it."""

    ratio: str
    width: int
    height: int
    label: str
    note: str


SPECS: dict[str, FormatSpec] = {
    # --- Paid social and Google, where the sizes are published and not negotiable ---
    "1:1": FormatSpec("1:1", 1200, 1200, "Square", "Required Google Ads asset; Meta feed"),
    "1.91:1": FormatSpec("1.91:1", 1200, 628, "Landscape", "Required Google Ads asset"),
    # Meta's own native portrait size. Delivering under it and letting Meta upscale costs
    # sharpness on the single most-served asset in the set.
    "4:5": FormatSpec("4:5", 1080, 1350, "Portrait", "Meta feed, mobile-first placements"),
    "9:16": FormatSpec("9:16", 1080, 1920, "Story", "Stories, Shorts, Reels, TikTok"),
    # --- Screens ---
    "16:9": FormatSpec("16:9", 1920, 1080, "Wide", "In-store screens, YouTube"),
    "21:9": FormatSpec("21:9", 1920, 823, "Ultra-wide", "Website hero banner, desktop"),
    # --- Site and app cards ---
    "3:2": FormatSpec("3:2", 1200, 800, "Card landscape", "Website and app tiles"),
    "2:3": FormatSpec("2:3", 800, 1200, "Card portrait", "Website and app tiles"),
    "5:4": FormatSpec("5:4", 1200, 960, "Near-square", "Newsletter and app cards"),
    # --- Catalogue ---
    "3:4": FormatSpec("3:4", 900, 1200, "Portrait", "Catalogue, digital leaflet"),
    "4:3": FormatSpec("4:3", 1200, 900, "Landscape", "Catalogue, digital leaflet"),
}

# What a brief may call a format, mapped to the canonical ratio. Kept deliberately wide:
# briefs arrive in Romanian and English and name placements, not ratios.
#
# Order matters — `canonical` falls back to a substring scan, so the specific placement has
# to come before the generic word inside it: "in-store digital display" is a 16:9 screen, not
# a Google display banner.
_ALIASES: dict[str, str] = {
    # Ultra-wide first: "hero banner site" contains "banner", which is the Google display
    # asset, and "site" alone is not enough to tell them apart.
    "hero desktop": "21:9",
    "desktop hero": "21:9",
    "hero site": "21:9",
    "banner site": "21:9",
    "site banner": "21:9",
    "homepage": "21:9",
    "prima pagina": "21:9",
    "prima pagină": "21:9",
    "ultra-wide": "21:9",
    "ultrawide": "21:9",
    "21:9": "21:9",
    "in-store": "16:9",
    "instore": "16:9",
    "in magazin": "16:9",
    "în magazin": "16:9",
    "square": "1:1",
    "patrat": "1:1",
    "pătrat": "1:1",
    "feed": "1:1",
    "post": "1:1",
    "1.91:1": "1.91:1",
    "1.91": "1.91:1",
    "191:100": "1.91:1",
    "1200x628": "1.91:1",
    "google display": "1.91:1",
    "display": "1.91:1",
    "banner": "1.91:1",
    "leaderboard": "1.91:1",
    "portrait": "4:5",
    "portret": "4:5",
    "4x5": "4:5",
    "story": "9:16",
    "stories": "9:16",
    "reel": "9:16",
    "reels": "9:16",
    "short": "9:16",
    "shorts": "9:16",
    "vertical": "9:16",
    "landscape": "16:9",
    "wide": "16:9",
    "widescreen": "16:9",
    "youtube": "16:9",
    # Site and app cards. "card" on its own is landscape, which is how both the site tiles
    # and the app's offer cards are set.
    "card aplicatie": "3:2",
    "card aplicație": "3:2",
    "app card": "3:2",
    "aplicatie": "3:2",
    "aplicație": "3:2",
    "tile": "3:2",
    "card": "3:2",
    "3:2": "3:2",
    "card vertical": "2:3",
    "tile portrait": "2:3",
    "2:3": "2:3",
    "newsletter": "5:4",
    "email": "5:4",
    "mail": "5:4",
    "5:4": "5:4",
    # Catalogue.
    "catalog": "3:4",
    "revista": "3:4",
    "revistă": "3:4",
    "brosura": "3:4",
    "broșură": "3:4",
    "leaflet": "3:4",
    "3:4": "3:4",
    "4:3": "4:3",
}

# Whether an open question is asking for the output format. Matched on words rather than on
# a fixed sentence because the wording is the model's, in Romanian or English.
#
# "Dimensions" alone is not enough — "what pack size is the punnet?" is a real question about
# the product that the marketer still has to answer — so it only counts when the question is
# plainly about the artwork.
_FORMAT_WORDS = ("format", "aspect", "ratio", "raport", "rezolut", "resolution")
_SIZE_WORDS = ("dimension", "dimensiun", "size", "marime", "mărime")
_ARTWORK_WORDS = (
    "visual",
    "vizual",
    "material",
    "image",
    "imagin",
    "asset",
    "artwork",
    "creative",
    "banner",
    "post",
)


def canonical(format_hint: str | None) -> str | None:
    """The ratio a brief's format field names, or None when it names nothing we ship."""
    if not format_hint:
        return None
    text = format_hint.strip().lower()
    if text in SPECS:
        return text
    if text in _ALIASES:
        return _ALIASES[text]
    # "Post social 1:1 pentru familii" — the ratio is in there, just not on its own.
    # Longest first, because the ratios are substrings of each other: "1:1" is inside
    # "1.91:1", so a brief that names Google's landscape asset by its ratio would otherwise
    # be read as asking for the square.
    for ratio in sorted(SPECS, key=len, reverse=True):
        if ratio in text:
            return ratio
    for alias, ratio in _ALIASES.items():
        if alias in text:
            return ratio
    return None


def spec_for(format_hint: str | None) -> FormatSpec:
    """The delivered pixel size for a format, defaulting to the house standard."""
    return SPECS[canonical(format_hint) or DEFAULT]


def format_of(size: tuple[int, int]) -> str:
    """Which format an image of this pixel size is, by aspect ratio.

    The inverse of `spec_for`, for the steps that are handed a rendered frame rather than
    the brief that asked for it.
    """
    width, height = size
    ratio = width / max(1, height)
    return min(SPECS, key=lambda name: abs(SPECS[name].width / SPECS[name].height - ratio))


def deliver(image_bytes: bytes, format_hint: str | None) -> bytes:
    """Return a render as the asset the studio ships for that format.

    The image model renders one of a fixed set of aspect ratios at its own resolution, and
    that is not the same thing as a deliverable: 1.91:1 is not a ratio it accepts at all, so
    a Google Display brief comes back 16:9 and would go out 16:9 while every screen in the
    app says 1200×628. Cropping is centred, which for that case takes 4% of the frame height
    off the top and bottom evenly — the reserved product slot is sized with room for it.

    Applied to the layout before the packshot is composited into it, so the anchor, the
    pre-flight checks and the stored asset are all in the frame that is actually delivered.
    """
    spec = spec_for(format_hint)
    image = Image.open(io.BytesIO(image_bytes))
    if image.size == (spec.width, spec.height):
        return image_bytes

    image = image.convert("RGB")
    width, height = image.size
    target = spec.width / spec.height
    if width / height > target:
        cropped = round(height * target)
        left = (width - cropped) // 2
        image = image.crop((left, 0, left + cropped, height))
    elif width / height < target:
        cropped = round(width / target)
        top = (height - cropped) // 2
        image = image.crop((0, top, width, top + cropped))

    image = image.resize((spec.width, spec.height), Image.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def is_format_question(question: str) -> bool:
    text = question.lower()
    if any(ratio in text for ratio in SPECS):
        return True
    if any(word in text for word in _FORMAT_WORDS):
        return True
    return any(word in text for word in _SIZE_WORDS) and any(
        word in text for word in _ARTWORK_WORDS
    )


def apply_default(extraction) -> None:
    """Settle the format on the extraction in place.

    Called on every extraction, so a brief that named a placement rather than a ratio still
    reaches the renderer as a ratio, and one that named nothing gets the standard instead of
    a question the marketer would have answered with it anyway.
    """
    resolved = canonical(extraction.format)
    if resolved:
        extraction.format = resolved
    else:
        extraction.format = DEFAULT
    extraction.open_questions = [
        q for q in extraction.open_questions if not is_format_question(q)
    ]
