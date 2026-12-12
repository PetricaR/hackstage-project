"""Find a product's packshot when the brief did not come with one.

Stage 8 composites real photographed pixels, so a brief naming a product the app has no
image of used to stop there. This module goes and looks, in descending order of how much
the resulting image can be trusted:

1. **The Carrefour promotions API.** The retailer's own weekly promotion feed, which
   carries the official packshot for every product in the promotion, already cut out on
   white. This is the right answer whenever it hits: it is the same asset the retailer
   publishes itself, and it arrives with the promotion's real prices and dates alongside.
2. **The open web**, via a search-grounded model call. A real photograph, but of unverified
   provenance — nothing here establishes that Carrefour has the right to publish it, so it
   comes back flagged for a rights check.
3. **Generated.** A studio render of what the product looks like. This is *not* the
   product: it is a plausible depiction of it, and putting one in a price ad tells a
   shopper they will get something nobody photographed.

That last one is why every result carries `is_photograph` and a `note`, why the provenance
is written onto the Product row rather than discarded once the image is stored, and why
`SourcedPackshot.requires_review` is true for anything below the first rung. The cascade
exists so the pipeline can finish; the provenance exists so nobody mistakes the third rung
for the first.

The first rung also answers a question the cascade was not built for: what the offer
actually is. The feed row carries the real price, the price before the promotion, the
discount, the validity window and whether the price is members-only, which is exactly the
set of numbers the copy deck is forbidden to invent. `promotion_for` reads those without
downloading an image, and `promotion_is_current` says whether they can still be vouched
for — see `services.prompts.build_promotion_block` for what happens to them.
"""

from __future__ import annotations

import asyncio
import io
import logging
import re
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import date

import httpx
from PIL import Image

from core.config import settings
from schemas.ai import PackagingIdentitySchema
from services import cutout

logger = logging.getLogger(__name__)

# Enough of a product to be worth compositing. Below this it will not survive being scaled
# into a 2K frame, so a smaller hit is treated as a miss and the cascade moves on.
MIN_USABLE_EDGE = 500
MAX_DOWNLOAD_BYTES = 25 * 1024 * 1024

# Name-match score below which a promotions-feed row is not this product. Retail feeds are
# full of near-misses — "Ceafă de porc dezosată marinată" against "Ceafă de porc iberic
# fără os feliată Wau" shares three words and is a different product at a different price.
MIN_NAME_SCORE = 0.55

_WORD = re.compile(r"[a-z0-9]+")
# Words that carry no identifying weight in a Romanian grocery feed.
_STOPWORDS = frozenset(
    {
        "de", "la", "cu", "si", "in", "din", "per", "pentru", "fara", "buc", "gr", "kg",
        "ml", "cal", "calitatea", "produs", "marca", "the", "and",
    }
)


class PackshotSource:
    CARREFOUR = "carrefour_promotions"
    WEB = "web_search"
    GENERATED = "generated"


@dataclass
class SourcedPackshot:
    """A packshot and, just as importantly, where it came from."""

    image_bytes: bytes
    source: str
    is_photograph: bool
    note: str
    origin_url: str | None = None
    matched_name: str | None = None
    # The promotion row that supplied the image, when the promotions feed did — real
    # prices, real validity dates, straight from the retailer.
    promotion: dict | None = field(default=None)

    @property
    def requires_review(self) -> bool:
        """True for anything that is not the retailer's own published asset."""
        return self.source != PackshotSource.CARREFOUR


def normalise(text: str) -> list[str]:
    """Lowercase, strip diacritics, drop stopwords — 'Ceafă' and 'ceafa' are one word."""
    folded = unicodedata.normalize("NFKD", text.lower())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return [w for w in _WORD.findall(folded) if w not in _STOPWORDS]


def name_score(query: str, candidate: str) -> float:
    """How well a feed row's name matches the product we are looking for.

    Weighted towards covering the query: every word the brief named should appear. A
    candidate with extra words ("Chef's Selection") is still the right product; one missing
    "iberic" is not.

    Coverage is what does the discriminating, so it needs something to work with: against a
    one-word query every row that so much as mentions the word scores a perfect 1.0 on it,
    and "Iaurt cu specific grecesc cu coacăze Olympus 125g" comes back as the packshot for a
    brief about redcurrants. The fix for that belongs where the one-word name came from —
    see `stub._products` — not in a threshold here, because no threshold separates a right
    answer from a wrong one when the query cannot tell them apart.
    """
    q, c = normalise(query), normalise(candidate)
    if not q or not c:
        return 0.0
    q_set, c_set = set(q), set(c)
    covered = len(q_set & c_set) / len(q_set)
    precision = len(q_set & c_set) / len(c_set)
    return 0.75 * covered + 0.25 * precision


