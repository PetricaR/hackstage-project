"""Stages 1, 2, 3, 6, 7, 8 — the brief's journey through the pipeline."""

import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from api.deps import SessionDep
from core import storage
from models.core import (
    Brand,
    BrandDNA,
    Brief,
    BriefExtraction,
    BriefStatus,
    GeneratedVisual,
    Product,
    ReferenceAsset,
)
from schemas.api import (
    AnswerQuestions,
    BriefCreate,
    BriefRead,
    ComposeRequest,
    DraftEnhanceRequest,
    DraftEnhanceResponse,
    ExtractionRead,
    GeneratedVisualRead,
    MatchRead,
)
from services import formats, gemini_text, matching, pipeline

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/briefs", tags=["briefs"])


async def _load(session, brief_id: str) -> Brief:
    brief = await session.get(Brief, brief_id)
    if brief is None:
        raise HTTPException(404, "brief not found")
    return brief


async def _read(session, brief: Brief) -> BriefRead:
    extraction = await session.get(BriefExtraction, brief.id)
    return BriefRead(
        id=brief.id,
        brand_id=brief.brand_id,
        raw_text=brief.raw_text,
        refined_text=brief.refined_text,
        status=brief.status,
        error=brief.error,
        extraction=ExtractionRead(**extraction.model_dump(exclude={"brief_id"}))
        if extraction
        else None,
    )


@router.post("", response_model=BriefRead, status_code=201)
async def create_brief(payload: BriefCreate, session: SessionDep) -> BriefRead:
    """Stage 1 — the marketer submits their brief as free text."""
    if await session.get(Brand, payload.brand_id) is None:
        raise HTTPException(404, "brand not found")

    brief = Brief(brand_id=payload.brand_id, raw_text=payload.raw_text)
    session.add(brief)
    await session.commit()
    await session.refresh(brief)
    return await _read(session, brief)


@router.get("", response_model=list[BriefRead])
async def list_briefs(session: SessionDep, brand_id: str | None = None) -> list[BriefRead]:
    statement = select(Brief).order_by(Brief.created_at.desc())
    if brand_id:
        statement = statement.where(Brief.brand_id == brand_id)
    briefs = (await session.execute(statement)).scalars().all()
    return [await _read(session, b) for b in briefs]


@router.get("/{brief_id}", response_model=BriefRead)
async def get_brief(brief_id: str, session: SessionDep) -> BriefRead:
    """Polled by the frontend while background stages run."""
    return await _read(session, await _load(session, brief_id))


@router.post("/{brief_id}/refine", response_model=BriefRead)
async def refine(brief_id: str, session: SessionDep) -> BriefRead:
    """Stage 2 — improve clarity without touching scope or direction."""
    brief = await _load(session, brief_id)
    try:
        brief.refined_text = await gemini_text.refine_brief(brief.raw_text)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"refinement failed: {exc}") from exc

    brief.status = BriefStatus.REFINED
    brief.error = None
    session.add(brief)
    await session.commit()
    await session.refresh(brief)
    return await _read(session, brief)


def _get_season(month: int) -> str:
    if month in (12, 1, 2):
        return "Winter"
    if month in (3, 4, 5):
        return "Spring"
    if month in (6, 7, 8):
        return "Summer"
    return "Autumn"


