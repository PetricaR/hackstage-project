"""Stages 2, 3 and 6b — brief refinement, structured extraction, and the copy deck."""

import json
import logging

from google.genai import types

from core.config import settings
from schemas.ai import BriefExtractionSchema, CampaignConceptSchema, CopyDeckSchema
from services import formats, stub
from services.gemini_client import get_client
from services.prompts import (
    CONCEPT_SYSTEM_PROMPT,
    COPY_DECK_SYSTEM_PROMPT,
    EXTRACT_SYSTEM_PROMPT,
    REFINE_SYSTEM_PROMPT,
    build_concept_prompt,
    build_copy_deck_prompt,
    split_price,
)

logger = logging.getLogger(__name__)


async def refine_brief(
    raw_text: str,
    brand_context: str | None = None,
    product_context: str | None = None,
    date_context: str | None = None,
) -> str:
    """Stage 2. Enhances raw text into a professional retail campaign brief using Gemini with full brand, product, and date metadata."""
    if not settings.gemini_enabled:
        return stub.refine(raw_text)

    contents = []
    if date_context:
        contents.append(f"CURRENT DATE & TIMEFRAME CONTEXT:\n{date_context}")
    if brand_context:
        contents.append(f"BRAND SETTINGS & DNA CONTEXT:\n{brand_context}")
    if product_context:
        contents.append(f"SELECTED PRODUCT(S) METADATA:\n{product_context}")
    contents.append(f"RAW USER BRIEF INPUT / SELECTION:\n{raw_text}")

    full_prompt = "\n\n".join(contents)

    client = get_client()
    response = await client.aio.models.generate_content(
        model=settings.gemini_text_model,
        contents=full_prompt,
        config=types.GenerateContentConfig(
            system_instruction=REFINE_SYSTEM_PROMPT,
            temperature=0.3,
        ),
    )
    return (response.text or "").strip()


def _catalog_context(feed: dict | None) -> str:
    """Format active promotional products into a structured catalog context for Gemini."""
    if not feed:
        return ""
    from services import packshot_sourcing

    products = packshot_sourcing._promotion_products(feed)
    if not products:
        return ""
    items = []
    for p in products[:200]:
        name = p.get("Name", "")
        if not name:
            continue
        pricing = p.get("Pricing", {})
        price = pricing.get("Price")
        old_price = pricing.get("OldPrice")
        disc = pricing.get("Discount")
        line = f"- {name}"
        if price is not None:
            line += f" | Price: {price} RON"
        if old_price is not None:
            line += f" (was {old_price} RON)"
        if disc:
            line += f" [{disc}]"
        items.append(line)

    if not items:
        return ""
    return (
        "\n\nACTIVE CARREFOUR WEEKLY PROMOTIONS CATALOG:\n"
        + "Use these exact product names, prices, and discounts when the brief refers to promoted items:\n"
        + "\n".join(items)
    )


async def extract_brief(
    refined_text: str, answers: dict[str, str] | None = None
) -> BriefExtractionSchema:
    """Stage 3. Undetermined fields come back null with a question attached.

    `answers` folds the marketer's replies to earlier open questions back into the input,
    so re-extracting resolves them instead of asking again.

    Two fields never raise a question, and both are settled here rather than by the model.
    Format is the exception to "never default a value" — see `services.formats` — because the
    studio has a published spec to settle it to. The objective has no default and does not
    need one: it is implicit in the offer, nothing downstream stops without it, and asking
    for it puts an otherwise complete brief in front of the marketer for a sentence they
    would have written straight off the offer anyway.
    """
    from services import packshot_sourcing

    feed = await packshot_sourcing.fetch_feed()
    catalog_str = _catalog_context(feed)
    contents = f"{refined_text}{catalog_str}"
    if answers:
        resolved = "\n".join(f"Q: {q}\nA: {a}" for q, a in answers.items() if a.strip())
        if resolved:
            contents = (
                f"{refined_text}{catalog_str}\n\n"
                f"The marketer has since answered these questions — treat the answers as "
                f"part of the brief:\n{resolved}"
            )

    if not settings.gemini_enabled:
        # Read from the brief, not from `contents`: the answers are appended to it as Q/A
        # prose, and the stub reads prose by picking words out of it — so "A: Families with
        # children" came back as one of the products the campaign is for. The answers reach
        # their fields directly instead, which is what the live model does with them anyway.
        extraction = stub.extract(refined_text)
        if answers:
            # Stub: an answered question is a resolved question — and the answer belongs in
            # the field that question was about.
            stub.apply_answers(extraction, answers)
            extraction.open_questions = [
                q for q in extraction.open_questions if not answers.get(q, "").strip()
            ]
        formats.apply_default(extraction)
        _drop_objective_question(extraction)
        return extraction

    client = get_client()
    response = await client.aio.models.generate_content(
        model=settings.gemini_text_model,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=EXTRACT_SYSTEM_PROMPT,
            temperature=0.1,
            response_mime_type="application/json",
            response_schema=BriefExtractionSchema,
        ),
    )
    extraction = _parse(response, BriefExtractionSchema)
    formats.apply_default(extraction)
    _drop_objective_question(extraction)
    return extraction


