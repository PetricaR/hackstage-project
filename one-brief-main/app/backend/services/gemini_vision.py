"""Stages 4, 5 and 7b — multimodal understanding of images.

Stages 4 and 5 are two separate passes over the same upload on purpose: stage 4 extracts
what is allowed to vary between campaigns, stage 5 extracts what must stay fixed.
"""

import json

from google.genai import types

from core.config import settings
from schemas.ai import (
    AnchorSchema,
    BrandDNASchema,
    ReferenceTechniqueSchema,
    VisualQualityCheckSchema,
)
from services import stub
from services.gemini_client import get_client
from services.gemini_text import _parse
from services.prompts import (
    ANCHOR_SYSTEM_PROMPT,
    BRAND_DNA_SYSTEM_PROMPT,
    REFERENCE_TECHNIQUE_SYSTEM_PROMPT,
    SCENE_QUALITY_CHECK_SYSTEM_PROMPT,
    VISUAL_QUALITY_CHECK_SYSTEM_PROMPT,
)


async def _analyze(
    image_bytes: bytes, mime_type: str, system_prompt: str, schema, user_prompt: str
):
    client = get_client()
    response = await client.aio.models.generate_content(
        model=settings.gemini_text_model,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            user_prompt,
        ],
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.1,
            response_mime_type="application/json",
            response_schema=schema,
        ),
    )
    return _parse(response, schema)


async def extract_technique(
    image_bytes: bytes, mime_type: str = "image/png"
) -> ReferenceTechniqueSchema:
    """Stage 4 — the reusable structural technique behind one reference visual."""
    if not settings.gemini_enabled:
        return stub.reference_technique(image_bytes)

    return await _analyze(
        image_bytes,
        mime_type,
        REFERENCE_TECHNIQUE_SYSTEM_PROMPT,
        ReferenceTechniqueSchema,
        "Analyse the structural and creative technique used to build this visual.",
    )


async def extract_brand_dna(
    images: list[tuple[bytes, str]], existing: BrandDNASchema | None = None
) -> BrandDNASchema:
    """Stage 5 — brand constants, derived across several assets at once.

    Passing multiple assets in one call lets the model report what actually recurs rather
    than what happens to be true of a single visual. `existing` is fed back in so each
    run refines the brand's DNA instead of overwriting it from scratch.
    """
    if not settings.gemini_enabled:
        return stub.brand_dna(len(images))

    user_prompt = (
        "Extract the brand constants that recur across all of the attached visuals. "
        "Report only rules that hold across them, not one-off campaign choices."
    )
    if existing:
        user_prompt += (
            "\n\nThis is the brand DNA recorded so far. Confirm or refine it against the "
            "attached visuals; keep what still holds.\n"
            f"{existing.model_dump_json(indent=2)}"
        )

    client = get_client()
    parts = [types.Part.from_bytes(data=data, mime_type=mime) for data, mime in images]
    response = await client.aio.models.generate_content(
        model=settings.gemini_text_model,
        contents=[*parts, user_prompt],
        config=types.GenerateContentConfig(
            system_instruction=BRAND_DNA_SYSTEM_PROMPT,
            temperature=0.1,
            response_mime_type="application/json",
            response_schema=BrandDNASchema,
        ),
    )
    return _parse(response, BrandDNASchema)


async def locate_product_slot(
    scene_bytes: bytes, mime_type: str = "image/png"
) -> AnchorSchema:
    """Stage 7b, phase 1 — find the reserved area the packshot should be pasted into."""
    if not settings.gemini_enabled:
        return stub.anchor(scene_bytes)

    return await _analyze(
        scene_bytes,
        mime_type,
        ANCHOR_SYSTEM_PROMPT,
        AnchorSchema,
        "Return the bounding box of the empty area reserved for the product packshot.",
    )