def _valid_image(data: bytes) -> Image.Image | None:
    """Decode and sanity-check a download. Returns None if it is not a usable packshot."""
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception:  # noqa: BLE001 — any decode failure means "not an image"
        return None
    if max(img.size) < MIN_USABLE_EDGE:
        return None
    return img


async def _download(client: httpx.AsyncClient, url: str) -> bytes | None:
    try:
        response = await client.get(url, follow_redirects=True)
        response.raise_for_status()
    except Exception as exc:  # noqa: BLE001 — a dead URL is a miss, not an error
        logger.info("packshot download failed for %s: %s", url, exc)
        return None
    if len(response.content) > MAX_DOWNLOAD_BYTES:
        return None
    return response.content


# --- Rung 1: the retailer's own promotions feed ---------------------------------------

# The feed is a weekly document: one response carries every product in the promotion, and
# it does not change between two lookups made on the same day. Fetching it per product
# turned a brief naming three products into three downloads of the same megabytes, so it is
# cached per promo date and shared by every caller. promoDate -> (expires_at, payload).
_feed_cache: dict[str, tuple[float, dict | None]] = {}
_feed_locks: dict[str, asyncio.Lock] = {}

# A failed fetch is cached too, briefly. Without it, an outage costs every product in the
# brief a full `packshot_fetch_timeout` before the cascade moves on.
FEED_FAILURE_TTL = 60.0


def clear_feed_cache() -> None:
    """Drop the cached feed — for tests, and for picking up a mid-week feed correction."""
    _feed_cache.clear()


async def fetch_feed(promo_date: date | None = None) -> dict | None:
    """The whole weekly promotions document for one date, cached.

    Returns None when the feed is unreachable or misconfigured. That is a miss, never an
    error: to every caller, an absent feed and a product that is not on promotion are the
    same answer.
    """
    url = settings.carrefour_promotions_url
    if not url:
        return None

    key = (promo_date or date.today()).isoformat()
    cached = _feed_cache.get(key)
    if cached and cached[0] > time.monotonic():
        return cached[1]

    # One lock per date. A brief naming three products resolves them concurrently, and
    # without this all three would find the cache empty and fetch the feed anyway.
    lock = _feed_locks.setdefault(key, asyncio.Lock())
    async with lock:
        cached = _feed_cache.get(key)
        if cached and cached[0] > time.monotonic():
            return cached[1]

        payload: dict | None = None
        ttl = FEED_FAILURE_TTL
        async with httpx.AsyncClient(timeout=settings.packshot_fetch_timeout) as client:
            try:
                response = await client.get(
                    url, params={"promoDate": key}, follow_redirects=True
                )
                response.raise_for_status()
                body = response.json()
            except Exception as exc:  # noqa: BLE001 — feed down is a miss, not a failure
                logger.warning("Carrefour promotions feed unavailable: %s", exc)
                body = None

        if isinstance(body, dict):
            payload, ttl = body, settings.promotions_cache_ttl
            logger.info(
                "cached promotions feed for %s (%s products)",
                key, len(_promotion_products(payload)),
            )

        _feed_cache[key] = (time.monotonic() + ttl, payload)
        return payload


def _promotion_products(payload: dict) -> list[dict]:
    return [
        product
        for promotion in payload.get("Promotions") or []
        for product in promotion.get("Products") or []
    ]


def best_promotion_match(payload: dict, product_name: str) -> tuple[dict, float] | None:
    """The feed row that best matches `product_name`, if any clears the threshold."""
    best: tuple[dict, float] | None = None
    for product in _promotion_products(payload):
        score = name_score(product_name, product.get("Name") or "")
        if best is None or score > best[1]:
            best = (product, score)
    if best and best[1] >= MIN_NAME_SCORE:
        return best
    return None


def _promotion_facts(row: dict, score: float, promo_date: str) -> dict:
    """The part of a feed row that is a fact about the offer rather than an image."""
    pricing = row.get("Pricing") or {}
    return {
        "name": row.get("Name"),
        "sku": row.get("SKU"),
        "ean": row.get("EAN"),
        "price": pricing.get("Price"),
        "old_price": pricing.get("OldPrice"),
        "discount": pricing.get("Discount"),
        "currency": pricing.get("Currency"),
        "promotion_start": row.get("PromotionStart"),
        "promotion_end": row.get("PromotionEnd"),
        "is_afg": row.get("IsAFG"),
        "match_score": round(score, 3),
        # Which day's feed these numbers came out of. A row that carries no validity dates
        # of its own can still be vouched for on the day it was published, and not after.
        "captured_for": promo_date,
    }