@router.post("/enhance-draft", response_model=DraftEnhanceResponse)
async def enhance_draft(
    payload: DraftEnhanceRequest,
    session: SessionDep,
) -> DraftEnhanceResponse:
    """Enhance and structure raw draft brief text and selected products using Gemini with date, brand, and product metadata."""
    try:
        # 1. Date Context
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d (%A, %d %B %Y)")
        season = _get_season(now.month)
        date_context = (
            f"Current Local Date: {date_str}\n"
            f"Current Year: {now.year}\n"
            f"Current Season: {season}\n"
            f"Active Campaign Validity Window: {now.day}–{now.day+6} {now.strftime('%B %Y')}"
        )

        # 2. Brand Settings & Brand DNA
        brand = None
        if payload.brand_id:
            brand = await session.get(Brand, payload.brand_id)
        if not brand:
            result = await session.execute(select(Brand).order_by(Brand.name).limit(1))
            brand = result.scalars().first()

        brand_context = None
        if brand:
            brand_dna = await session.get(BrandDNA, brand.id)
            dna_dict = brand_dna.model_dump(exclude_none=True) if brand_dna else {}
            brand_context = (
                f"Brand Name: {brand.name}\n"
                f"Tone of Voice: {dna_dict.get('tone_of_voice', 'Authentic, appetizing, quality-driven retail')}\n"
                f"Loyalty & App Badge: {dna_dict.get('loyalty_badge', 'Act For Good / Card Carrefour')}\n"
                f"Mandatory Tagline/Footer: {dna_dict.get('mandatory_footer', 'Carrefour — Gustul care te surprinde')}\n"
                f"Recurring Emblems: {dna_dict.get('recurring_visual_devices', 'WAU Medallion, Butcher Cut Diagram, Quality Stamps')}"
            )

        # 3. Selected Product(s) Metadata
        product_context = None
        if payload.selected_products:
            prod_lines = []
            for p in payload.selected_products:
                name = p.get("name") or p.get("Name") or ""
                sku = p.get("sku") or p.get("SKU") or ""
                cat = p.get("category") or p.get("Category") or ""
                pricing = p.get("pricing") or p.get("Pricing") or {}
                price = pricing.get("Price") if isinstance(pricing, dict) else p.get("price")
                old_price = pricing.get("OldPrice") if isinstance(pricing, dict) else p.get("old_price")
                discount = pricing.get("Discount") if isinstance(pricing, dict) else p.get("discount")
                unit = pricing.get("Unit") if isinstance(pricing, dict) else p.get("unit") or ""
                desc = p.get("description") or ""

                line = f"- Product: {name}"
                if sku:
                    line += f" (SKU: {sku})"
                if cat:
                    line += f" | Category: {cat}"
                if price is not None:
                    line += f" | Promo Price: {price} RON"
                if old_price is not None:
                    line += f" | Old Price: {old_price} RON"
                if discount:
                    line += f" | Discount: {discount}"
                if unit:
                    line += f" | Pack Size: {unit}"
                if desc:
                    line += f" | Details: {desc}"
                prod_lines.append(line)
            product_context = "\n".join(prod_lines)

        enhanced = await gemini_text.refine_brief(
            raw_text=payload.raw_text,
            brand_context=brand_context,
            product_context=product_context,
            date_context=date_context,
        )
        return DraftEnhanceResponse(enhanced_text=enhanced)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Enhancement failed: {exc}") from exc


@router.post("/{brief_id}/extract", response_model=BriefRead)
async def extract(brief_id: str, session: SessionDep) -> BriefRead:
    """Stage 3 — parse into a structured brief; undetermined fields become questions."""
    brief = await _load(session, brief_id)
    source = brief.refined_text or brief.raw_text

    existing = await session.get(BriefExtraction, brief_id)
    answers = existing.answers if existing else {}

    try:
        result = await gemini_text.extract_brief(source, answers)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"extraction failed: {exc}") from exc

    def store(brief: Brief, extraction: BriefExtraction) -> None:
        for key, value in result.model_dump().items():
            setattr(extraction, key, value)
        extraction.answers = answers
        brief.status = (
            BriefStatus.NEEDS_INPUT if result.open_questions else BriefStatus.READY
        )
        brief.error = None
        session.add_all([extraction, brief])

    store(brief, existing or BriefExtraction(brief_id=brief_id))
    try:
        await session.commit()
    except IntegrityError:
        # Two extractions of the same brief overlapped. The row is read before the model
        # call and written after it, and that call takes seconds — long enough for a second
        # request to have found no row either, so both try to insert one. The other request
        # won the insert; fold this result into its row rather than failing a request that
        # did all its work. Last writer wins, and both wrote the same brief.
        await session.rollback()
        brief = await _load(session, brief_id)
        extraction = await session.get(BriefExtraction, brief_id)
        if extraction is None:
            raise
        store(brief, extraction)
        await session.commit()

    await session.refresh(brief)
    return await _read(session, brief)