#: Words that mark an open question as asking what the campaign is *for*. Matched on words
#: rather than a fixed sentence because the wording is the model's, in Romanian or English —
#: the same reason `formats.is_format_question` works this way.
_OBJECTIVE_WORDS = ("obiectiv", "objective", "scopul campaniei", "business goal", "kpi")


def _drop_objective_question(extraction) -> None:
    """Never stop a brief to ask what its offer is for.

    The prompt tells the model to infer the objective, and it usually does. When it asks
    anyway the question is dropped rather than answered, because there is nothing to answer
    it with that the offer does not already say — and an open question is not a note in the
    margin: it puts the brief into `needs_input`, where the workspace stops the run and waits
    for a human. A brief that names its product, its mechanic, its prices and its dates is
    not waiting on anybody.

    The field itself is left as the model returned it. Null is a fine value here — it is one
    line of context for the concept, and everything downstream reads it as optional.
    """
    extraction.open_questions = [
        question
        for question in extraction.open_questions
        if not any(word in question.lower() for word in _OBJECTIVE_WORDS)
    ]


async def develop_concept(extraction, brand_dna) -> CampaignConceptSchema:
    """Stage 6a — decide what the visual is about before anything is written or drawn.

    Temperature is higher here than anywhere else in the pipeline on purpose. Every other
    stage is trying to be faithful to something; this one is trying to have an idea, and at
    0.1 it returns the same safe adjective for every brief.
    """
    if not settings.gemini_enabled:
        return stub.concept(extraction, brand_dna)

    client = get_client()
    response = await client.aio.models.generate_content(
        model=settings.gemini_text_model,
        contents=build_concept_prompt(extraction, brand_dna),
        config=types.GenerateContentConfig(
            system_instruction=CONCEPT_SYSTEM_PROMPT,
            temperature=0.9,
            response_mime_type="application/json",
            response_schema=CampaignConceptSchema,
        ),
    )
    return _parse(response, CampaignConceptSchema)


async def write_copy_deck(extraction, brand_dna, concept=None, promotion=None) -> CopyDeckSchema:
    """Stage 6b — the exact on-visual strings, written before the artwork is rendered.

    This is a text-model job on purpose. Image models are asked to draw type, not to write
    it: handed a brief they produce Romanian that looks right and reads wrong, with
    diacritics dropped and prices invented. Deciding the words here means stage 7 is only
    ever setting type it was given.

    `promotion` is the retailer's own figures for the product, when the app has them and
    they are still current. It is the difference between a price lockup and an empty one:
    the deck may not invent a price, so absent this it can only write null.
    """
    if not settings.gemini_enabled:
        return stub.copy_deck(extraction, brand_dna, promotion)

    client = get_client()
    response = await client.aio.models.generate_content(
        model=settings.gemini_text_model,
        contents=build_copy_deck_prompt(extraction, brand_dna, concept, promotion),
        config=types.GenerateContentConfig(
            system_instruction=COPY_DECK_SYSTEM_PROMPT,
            temperature=0.4,
            response_mime_type="application/json",
            response_schema=CopyDeckSchema,
        ),
    )
    deck = _parse(response, CopyDeckSchema)

    # The brand's footer line is a constant, not a creative decision — if the DNA carries
    # one, it wins over whatever the model wrote.
    if brand_dna and getattr(brand_dna, "mandatory_footer", None):
        deck.footer_line = brand_dna.mandatory_footer
    _drop_inverted_price_pair(deck)
    _drop_orphan_price_labels(deck)
    _ensure_discount_figure(deck, extraction, promotion)
    return deck