async def promotion_for(product_name: str, promo_date: date | None = None) -> dict | None:
    """The promotion figures for a product — prices and dates, without the image.

    Split out from `from_carrefour_promotions` because the two halves of a feed row have
    different lifetimes. A packshot is a photograph of a product and stays right; a price
    is right for one week. Callers that already hold the image come back here to re-read
    the numbers, which the feed cache makes nearly free.
    """
    payload = await fetch_feed(promo_date)
    if payload is None:
        return None

    match = best_promotion_match(payload, product_name)
    if match is None:
        logger.info("no promotions-feed match for %r", product_name)
        return None

    row, score = match
    return _promotion_facts(row, score, (promo_date or date.today()).isoformat())


def _as_date(value) -> date | None:
    """Parse a feed date. They arrive as '2026-07-28T23:59:00'; take the day."""
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def promotion_is_current(promotion: dict | None, on: date | None = None) -> bool:
    """Whether stored promotion figures still describe the offer on `on` (default today).

    The price is the one part of a sourced product that goes wrong by sitting still. The
    packshot stays right for as long as the product exists; the price was right for a week.
    A promotion whose window has closed must be treated as no promotion at all, so that the
    copy deck writes no price: an empty lockup is a visible gap someone fixes, while a
    week-old price is a wrong number typeset at full confidence.
    """
    if not promotion:
        return False

    day = on or date.today()
    start = _as_date(promotion.get("promotion_start"))
    if start and day < start:
        return False

    end = _as_date(promotion.get("promotion_end"))
    if end:
        return day <= end
    # No end date on the row: vouched for on the day whose feed it came out of, and no
    # further — an undated row says nothing about how long it stands.
    return _as_date(promotion.get("captured_for")) == day


async def from_carrefour_promotions(
    product_name: str, promo_date: date | None = None
) -> SourcedPackshot | None:
    """Rung 1 — the official packshot from the weekly promotions feed."""
    payload = await fetch_feed(promo_date)
    if payload is None:
        return None

    match = best_promotion_match(payload, product_name)
    if match is None:
        logger.info("no promotions-feed match for %r", product_name)
        return None
    row, score = match

    image_url = row.get("ImgUrl") or row.get("ThumbnailUrl")
    if not image_url:
        return None

    async with httpx.AsyncClient(timeout=settings.packshot_fetch_timeout) as client:
        data = await _download(client, image_url)

    if data is None or _valid_image(data) is None:
        return None

    return SourcedPackshot(
        image_bytes=data,
        source=PackshotSource.CARREFOUR,
        is_photograph=True,
        note=(
            f"Official Carrefour packshot, matched to “{row.get('Name')}” "
            f"in the weekly promotions feed (match {score:.0%})."
        ),
        origin_url=image_url,
        matched_name=row.get("Name"),
        promotion=_promotion_facts(row, score, (promo_date or date.today()).isoformat()),
    )


# --- Rung 2: the open web --------------------------------------------------------------

_URL_IN_TEXT = re.compile(r"https?://[^\s\"'<>)\]]+", re.IGNORECASE)