@router.post("/{brief_id}/answers", response_model=BriefRead)
async def answer_questions(
    brief_id: str, payload: AnswerQuestions, session: SessionDep
) -> BriefRead:
    """Stage 3, continued — the marketer answers the open questions, then we re-extract
    so the answers land in the structured fields instead of sitting beside them."""
    await _load(session, brief_id)
    extraction = await session.get(BriefExtraction, brief_id)
    if extraction is None:
        raise HTTPException(409, "brief has not been extracted yet")

    extraction.answers = {**extraction.answers, **payload.answers}
    session.add(extraction)
    await session.commit()

    return await extract(brief_id, session)


@router.post("/{brief_id}/match", response_model=list[MatchRead])
async def match(brief_id: str, session: SessionDep) -> list[MatchRead]:
    """Stage 6 — rank this brand's reference assets against the brief."""
    await _load(session, brief_id)
    if await session.get(BriefExtraction, brief_id) is None:
        raise HTTPException(409, "brief has not been extracted yet")

    visual = await pipeline.match_brief(brief_id)
    if visual is None:
        raise HTTPException(500, "matching produced no result")

    results = []
    for ref_id in visual.matched_reference_ids:
        asset = await session.get(ReferenceAsset, ref_id)
        if asset is None:
            continue
        results.append(
            MatchRead(
                reference_id=ref_id,
                score=visual.match_scores.get(ref_id, 0.0),
                contributes=matching.contributions_for(ref_id, visual.match_provenance),
                image_asset_id=asset.image_asset_id,
                layout_archetype=asset.layout_archetype,
            )
        )
    return results


@router.post("/{brief_id}/compose", response_model=GeneratedVisualRead, status_code=202)
async def compose(
    brief_id: str,
    payload: ComposeRequest,
    background: BackgroundTasks,
    session: SessionDep,
) -> GeneratedVisualRead:
    """Stages 7 and 8 — generate the scene, then composite the real packshot.

    Returns 202 immediately; poll `GET /api/briefs/{id}/visual` for progress.
    """
    brief = await _load(session, brief_id)
    visuals = await _visuals(session, brief_id)
    if not visuals:
        raise HTTPException(409, "brief has not been matched yet — call /match first")

    matched = visuals[0].matched_reference_ids

    # Every override is named by the client, so all of them are checked here rather than
    # being quietly ignored in the background task where nobody would see them fail.
    unknown = set(payload.elements or []) - set(matching.TECHNIQUE_ELEMENTS)
    if unknown:
        raise HTTPException(422, f"unknown technique elements: {', '.join(sorted(unknown))}")
    unnamed = [name for name in payload.formats or [] if not formats.canonical(name)]
    if unnamed:
        raise HTTPException(
            422,
            f"unknown output formats: {', '.join(unnamed)}. "
            f"Shipped formats are {', '.join(formats.SPECS)}.",
        )
    if payload.primary_reference_id and payload.primary_reference_id not in matched:
        raise HTTPException(422, "primary_reference_id is not one of this brief's matches")
    if payload.product_id and payload.product_id != pipeline.NO_PACKSHOT:
        # An unknown id used to fall through to "no packshot available" and a valid id from
        # another brand used to composite that brand's product into this one's artwork —
        # both reported as a successful composition. Neither is something the caller asked
        # for, so neither is something to carry on past.
        product = await session.get(Product, payload.product_id)
        if product is None or product.brand_id != brief.brand_id:
            raise HTTPException(
                422, "product_id is not a packshot belonging to this brief's brand"
            )

    # Every format goes to "composing" here, not just one of them, and not later. A
    # background task runs after the response has been sent, so between the 202 and its first
    # commit the rows still say whatever the last run left on them — and a client that polls
    # in that window reads "composed", concludes the render it just asked for has finished,
    # and stops polling in front of the previous artwork. Marking them in the request closes
    # the gap for good: the state the client is told about is the state the database is in
    # when it is told.
    for row in visuals:
        row.status = "composing"
        row.error = None
        row.progress = None
    session.add_all(visuals)
    await session.commit()

    # By keyword: this signature grew an output-format list in front of the overrides, and
    # a positional call would have shifted every one of them along by a place.
    background.add_task(
        pipeline.compose_visual,
        brief_id,
        output_formats=payload.formats,
        product_id=payload.product_id,
        primary_reference_id=payload.primary_reference_id,
        elements=payload.elements,
    )

    # The brief's own format, which is the row `GET /visual` will hand back on every poll.
    # Returning whichever row the query happened to put first meant the client could be given
    # one row's id and then poll a different row's status.
    return GeneratedVisualRead(**(await _primary(session, brief_id, visuals)).model_dump())