async def verify_scene(
    scene_bytes: bytes, copy_deck, slot, mime_type: str = "image/png", offer_slot=None
) -> VisualQualityCheckSchema:
    """Stage 7c — check the layout before a product is composited into it.

    Cheaper and more effective than checking only the finished composite: the two things
    most likely to be wrong — copy the image model paraphrased, and a product it drew into
    the reserved area — are both visible here, and both are fixed by re-rendering the
    scene rather than by touching the product.

    `offer_slot` says the offer block is being typeset onto the frame afterwards. The review
    then covers the headline and the ground and nothing else: the prices, the badge and the
    small print are not in this frame yet, and a reviewer told to check them against the deck
    will report every one of them missing and fail a render that is doing exactly as it was
    told.
    """
    if not settings.gemini_enabled:
        return stub.visual_quality_check(scene_bytes)

    from services.layout import describe
    from services.prompts import describe_price_lockup

    typeset_offer = offer_slot is not None
    if typeset_offer:
        # Only what the model was actually asked to set.
        deck_json = json.dumps(
            {"headline_lines": list(getattr(copy_deck, "headline_lines", []) or [])},
            ensure_ascii=False,
            indent=2,
        )
    else:
        deck_json = copy_deck.model_dump_json(indent=2) if copy_deck else "{}"
    # The same statement the renderer was given. Without it the reviewer judged the price
    # against a house style of its own and failed the brand's actual lockup — a large
    # integer with the currency stacked over the decimals beside it — on every render,
    # which threw away correct layouts and paid for a 2K re-render to do it.
    lockup = ""
    if copy_deck and not typeset_offer:
        lockup = describe_price_lockup(
            "Full price value", getattr(copy_deck, "price_full_value", None)
        ) + describe_price_lockup(
            "Member price value", getattr(copy_deck, "price_member_value", None)
        )
    # No slot means no packshot is coming and the layout was asked to render the product
    # itself, so section 1 has nothing to judge. Left in, it fails every render for the one
    # thing the render was told to do — which is what made a brief with no packshot cost
    # three renders and keep the one that ignored the instruction.
    if slot is None:
        reserved = (
            "There is no reserved rectangle in this layout: no packshot will be composited "
            "and the product is rendered as part of the artwork. Skip section 1 entirely, "
            "report nothing about a reserved or empty area, and leave "
            "`reserved_area_occupied` false. A product in the middle of the frame is what "
            "was asked for here.\n\n"
        )
    else:
        reserved = f"Reserved rectangle that must be empty: {describe(slot)}.\n\n"

    offer = ""
    if typeset_offer:
        offer = (
            f"The offer block is printed onto this artwork afterwards, by the studio, into "
            f"{describe(offer_slot)}. It is not in the frame you are looking at and its "
            "absence is not a defect. Report nothing about a missing price, discount "
            "figure, loyalty badge, product name, validity date, unit price or footer — "
            "none of them belong to this render.\n"
            "Do report any panel, price, badge, placeholder or invented copy the layout has "
            "drawn for itself, wherever it is in the frame — that is a second offer block "
            "under the real one.\n"
            "The product is a different matter. The block is printed OVER the artwork and "
            "is opaque, so a product standing behind it is a product partly hidden by it, "
            "which is how this brand builds these layouts: the pack runs down the frame and "
            "the panel passes in front of its lower part. Do not report that as a defect, "
            "and do not report the product's base, shadow or reflection reaching into the "
            "rectangle. Report it ONLY when the block covers the part of the pack a shopper "
            "identifies it by — its brand name, its logo, its label artwork or its stated "
            "size. What has to survive the printing is the product's face, not its "
            "feet.\n\n"
        )

    return await _analyze(
        scene_bytes,
        mime_type,
        SCENE_QUALITY_CHECK_SYSTEM_PROMPT,
        VisualQualityCheckSchema,
        reserved
        + offer
        + f"Copy deck the artwork must match exactly:\n{deck_json}\n\n"
        + (f"How each price was specified to be set:\n{lockup}\n" if lockup else "")
        + "Review the attached layout.",
    )


async def verify_visual_quality(
    image_bytes: bytes, mime_type: str = "image/png"
) -> VisualQualityCheckSchema:
    """Stage 9 — check the finished composite for seams, duplicate products and grounding."""
    if not settings.gemini_enabled:
        return stub.visual_quality_check(image_bytes)

    return await _analyze(
        image_bytes,
        mime_type,
        VISUAL_QUALITY_CHECK_SYSTEM_PROMPT,
        VisualQualityCheckSchema,
        "Review the attached finished artwork.",
    )