async def from_web_search(product_name: str) -> SourcedPackshot | None:
    """Rung 2 — a real photograph found on the web, provenance unverified."""
    if not settings.gemini_enabled:
        return None

    from google.genai import types

    from services.gemini_client import get_client

    prompt = (
        "Find the official product packshot photograph for this retail product:\n"
        f"{product_name}\n\n"
        "Prefer the manufacturer's or a major retailer's own product page. Give the direct "
        "image file URLs, one per line, ending in .jpg, .jpeg, .png or .webp.\n"
        "Give the full-resolution original of each image, not a thumbnail or a resized "
        "rendition — if a URL contains a size token, use the largest or original variant. "
        "The image must be at least 800 pixels on its long edge.\n"
        "Output only URLs, nothing else."
    )
    try:
        client = get_client()
        response = await client.aio.models.generate_content(
            model=settings.gemini_text_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                temperature=0.0,
            ),
        )
    except Exception as exc:  # noqa: BLE001 — search unavailable is a miss
        logger.warning("web packshot search failed: %s", exc)
        return None

    candidates = _URL_IN_TEXT.findall(response.text or "")
    if not candidates:
        return None

    # Take the largest of the candidates rather than the first that clears the bar. Search
    # results routinely offer several renditions of the same photograph, and the one the
    # model happens to list first is as likely as not a 400px thumbnail.
    # Fetched together rather than one after another. They are independent hosts and every
    # one of them has to be looked at anyway to find the largest, so serialising them made
    # the step cost the sum of six unrelated servers' latencies — and the slowest of the
    # six was free to be a dead link timing out at `packshot_fetch_timeout`.
    wanted = candidates[: settings.packshot_web_candidates]
    async with httpx.AsyncClient(timeout=settings.packshot_fetch_timeout) as client:
        downloads = await asyncio.gather(*(_download(client, url) for url in wanted))

    best: tuple[int, str, bytes] | None = None
    for url, data in zip(wanted, downloads, strict=True):
        if data is None:
            continue
        try:
            img = Image.open(io.BytesIO(data))
            img.load()
        except Exception:  # noqa: BLE001 — not an image
            continue
        edge = max(img.size)
        if best is None or edge > best[0]:
            best = (edge, url, data)

    if best is None or best[0] < MIN_USABLE_EDGE:
        return None

    _, url, data = best
    return SourcedPackshot(
        image_bytes=data,
        source=PackshotSource.WEB,
        is_photograph=True,
        note=(
            "Photograph found on the open web. Provenance and usage rights are "
            "unverified — confirm Carrefour may publish this image before release."
        ),
        origin_url=url,
        matched_name=product_name,
    )


# --- Rung 3: generated -----------------------------------------------------------------

GENERATED_NOTE = (
    "GENERATED IMAGE — this is not a photograph of the product. It is a model's depiction, "
    "produced because no real packshot could be found. It shows packaging, labelling and "
    "appearance that may differ from what a customer actually receives, so it must not go "
    "out in a price advertisement without being replaced by the real packshot."
)


PACKAGING_IDENTITY_SYSTEM_PROMPT = (
    "You are told the name of a product a supermarket is advertising. Answer one question "
    "about it: does a shopper recognise this product by the printing on its pack, or by the "
    "contents themselves?\n\n"
    "Recognised by the pack: anything whose brand name, logo and label design are how it is "
    "known and asked for — detergent, coffee, soft drinks, chocolate spread, wine and "
    "spirits, cosmetics, stationery, packaged snacks.\n"
    "Recognised by the contents: loose or punneted produce, meat and fish from the counter, "
    "cheese, bakery, anything sold by weight, and anything whose pack is clear and shows "
    "what is inside.\n\n"
    "Judge the product, not how the name is written. A name in capitals is not a brand, and "
    "a named variety of a fruit is still a fruit."
)


# Answers already given, keyed on the normalised product name. Whether a product is known by
# its pack is a fact about the product — cheese is its contents this week and next — so one
# answer serves the process. Without this the question is asked twice in every composition
# that reaches rung 3: once here to decide whether generating a depiction is worth it at all,
# and once again by `pipeline._worth_compositing` to decide whether to composite the one it
# got. Those are the same question about the same name, and the second one is a model call
# the render is waiting on.
_packaging_identity: dict[str, bool] = {}


def clear_packaging_identity_cache() -> None:
    """Forget the recorded answers — for tests, and after correcting the classifier."""
    _packaging_identity.clear()


async def is_identified_by_packaging(product_name: str) -> bool:
    """Whether this product is its printed pack rather than its contents.

    Cheap, and only ever asked once both rungs that return real photographs have missed. It
    usually saves an image render rather than costing anything: the answer that stops rung 3
    stops it before it generates.

    Fails open — an unavailable classifier must not stop the cascade, because the labelled
    depiction it gates is still better than nothing for the products it is right for. A
    fail-open answer is not recorded: it is what happened to the request, not what is true of
    the product, and caching it would let one timeout mislabel the product for the life of
    the process.
    """
    if not settings.gemini_enabled:
        return False

    key = " ".join(normalise(product_name))
    if key in _packaging_identity:
        return _packaging_identity[key]

    from google.genai import types

    from services.gemini_client import get_client
    from services.gemini_text import _parse

    try:
        client = get_client()
        response = await client.aio.models.generate_content(
            model=settings.gemini_text_model,
            contents=product_name,
            config=types.GenerateContentConfig(
                system_instruction=PACKAGING_IDENTITY_SYSTEM_PROMPT,
                temperature=0.0,
                response_mime_type="application/json",
                response_schema=PackagingIdentitySchema,
            ),
        )
        verdict = _parse(response, PackagingIdentitySchema)
    except Exception as exc:  # noqa: BLE001 — a missing answer is not a reason to stop
        logger.warning("packaging identity check failed for %r: %s", product_name, exc)
        return False

    logger.info(
        "packaging identity for %r: by_packaging=%s (%s)",
        product_name, verdict.identified_by_packaging, verdict.reason,
    )
    _packaging_identity[key] = verdict.identified_by_packaging
    return verdict.identified_by_packaging