@router.get("/{brief_id}/visual", response_model=GeneratedVisualRead | None)
async def get_visual(brief_id: str, session: SessionDep) -> GeneratedVisualRead | None:
    """The brief's own format, which is the one asset it certainly asked for.

    Kept as the single-visual view it always was. `/visuals` is the whole set.
    """
    visuals = await _visuals(session, brief_id)
    if not visuals:
        return None
    return GeneratedVisualRead(**(await _primary(session, brief_id, visuals)).model_dump())


@router.get("/{brief_id}/visuals", response_model=list[GeneratedVisualRead])
async def get_visuals(brief_id: str, session: SessionDep) -> list[GeneratedVisualRead]:
    """Every format this brief has been composed in, in the studio's own format order."""
    order = list(formats.SPECS)
    visuals = sorted(
        await _visuals(session, brief_id),
        key=lambda v: order.index(v.format) if v.format in order else len(order),
    )
    return [GeneratedVisualRead(**visual.model_dump()) for visual in visuals]


async def _primary(
    session, brief_id: str, visuals: list[GeneratedVisual]
) -> GeneratedVisual:
    """The row for the brief's own format — the one asset it certainly asked for.

    Used by both `POST /compose` and `GET /visual` so that the row a client is handed when it
    starts a composition is the row it then polls. They disagreed, and the client was left
    watching a status that belonged to a different format.
    """
    extraction = await session.get(BriefExtraction, brief_id)
    wanted = formats.canonical(extraction.format if extraction else None) or formats.DEFAULT
    return next((v for v in visuals if v.format == wanted), visuals[0])


async def _visuals(session, brief_id: str) -> list[GeneratedVisual]:
    return list(
        (
            await session.execute(
                select(GeneratedVisual)
                .where(GeneratedVisual.brief_id == brief_id)
                .order_by(GeneratedVisual.created_at)
            )
        ).scalars().all()
    )


@router.delete("/{brief_id}", status_code=204)
async def delete_brief(brief_id: str, session: SessionDep) -> None:
    """Delete a campaign: the brief, its extraction, its visuals and their rendered images.

    Everything that exists only because of this brief goes with it. What does not is left
    alone — the brand, its reference library and its Brand DNA are the studio's standing
    setup, and the products are brand-level records that other briefs resolve against. A
    campaign that sourced a packshot is not the reason that packshot exists any more.

    The images go before the rows. Both orders leave a mess if the process dies halfway
    through, and this is the recoverable one: a row pointing at a missing image renders as a
    broken campaign somebody can delete again, while a file with no row pointing at it is
    invisible and stays on disk forever.
    """
    brief = await _load(session, brief_id)

    visuals = (
        await session.execute(
            select(GeneratedVisual).where(GeneratedVisual.brief_id == brief_id)
        )
    ).scalars().all()

    # A visual that was never composited stores one image under both ids, so the same asset
    # can be named twice and a blind second delete would look like a failure.
    assets = {
        asset_id
        for visual in visuals
        for asset_id in (visual.scene_image_asset_id, visual.final_image_asset_id)
        if asset_id
    }
    removed = sum(storage.delete(asset_id) for asset_id in assets)

    for visual in visuals:
        await session.delete(visual)
    extraction = await session.get(BriefExtraction, brief_id)
    if extraction is not None:
        await session.delete(extraction)
    await session.delete(brief)
    await session.commit()

    logger.info(
        "deleted brief %s: %s visual(s), %s of %s image(s)",
        brief_id, len(visuals), removed, len(assets),
    )