def _amount(parts: tuple[str, str, str]) -> float | None:
    """The numeric value of a split price, for comparing one against the other."""
    integer, decimals, _ = parts
    try:
        return float(f"{integer}.{decimals}")
    except ValueError:
        return None


def _drop_inverted_price_pair(deck) -> None:
    """Two prices that are not the same purchase are not a lockup, they are a wrong offer.

    This one shipped. A 2+1 gratis brief stated both figures it had — 34,99 lei a bottle and
    69,98 lei for all three — and the deck typeset them as they came: 'PREȚ ÎNTREG 34,99 LEI'
    over 'PREȚ CU AFG 69,98 LEI'. Each number is correct and the pair is nonsense, because
    the labels promise one basket and the figures price two. The finished artwork told a
    shopper that paying with the loyalty card costs twice as much.

    The prompt now states the rule that prevents it, and the pre-flight reviewer reads the
    lockup for it. Neither is a guarantee, and this is the one defect class where a plausible
    render is worse than a missing one: a gap in the offer panel is caught at sign-off, an
    inverted price is signed off and printed. So the pair goes when the invariant breaks, and
    `discount_figure` carries the offer on its own — the same trade `_drop_orphan_price_labels`
    already makes.

    Only a pair that both parse and both compare is touched. 'gratis', a range, or anything
    else that is not a decimal figure is left exactly as written.
    """
    full = split_price(deck.price_full_value)
    member = split_price(deck.price_member_value)
    if not full or not member:
        return

    full_amount, member_amount = _amount(full), _amount(member)
    if full_amount is None or member_amount is None or member_amount < full_amount:
        return

    logger.warning(
        "copy deck priced two different purchases in one lockup (%s %r vs %s %r) — "
        "dropping both; the offer stands on %r",
        deck.price_full_label, deck.price_full_value,
        deck.price_member_label, deck.price_member_value,
        deck.discount_figure,
    )
    deck.price_full_value = None
    deck.price_member_value = None


def _drop_orphan_price_labels(deck) -> None:
    """A price label with no price is not a deck entry, it is a prompt to invent one.

    The deck is right to write null where the brief and the feed gave it no figure, but it
    keeps writing the label beside it — and a label is a promise of a number. Handed
    'PREȚ ÎNTREG' with nothing under it, the image model set the label and supplied its own
    figure, and a brief that correctly refused to state a price shipped as artwork reading
    39,90 LEI. The label goes wherever the figure did not.
    """
    if not deck.price_full_value:
        deck.price_full_label = None
    if not deck.price_member_value:
        deck.price_member_label = None


def _parse(response, schema):
    """Prefer the SDK's parsed object; fall back to raw JSON text."""
    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, schema):
        return parsed
    if isinstance(parsed, dict):
        return schema.model_validate(parsed)
    text = (response.text or "").strip()
    if not text:
        raise ValueError("model returned an empty response")
    return schema.model_validate(json.loads(text))


def _ensure_discount_figure(deck, extraction, promotion=None) -> None:
    """Ensure discount_figure is populated if promotional discount data exists."""
    if getattr(deck, "discount_figure", None):
        return

    discount = None
    if promotion and isinstance(promotion, dict):
        discount = promotion.get("discount")

    if not discount and extraction and getattr(extraction, "offer_mechanic", None):
        for token in extraction.offer_mechanic.replace("-", " -").split():
            if token.strip("-").rstrip("%").isdigit() and "%" in token:
                discount = f"-{token.strip('-')}"
                break

    if not discount and promotion and isinstance(promotion, dict):
        price = promotion.get("price")
        old_price = promotion.get("old_price")
        if price and old_price:
            try:
                p, op = float(price), float(old_price)
                if op > p > 0:
                    pct = int(round((1 - p / op) * 100))
                    if pct > 0:
                        discount = f"-{pct}%"
            except (TypeError, ValueError):
                pass

    if discount:
        deck.discount_figure = discount