async def generate_packshot(product_name: str) -> SourcedPackshot | None:
    """Rung 3 — a studio render, as a last resort and clearly labelled as one.

    Not attempted at all for a product a shopper knows by its pack. The prompt below forbids
    printed lettering, for the good reason that small type comes back as letter-shaped noise
    — but for a branded product that rule is the whole problem: it can only ever produce an
    unbranded version of a thing whose brand is what is being advertised. A blank white
    bottle in an Ariel price ad is not a stand-in for the product, it is a different product,
    and the visual is better off with the layout's own rendering of it and an empty slot.
    """
    if not settings.gemini_enabled or not settings.enable_packshot_generation:
        return None

    if await is_identified_by_packaging(product_name):
        logger.info(
            "not generating a packshot for %r — a depiction of a product known by its pack "
            "is an unbranded version of it",
            product_name,
        )
        return None

    from services import gemini_image

    prompt = (
        "Studio product photograph, e-commerce packshot style, of this grocery product:\n"
        f"{product_name}\n\n"
        "Exactly one unit of the product, centred, shot straight on, filling most of the "
        "frame. One is the whole quantity: not two, not a stack, not a pair side by side, "
        "not a multipack, however much better a group would fill the frame — the pack size "
        "in the name is what the shopper is being offered, and a second unit in the picture "
        "contradicts it.\n"
        "Plain pure white seamless background, soft even studio lighting, no shadow cast "
        "onto the background, no props, no hands, no garnish, no plate, no text overlay, no "
        "watermark, no border. Photographic realism, sharp focus throughout.\n"
        "No printed lettering on the packaging at all: no product name, no brand name, no "
        "ingredients list, no nutrition panel, no barcode, no weight or batch codes. Small "
        "lettering comes back as letter-shaped noise that reads as gibberish at full size, "
        "and the product's name is already set in type elsewhere in the artwork this is "
        "composited into — printed on the pack as well, it is the same words twice. Show "
        "the product itself: the food, the fruit, the contents, through clear packaging "
        "where the real pack is clear."
    )
    try:
        # A stand-in packshot is keyed, trimmed and scaled into part of a frame, so the
        # layout render's budget buys nothing here that survives to the artwork. There is
        # no type in it to get right either, which is what the thinking is for.
        data = await gemini_image.generate_scene(
            prompt=prompt,
            reference_images=[],
            format_hint="1:1",
            image_size="1K",
            thinking_level="low",
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("packshot generation failed: %s", exc)
        return None

    if _valid_image(data) is None:
        return None

    return SourcedPackshot(
        image_bytes=data,
        source=PackshotSource.GENERATED,
        is_photograph=False,
        note=GENERATED_NOTE,
        matched_name=product_name,
    )


# --- The cascade -----------------------------------------------------------------------


async def source_packshot(
    product_name: str, promo_date: date | None = None
) -> SourcedPackshot | None:
    """Try each source in order and return the first that yields a usable packshot.

    The returned image is already keyed — every rung produces something on a background
    (white, in the good cases) that stage 8 must not paste into the layout.
    """
    # Factories, not coroutines: a rung must not be built until the one above it has
    # missed, so a hit on the feed never starts a search or a render.
    rungs = (
        ("Carrefour promotions feed", lambda: from_carrefour_promotions(product_name, promo_date)),
        ("web search", lambda: from_web_search(product_name)),
        ("generation", lambda: generate_packshot(product_name)),
    )

    for label, build in rungs:
        try:
            result = await build()
        except Exception:  # noqa: BLE001 — one rung failing must not sink the cascade
            logger.exception("packshot source %s raised for %r", label, product_name)
            continue
        if result is not None:
            logger.info("packshot for %r sourced from %s", product_name, result.source)
            result.image_bytes = await asyncio.to_thread(cutout.cut_out, result.image_bytes)
            return result

    logger.warning("no packshot found for %r by any source", product_name)
    return None
