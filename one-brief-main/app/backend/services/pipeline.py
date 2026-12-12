"""Pipeline orchestration for the stages that run in the background.

Each function owns one stage transition, takes its own DB session (background tasks
outlive the request's session) and records failure on the row rather than raising into
nowhere.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlmodel import select

from core import storage
from core.config import settings
from core.db import async_session_maker
from models.core import (
    BrandDNA,
    Brief,
    BriefExtraction,
    BriefStatus,
    GeneratedVisual,
    Product,
    ReferenceAsset,
)
from schemas.ai import AnchorSchema, BrandDNASchema, CopyDeckSchema
from services import (
    compositing,
    cutout,
    formats,
    gemini_embed,
    gemini_image,
    gemini_text,
    gemini_vision,
    layout,
    matching,
    offer_block,
    packshot_sourcing,
)
from services.prompts import build_composition_prompt

logger = logging.getLogger(__name__)

# Stage 5 looks at several assets at once so it reports what recurs, not what one visual
# happens to do.
BRAND_DNA_SAMPLE_SIZE = 6

# What stage 7 will accept without a clean pass. The reviewer fails a render for anything
# it can fault, and most of what it faults is a matter of degree — a gradient it would have
# made softer, a margin it would have set wider. Re-rendering for those trades a minute for
# a differently-arguable frame, and it is a fresh sample, so it can just as easily come back
# worse. What is not a matter of degree is the copy: a misspelt headline is a misprint at
# any score. So a render is good enough when the words are right and nothing else is badly
# wrong, and only the words are worth a re-render on their own.
SCENE_ACCEPT_SCORE = 8


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def analyze_reference_asset(asset_id: str, refresh_dna: bool = True) -> None:
    """Stage 4, then stage 5 — technique per asset, then refresh the brand's DNA.

    `refresh_dna=False` lets a caller analysing a batch skip the per-asset refresh and run
    one at the end instead. Stage 5 samples the brand's most recent uploads rather than the
    asset in hand, so running it once per file in a batch re-reads the same images and
    re-runs the same multi-image vision call for an answer that only the last run can give.
    """
    async with async_session_maker() as session:
        asset = await session.get(ReferenceAsset, asset_id)
        if asset is None:
            logger.warning("reference asset %s vanished before analysis", asset_id)
            return

        try:
            image_bytes = storage.get(asset.image_asset_id)
            mime = storage.mime_for(asset.image_asset_id)

            technique = await gemini_vision.extract_technique(image_bytes, mime)
            # Field names are shared between the AI schema and the table, so copy by name —
            # a new technique field then needs adding in one place, not three.
            for field, value in technique.model_dump().items():
                setattr(asset, field, value)

            asset.embedding = await gemini_embed.embed_document(
                gemini_embed.reference_to_text(asset)
            )
            asset.analyzed = True
            asset.error = None
        except Exception as exc:  # noqa: BLE001 — surfaced on the row for the UI
            logger.exception("stage 4 failed for asset %s", asset_id)
            asset.error = str(exc)
            asset.analyzed = False

        session.add(asset)
        await session.commit()
        brand_id = asset.brand_id

    if refresh_dna:
        await refresh_brand_dna(brand_id)


async def analyze_reference_assets(asset_ids: list[str], brand_id: str) -> None:
    """Stage 4 across a whole upload, then stage 5 once at the end.

    Queued as a single background task rather than one per file, because FastAPI runs
    background tasks strictly in order: a six-file upload was six vision calls and six
    embeddings end to end, each waiting on the one before it, for work where no asset
    depends on any other. They run together instead, up to
    `reference_analysis_concurrency` at a time — the limit is the API's rate limit, not
    anything about the assets.

    Every failure is already recorded on its own row by `analyze_reference_asset`, so a
    bad file must not take the batch's Brand DNA refresh down with it.
    """
    limit = asyncio.Semaphore(max(1, settings.reference_analysis_concurrency))

    async def analyze(asset_id: str) -> None:
        async with limit:
            await analyze_reference_asset(asset_id, refresh_dna=False)

    outcomes = await asyncio.gather(
        *(analyze(asset_id) for asset_id in asset_ids), return_exceptions=True
    )
    for asset_id, outcome in zip(asset_ids, outcomes, strict=True):
        if isinstance(outcome, BaseException):
            logger.error("stage 4 raised for asset %s: %s", asset_id, outcome)

    await refresh_brand_dna(brand_id)


async def reembed_reference_asset(asset_id: str) -> None:
    """Re-embed a reference asset after its technique was edited by hand, so stage 6 ranks
    on the corrected values."""
    async with async_session_maker() as session:
        asset = await session.get(ReferenceAsset, asset_id)
        if asset is None:
            return
        try:
            asset.embedding = await gemini_embed.embed_document(
                gemini_embed.reference_to_text(asset)
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("re-embedding failed for asset %s", asset_id)
            asset.error = str(exc)
        session.add(asset)
        await session.commit()


async def refresh_brand_dna(brand_id: str) -> None:
    """Stage 5 — re-derive the brand's fixed constants from its most recent uploads."""
    async with async_session_maker() as session:
        assets = (
            await session.execute(
                select(ReferenceAsset)
                .where(ReferenceAsset.brand_id == brand_id)
                .order_by(ReferenceAsset.created_at.desc())
                .limit(BRAND_DNA_SAMPLE_SIZE)
            )
        ).scalars().all()

        images = [
            (storage.get(a.image_asset_id), storage.mime_for(a.image_asset_id))
            for a in assets
            if storage.exists(a.image_asset_id)
        ]
        if not images:
            return

        dna = await session.get(BrandDNA, brand_id)

        if dna is not None and dna.locked:
            # A human has signed off on these constants. Getting the palette or the logo
            # rule wrong propagates into every generated visual, so a lock wins over
            # re-extraction.
            logger.info("brand %s DNA is locked — skipping re-extraction", brand_id)
            return

        # Feed the current DNA back in so each run refines it rather than starting over.
        existing = None
        if dna and dna.palette:
            fields = BrandDNASchema.model_fields
            existing = BrandDNASchema.model_construct(
                **{name: (getattr(dna, name, None) or "") for name in fields}
            )

        try:
            result = await gemini_vision.extract_brand_dna(images, existing)
        except Exception:  # noqa: BLE001
            logger.exception("stage 5 failed for brand %s", brand_id)
            return

        if dna is None:
            dna = BrandDNA(brand_id=brand_id)
        else:
            # Only count a revision when there was already a version to revise.
            dna.version += 1
        for field, value in result.model_dump().items():
            setattr(dna, field, value)
        dna.source_asset_count = len(images)
        dna.updated_at = _now()
        session.add(dna)
        await session.commit()


async def match_brief(brief_id: str) -> GeneratedVisual | None:
    """Stage 6 — rank the brand's references against the brief and assign elements."""
    async with async_session_maker() as session:
        brief = await session.get(Brief, brief_id)
        extraction = await session.get(BriefExtraction, brief_id)
        if brief is None or extraction is None:
            return None

        assets = (
            await session.execute(
                select(ReferenceAsset).where(
                    ReferenceAsset.brand_id == brief.brand_id,
                    ReferenceAsset.analyzed == True,  # noqa: E712 — SQL comparison
                )
            )
        ).scalars().all()

        query = await gemini_embed.embed_query(gemini_embed.extraction_to_text(extraction))
        matches = matching.rank_references(query, list(assets), extraction)
        provenance = matching.assign_elements(matches, {a.id: a for a in assets})

        visual = (
            await session.execute(
                select(GeneratedVisual).where(GeneratedVisual.brief_id == brief_id)
            )
        ).scalars().first() or GeneratedVisual(brief_id=brief_id)

        visual.matched_reference_ids = [m.reference_id for m in matches]
        visual.match_provenance = provenance
        visual.match_scores = {m.reference_id: m.score for m in matches}
        # The brief's own format. Composing may add rows for other formats beside this one,
        # and they all need to say which frame they are.
        visual.format = formats.canonical(extraction.format) or formats.DEFAULT
        visual.status = "matched"
        visual.error = None
        session.add(visual)

        brief.status = BriefStatus.MATCHED
        session.add(brief)
        await session.commit()
        await session.refresh(visual)
        return visual


#: The steps of `compose_visual`, in order, as the UI names them. Composition is one
#: background job that takes most of a minute against real models, so it reports where it
#: has got to rather than leaving the frontend to spin and guess.
#:
#: Sourcing and the concept are one step because they run as one: the concept is written
#: from the brief and the brand, and knows nothing about which packshot the cascade comes
#: back with, so there is nothing for either to wait on.
COMPOSE_STEPS: tuple[tuple[str, str], ...] = (
    ("packshot", "Sourcing the packshot and developing the concept"),
    ("copy", "Writing the copy deck"),
    ("scene", "Rendering the layout"),
    ("anchor", "Locating the product slot"),
    ("composite", "Compositing the real packshot"),
    ("preflight", "Running pre-flight checks"),
)


@dataclass(frozen=True)
class _Packshot:
    """The product, flattened off its row.

    The per-format renders each run on their own database session, and a `Product` loaded
    on one session cannot be read from another. It is also not always a row at all — a
    generated stand-in is used for the composition and deliberately never registered — so
    what travels between them is the handful of values the composite and its provenance
    note actually read.
    """

    asset_id: str
    name: str
    source: str | None
    is_photograph: bool
    note: str | None


#: The three steps that only run when a real packshot is going to be pasted in. With none —
#: because the brief resolved to no photograph, or because the marketer asked for the product
#: to be rendered instead — the job finishes at the layout.
_COMPOSITE_STEPS = ("anchor", "composite", "preflight")


def _active_steps(will_composite: bool) -> tuple[str, ...]:
    """The steps this composition is actually going to run, in order."""
    return tuple(
        name
        for name, _ in COMPOSE_STEPS
        if will_composite or name not in _COMPOSITE_STEPS
    )


def _progress(key: str, detail: str | None = None, steps: tuple[str, ...] | None = None) -> dict:
    """Where the job has got to, counted against the steps that apply to it.

    `steps` is what stops the bar stalling. Counted against all six unconditionally, a
    composition with nothing to composite reported "step 3 of 6" and then finished — the last
    three never run, so the workspace sat at 3/6 with "Locating the product slot" still queued
    for a job that had already returned. It is sent as well as counted so the workspace can
    show the steps this run has rather than greying out three that were never going to happen.
    """
    active = steps if steps is not None else tuple(name for name, _ in COMPOSE_STEPS)
    labels = dict(COMPOSE_STEPS)
    index = active.index(key) if key in active else 0
    label = labels.get(key, key)
    return {
        "step": key,
        "label": f"{label} — {detail}" if detail else label,
        "index": index + 1,
        "total": len(active),
        "steps": list(active),
    }


async def compose_visual(
    brief_id: str,
    output_formats: list[str] | None = None,
    product_id: str | None = None,
    primary_reference_id: str | None = None,
    elements: list[str] | None = None,
) -> None:
    """Stages 7 and 8, once per requested output format.

    One brief, several deliverables. A story is not a crop of a square — the headline breaks
    differently, the offer block sits somewhere else, the product needs a different share of
    the frame — so each format is rendered, reviewed and composited on its own.

    What is decided once, before any of them start, is everything that is about the campaign
    rather than about the frame: which packshot, what the offer is, what the idea is, and the
    exact words. Deciding those per format would triple the model calls and, worse, let the
    square and the story go out with different headlines.

    `primary_reference_id` and `elements` are the marketer's edit of what this composition
    inherits from the matched references: which reference to build from, and which of its
    structural elements to take at all. Both default to what stage 6 decided, so composing
    without them is unchanged.
    """
    async with async_session_maker() as session:
        brief = await session.get(Brief, brief_id)
        extraction = await session.get(BriefExtraction, brief_id)
        match = await _match_row(session, brief_id)

        if brief is None or extraction is None or match is None:
            logger.warning("cannot compose brief %s — missing brief/extraction/match", brief_id)
            return

        wanted = _wanted_formats(output_formats, extraction.format)
        visuals = await _visuals_for(session, brief_id, wanted, match)

        brief.status = BriefStatus.COMPOSING
        for visual in visuals.values():
            visual.status = "composing"
            visual.error = None
            visual.progress = None
        session.add_all([brief, *visuals.values()])
        await session.commit()

        # Which steps this run has. Not known at the first one: whether anything is composited
        # depends on what the sourcing cascade comes back with, and that IS the first step. So
        # it starts as all of them and narrows the moment the answer is in — which is before
        # any step that could be dropped.
        active_steps: tuple[str, ...] = _active_steps(True)

        async def step(key: str, detail: str | None = None) -> None:
            """Record which shared step is running, on every format's row at once."""
            for visual in visuals.values():
                visual.progress = _progress(key, detail, active_steps)
            session.add_all(list(visuals.values()))
            await session.commit()

        try:
            dna = await session.get(BrandDNA, brief.brand_id)

            # What this composition inherits from the references — the ranking's decision,
            # edited by whatever the marketer chose.
            assets_by_id = {}
            for ref_id in match.matched_reference_ids:
                asset = await session.get(ReferenceAsset, ref_id)
                if asset:
                    assets_by_id[ref_id] = asset
            provenance = matching.select_provenance(
                match.match_provenance, elements, primary_reference_id, assets_by_id
            )
            contributing = {
                source["reference_id"] for source in provenance.values() if source.get("reference_id")
            }

            # Only the references this composition is actually taking something from are
            # attached, primary first. An attached image is a strong pull towards copying
            # it, so sending one whose technique was deselected works against the very
            # thing deselecting it asked for. Inheriting nothing therefore attaches
            # nothing: a brief can be composed from the brand constants alone, either
            # because the marketer asked for that or because this brand has no analysed
            # references yet.
            references = []
            ordered = sorted(
                (rid for rid in match.matched_reference_ids if rid in contributing),
                key=lambda rid: rid != primary_reference_id,
            )
            for ref_id in ordered:
                asset = assets_by_id.get(ref_id)
                if asset and storage.exists(asset.image_asset_id):
                    references.append(
                        (
                            storage.get(asset.image_asset_id),
                            storage.mime_for(asset.image_asset_id),
                        )
                    )

            logo = None
            if dna and dna.logo_asset_id and storage.exists(dna.logo_asset_id):
                logo = (storage.get(dna.logo_asset_id), storage.mime_for(dna.logo_asset_id))

            report: dict = {
                "technique": {
                    "primary_reference_id": primary_reference_id,
                    "elements": sorted(provenance),
                }
            }

            # --- The packshot and the concept, together. Stage 7 has to build a layout
            # around a product, and it cannot light a region for something whose shape and
            # tone it has never been told — but the concept is written from the brief and
            # the brand and does not care which packshot turns up, so it has nothing to
            # wait for. Sourcing is the slowest step before the render (a cascade that may
            # end in a web search or a render of its own) and the concept is a text call;
            # run in sequence, the pipeline paid for both. ---
            await step("packshot")

            async def source() -> tuple[Product | None, dict | None, str | None]:
                """The packshot, the offer that goes with it, and its shape and tone."""
                product = await _resolve_product(
                    session, brief.brand_id, extraction, product_id
                )
                # A product row whose packshot file is gone is the same thing as no product,
                # and has to be treated as one — otherwise a stale row shadows the sourcing
                # step and the visual ships with an empty hole where the product should be.
                # Rows and stored assets do drift apart: a wiped storage directory against a
                # kept database, a half-restored backup, a write that failed after the row
                # committed.
                if product is not None and not storage.exists(product.packshot_asset_id):
                    logger.warning(
                        "brief %s: packshot %s for product %s is missing from storage — "
                        "sourcing again",
                        brief_id, product.packshot_asset_id, product.id,
                    )
                    product = None
                if product is None and product_id is None:
                    product = await _source_missing_product(
                        session, brief.brand_id, extraction
                    )

                # The offer, from the retailer rather than from the brief text. Read after
                # the product because it is keyed on what the packshot actually turned out
                # to be.
                promotion = await _current_promotion(product)

                product_brief = None
                if product and storage.exists(product.packshot_asset_id):
                    product_brief = await asyncio.to_thread(
                        cutout.describe_for_staging,
                        storage.get(product.packshot_asset_id),
                    )
                return product, promotion, product_brief

            # --- Stage 6a: decide what the visual is about ---
            # `return_exceptions` so that one failing does not leave the other running
            # behind the error handler's back — `source` writes to this session, and a
            # sourcing commit landing after the failure path has already marked the brief
            # would be two writers on one session.
            sourced, concept = await asyncio.gather(
                source(),
                gemini_text.develop_concept(extraction, dna),
                return_exceptions=True,
            )
            for outcome in (sourced, concept):
                if isinstance(outcome, BaseException):
                    raise outcome
            product, promotion, product_brief = sourced

            if product is not None:
                report["packshot_source"] = product.packshot_source
                report["packshot_is_photograph"] = product.packshot_is_photograph
            if promotion:
                report["promotion"] = promotion

            for visual in visuals.values():
                visual.concept = concept.model_dump()
            logger.info("brief %s concept: %s", brief_id, concept.hook)

            # Settled here, before anything is rendered, because every render is built
            # around the answer. Everything it depends on is already known: whether a
            # packshot was found, and whether it is one worth compositing.
            have_packshot = bool(product and storage.exists(product.packshot_asset_id))
            will_composite = have_packshot and await _worth_compositing(product)
            report["will_composite"] = will_composite
            active_steps = _active_steps(will_composite)
            packshot = (
                _Packshot(
                    asset_id=product.packshot_asset_id,
                    name=product.name,
                    source=product.packshot_source,
                    is_photograph=bool(product.packshot_is_photograph),
                    note=product.packshot_note,
                )
                if have_packshot
                else None
            )

            # --- Stage 6b: decide the words, from the idea rather than from the brief ---
            await step("copy")
            deck = await gemini_text.write_copy_deck(extraction, dna, concept, promotion)
            for visual in visuals.values():
                visual.copy_deck = deck.model_dump()

            # Each format gets its own prompt: the aspect, the reserved rectangle and the
            # room the type has all follow the frame. The words, the idea and the packshot
            # above are shared, so the square and the story say the same thing.
            #
            # A rectangle is held open only for a packshot that is actually coming. Held
            # open for one that is not, it costs the render twice over: the model is told to
            # leave a hole for a product it will not be given, it draws the product there
            # anyway because that is the better advertisement, and the reviewer fails it for
            # doing so — every attempt, until the budget runs out and the pipeline keeps the
            # render that ignored the instruction. Which was the right render all along.
            # The offer block is the studio's to print, not the model's to draw — see
            # `services.offer_block`. Its rectangle is stated in the prompt so the render
            # leaves it as background, and it is typeset onto the frame afterwards.
            typeset_offer = settings.enable_typeset_offer_block
            report["typeset_offer_block"] = typeset_offer

            # Both rectangles are settled here, once per format, and travel with the job.
            # `offer_slot` in particular has to mean the same thing in four places — the
            # render is told to leave it alone, the reviewer is told not to miss it, the block
            # is pasted into it and the packshot is kept out of it — and it was being derived
            # here for the prompt and derived again inside `_compose_one_format` for the other
            # three. Two derivations of one rectangle is one more than the invariant allows.
            jobs = []
            for output_format, visual in visuals.items():
                framed = extraction.model_copy(update={"format": output_format})
                slot = layout.reserved_slot(output_format) if will_composite else None
                offer_slot = offer_block.anchor(output_format) if typeset_offer else None
                prompt = build_composition_prompt(
                    framed, dna, provenance, deck, slot, concept, product_brief, offer_slot
                )
                visual.composition_prompt = prompt
                jobs.append((visual.id, output_format, prompt, slot, offer_slot))

            session.add_all(list(visuals.values()))
            await session.commit()

        except Exception as exc:  # noqa: BLE001 — surfaced on every row for the UI
            logger.exception("composition setup failed for brief %s", brief_id)
            for visual in visuals.values():
                visual.progress = None
                visual.status = "failed"
                visual.error = str(exc)
            brief.status = BriefStatus.FAILED
            brief.error = str(exc)
            session.add_all([brief, *visuals.values()])
            await session.commit()
            return

    # --- Stages 7 to 9, per format, together ---
    #
    # Each on its own session, because they run at the same time and a session is not
    # shared. Bounded, because every one of them is a 2K render and a brief asking for all
    # eleven formats would otherwise open eleven at once against the same rate limit.
    limit = asyncio.Semaphore(max(1, settings.format_render_concurrency))

    async def render_one(
        visual_id: str, output_format: str, prompt: str, slot, offer_slot
    ) -> str:
        async with limit:
            return await _compose_one_format(
                brief_id=brief_id,
                visual_id=visual_id,
                output_format=output_format,
                prompt=prompt,
                slot=slot,
                offer_slot=offer_slot,
                references=references,
                logo=logo,
                deck=deck,
                packshot=packshot,
                will_composite=will_composite,
                have_packshot=have_packshot,
                packshot_declined=product_id == NO_PACKSHOT,
                active_steps=active_steps,
                report=report,
            )

    outcomes = await asyncio.gather(
        *(render_one(*job) for job in jobs), return_exceptions=True
    )

    # One format failing is not the campaign failing. The brief is only failed when nothing
    # came out of it at all — a marketer with four good assets and a broken story does not
    # want the other four marked as failures.
    statuses = []
    for (_, output_format, *_), outcome in zip(jobs, outcomes, strict=True):
        if isinstance(outcome, BaseException):
            logger.error("format %s of brief %s raised: %s", output_format, brief_id, outcome)
            statuses.append("failed")
        else:
            statuses.append(outcome)
    composed = [s for s in statuses if s == "composed"]
    logger.info(
        "brief %s: %s of %s format(s) composed", brief_id, len(composed), len(statuses)
    )

    async with async_session_maker() as session:
        brief = await session.get(Brief, brief_id)
        if brief is not None:
            brief.status = BriefStatus.COMPOSED if composed else BriefStatus.FAILED
            brief.error = None if composed else "no format could be composed"
            session.add(brief)
            await session.commit()


async def _compose_one_format(
    *,
    brief_id: str,
    visual_id: str,
    output_format: str,
    prompt: str,
    slot: AnchorSchema | None,
    offer_slot: AnchorSchema | None,
    references: list[tuple[bytes, str]],
    logo: tuple[bytes, str] | None,
    deck: CopyDeckSchema,
    packshot: "_Packshot | None",
    will_composite: bool,
    have_packshot: bool,
    packshot_declined: bool,
    active_steps: tuple[str, ...],
    report: dict,
) -> str:
    """Stages 7 to 9 for one output format. Returns the status it left on the row.

    Owns its own session: several of these run at once and each writes its own progress as
    it goes, which the workspace polls.
    """
    async with async_session_maker() as session:
        visual = await session.get(GeneratedVisual, visual_id)
        if visual is None:
            logger.warning("visual %s vanished before its render", visual_id)
            return "failed"

        report = dict(report)

        # What this row points at before the render replaces it. A recompose overwrites both
        # ids with freshly stored blobs, and the old files are then unreachable: nothing
        # references them, so no delete ever names them again and they sit in the store
        # forever. A brief regenerated a handful of times is a handful of orphaned 2K PNGs.
        superseded = {visual.scene_image_asset_id, visual.final_image_asset_id}

        async def step(key: str, detail: str | None = None) -> None:
            visual.progress = _progress(key, detail, active_steps)
            session.add(visual)
            await session.commit()

        # `offer_slot` — the rectangle the studio prints the offer into, or None when the model
        # is drawing it — arrives with the job. It used to be re-derived here, which is the
        # same call on the same argument and so gave the same answer, right up until either
        # side of that pair was edited: the render is told to leave this rectangle alone, the
        # reviewer is told not to miss it, the block is pasted into it and the packshot is kept
        # out of it, and all four have to mean one rectangle.

        try:
            # --- Stage 7: the scene, re-rendered until the pre-flight check is satisfied ---
            async def on_attempt(attempt: int) -> None:
                await step("scene", f"render {attempt} of {settings.scene_max_attempts}")

            scene_bytes, attempts = await _render_scene(
                prompt, references, logo, output_format, deck, slot, on_attempt,
                offer_slot=offer_slot,
            )
            # The winner, scaled to the size this format actually ships at. Everything below
            # — the anchor, the composite, the pre-flight, the stored asset — works in the
            # delivered frame, so this is the last point at which the frame changes size.
            scene_bytes = await asyncio.to_thread(formats.deliver, scene_bytes, output_format)

            # The offer block, printed rather than drawn. After delivery so it is set at the
            # size that ships — type scaled down with the frame would be soft on the one
            # element that has to be legible — and before the packshot, because the anchor
            # is located on the frame the product is actually going into.
            if offer_slot is not None:
                scene_bytes = await asyncio.to_thread(
                    offer_block.paste, scene_bytes, deck, output_format
                )

            visual.scene_image_asset_id = storage.put(scene_bytes, "image/png")
            report["scene_attempts"] = attempts

            # --- Stage 8: the real packshot, composited in ---
            skip_composite = have_packshot and not will_composite

            if will_composite and packshot is not None:
                # The anchor call is a refinement, not a dependency: `slot` is already a
                # usable answer. If vision times out or errors, use the plan rather than
                # throwing away a finished layout over it.
                await step("anchor")
                try:
                    located = await gemini_vision.locate_product_slot(scene_bytes, "image/png")
                except Exception as exc:  # noqa: BLE001
                    logger.warning("anchor lookup failed for brief %s: %s", brief_id, exc)
                    located = None
                # The offer block is already printed onto this frame, so the anchor call is
                # looking at artwork that has one — and a box it returns over the price
                # lockup is a packshot pasted through the offer.
                anchor, reason = layout.reconcile(slot, located, keep_clear=offer_slot)
                logger.info("brief %s %s product slot: %s", brief_id, output_format, reason)
                visual.product_anchor_bbox = anchor.model_dump()
                report["anchor_source"] = reason

                await step("composite")
                # Off the event loop: this scales and pastes into a 2K frame, and can key
                # the packshot on the way if the stored one has no alpha of its own. Left
                # inline it blocks every other request in the process — including the poll
                # this job is reporting its progress to.
                final_bytes = await asyncio.to_thread(
                    compositing.composite_packshot,
                    scene_bytes,
                    storage.get(packshot.asset_id),
                    anchor,
                )
                if settings.enable_image_touchup:
                    final_bytes = await gemini_image.touch_up(final_bytes)

                # --- Stage 9: pre-flight on the finished composite. Re-rolling the scene
                # does not address what it finds at this point, because what it finds is in
                # the packshot — but one of those defects does have a fix, and it is the
                # commonest one there is. ---
                if settings.gemini_enabled:
                    await step("preflight")
                    try:
                        qc = await gemini_vision.verify_visual_quality(final_bytes)
                    except Exception as exc:  # noqa: BLE001 — a report, not a gate
                        logger.warning("composite check failed for brief %s: %s", brief_id, exc)
                        qc = None

                    if qc is not None and not qc.passed and _is_matte_defect(qc.issues):
                        retry = await _recut_and_recomposite(
                            brief_id, scene_bytes, packshot, anchor, qc, step
                        )
                        if retry is not None:
                            final_bytes, qc = retry

                    if qc is not None:
                        report["composite"] = qc.model_dump()
                        logger.info(
                            "brief %s %s composite check: passed=%s score=%s issues=%s",
                            brief_id, output_format, qc.passed, qc.score, qc.issues,
                        )
                        if not qc.passed:
                            visual.error = "Pre-flight found: " + "; ".join(qc.issues)

                # A packshot the app went and found itself is not the same thing as one the
                # brand supplied, and a generated one is not a photograph at all. Carry that
                # onto the visual, where whoever signs it off will see it — the provenance
                # is no use sitting on a product row nobody opens.
                needs_review = packshot.source and (
                    not packshot.is_photograph
                    or packshot.source != packshot_sourcing.PackshotSource.CARREFOUR
                )
                if needs_review:
                    visual.error = " ".join(filter(None, [packshot.note, visual.error]))

                visual.final_image_asset_id = storage.put(final_bytes, "image/png")
            else:
                # Nothing composited: the layout is the deliverable. Why it was matters to
                # whoever signs it off — a gap to fill is not the same job as a rendering to
                # check against the real pack.
                visual.final_image_asset_id = visual.scene_image_asset_id
                if skip_composite:
                    report["composite_skipped"] = "depiction"
                elif packshot_declined:
                    report["composite_skipped"] = "declined"
                else:
                    report["composite_skipped"] = "no_packshot"
                if skip_composite:
                    logger.info(
                        "brief %s: kept the layout — the only packshot available is a "
                        "depiction, not a photograph",
                        brief_id,
                    )
                visual.error = _nothing_composited_note(
                    had_depiction=skip_composite, asked_for=packshot_declined
                )

            visual.quality_report = report
            visual.progress = None
            visual.status = "composed"
        except Exception as exc:  # noqa: BLE001 — surfaced on the row for the UI
            logger.exception("stage 7/8 failed for brief %s (%s)", brief_id, output_format)
            visual.progress = None
            visual.status = "failed"
            visual.error = str(exc)

        session.add(visual)
        await session.commit()

        # Only once the row is committed against the new files, and only what this render
        # actually replaced. A failed attempt leaves the previous artwork on the row, and
        # that is still the deliverable — deleting its files would turn a failed re-render
        # into a lost campaign. The same id under both fields is the not-composited case,
        # which the set already folds into one.
        if visual.status == "composed":
            for asset_id in superseded - {
                visual.scene_image_asset_id,
                visual.final_image_asset_id,
            }:
                storage.delete(asset_id)

        return visual.status


async def _match_row(session, brief_id: str) -> GeneratedVisual | None:
    """Any visual for this brief — they all carry the same stage-6 match."""
    return (
        await session.execute(
            select(GeneratedVisual)
            .where(GeneratedVisual.brief_id == brief_id)
            .order_by(GeneratedVisual.created_at)
        )
    ).scalars().first()


def _wanted_formats(requested: list[str] | None, brief_format: str | None) -> list[str]:
    """Which formats to render, in a stable order, with the brief's own always included.

    The brief's format is what the marketer described and what the references were ranked
    against, so it is the one asset they are certainly expecting. Asking for a story and
    getting only a story, with the square the brief actually specified silently dropped, is
    not a shorter list — it is a missing deliverable.
    """
    default = formats.canonical(brief_format) or formats.DEFAULT
    chosen = {default}
    for name in requested or []:
        canonical = formats.canonical(name)
        if canonical:
            chosen.add(canonical)
    return [ratio for ratio in formats.SPECS if ratio in chosen]


async def _visuals_for(
    session, brief_id: str, wanted: list[str], match: GeneratedVisual
) -> dict[str, GeneratedVisual]:
    """One row per requested format, reusing what is already there.

    Recomposing a format overwrites its own row rather than adding a second one, so the
    gallery does not fill up with every attempt anyone ever made at the same asset.
    """
    existing = (
        await session.execute(
            select(GeneratedVisual).where(GeneratedVisual.brief_id == brief_id)
        )
    ).scalars().all()
    by_format = {visual.format: visual for visual in existing}

    visuals: dict[str, GeneratedVisual] = {}
    for output_format in wanted:
        visual = by_format.get(output_format)
        if visual is None and output_format == (match.format or wanted[0]):
            # The row stage 6 wrote, before formats were tracked or asked for.
            visual = by_format.get(None)
        if visual is None:
            visual = GeneratedVisual(brief_id=brief_id)
            session.add(visual)
        visual.format = output_format
        # Every row carries the same match: it is the brief's, not the frame's.
        visual.matched_reference_ids = list(match.matched_reference_ids)
        visual.match_provenance = dict(match.match_provenance)
        visual.match_scores = dict(match.match_scores)
        visuals[output_format] = visual

    await session.commit()
    for visual in visuals.values():
        await session.refresh(visual)
    return visuals


# What the composite reviewer calls the one packshot defect that is worth acting on: a
# cut-out that kept part of the backdrop it was shot against.
_MATTE_WORDS = (
    "matte",
    "halo",
    "fringe",
    "seam",
    "outline",
    "unmasked",
    "unblended",
    "extraction",
    "white background",
    "background remnant",
    "cutout",
    "cut-out",
)


def _is_matte_defect(issues: list[str]) -> bool:
    return any(word in issue.lower() for issue in issues for word in _MATTE_WORDS)


async def _recut_and_recomposite(
    brief_id: str,
    scene_bytes: bytes,
    packshot: "_Packshot",
    anchor: AnchorSchema,
    previous: object,
    step: Callable[..., Awaitable[None]],
) -> tuple[bytes, object] | None:
    """Key the packshot again from scratch and composite once more.

    Worth exactly one retry, and only for this defect. A stored packshot already carries an
    alpha channel, so `prepare_packshot` trusts it and never re-keys — which is right when
    the channel is good and is precisely the trap when it is not, because the backdrop the
    keying missed then survives every regeneration of the visual. Forcing the key sends it
    back through the reclaim pass instead.

    Returns the better of the two composites, or None when the retry could not be made.
    """
    try:
        await step("preflight", "re-keying the packshot")
        # Not rebound onto `packshot`: that name holds the `_Packshot` record this function
        # was given, and the keyed bytes are a different kind of thing under the same word.
        recut = await asyncio.to_thread(
            cutout.cut_out, storage.get(packshot.asset_id), 1.0, True
        )
        retry_bytes = await asyncio.to_thread(
            compositing.composite_packshot, scene_bytes, recut, anchor
        )
        if settings.enable_image_touchup:
            retry_bytes = await gemini_image.touch_up(retry_bytes)
        retry_qc = await gemini_vision.verify_visual_quality(retry_bytes)
    except Exception as exc:  # noqa: BLE001 — the first composite is still a deliverable
        logger.warning("packshot re-key failed for brief %s: %s", brief_id, exc)
        return None

    logger.info(
        "brief %s re-keyed packshot: score %s -> %s",
        brief_id, getattr(previous, "score", None), retry_qc.score,
    )
    # A fresh check is a fresh judgement and can come back worse; keep the better one.
    if retry_qc.score <= getattr(previous, "score", 0):
        return None
    return retry_bytes, retry_qc


async def _render_scene(
    prompt: str,
    references: list[tuple[bytes, str]],
    logo: tuple[bytes, str] | None,
    format_hint: str | None,
    deck: CopyDeckSchema,
    slot: AnchorSchema | None,
    on_attempt: Callable[[int], Awaitable[None]] | None = None,
    offer_slot: AnchorSchema | None = None,
) -> tuple[bytes, list[dict]]:
    """Stage 7 — render the layout, check it, and re-render against the findings.

    Checking here rather than after compositing is what makes the loop worth running: the
    two defects that actually recur — copy the model paraphrased, and a product it drew
    into the reserved area — are both visible in the bare layout, and both are fixed by
    rendering it again rather than by touching the product.

    The best attempt is kept, not the last one. A re-render is a fresh sample and can come
    back worse than what it was meant to improve on.

    "Best" ranks a clean copy deck above everything else. The whole pipeline exists so the
    words on the artwork are the words that were approved, and a single score cannot hold
    that: a render whose headline read DIN FIECECARE instead of DIN FIECARE scored above a
    correctly spelled one on the strength of its background, and shipped the misprint.

    The attempt that was kept carries `kept: True`. Stage 8 has to know what the reviewer
    said about the frame it is about to paste a product into, and that is the verdict on the
    kept render, not on the last one attempted.

    Attempts are reviewed at the resolution they were rendered at and only the winner is
    scaled down to the delivered size. The reviewer's whole job here is to read type — a
    comma below a Ț, a tick that has drifted between two words — and at 1200px those marks
    are two pixels tall. Reviewing the delivered crop had it reporting diacritics missing
    from words that had them while missing a headline that really did read TĂRĂ for ȚARĂ,
    and because the ranking below counts what it reports, a miscount keeps the wrong frame.
    """
    attempts: list[dict] = []
    best: tuple[tuple[int, int], bytes, int] | None = None
    feedback = ""
    budget = max(1, settings.scene_max_attempts)

    for attempt in range(1, budget + 1):
        if on_attempt is not None:
            await on_attempt(attempt)
        scene_bytes = await gemini_image.generate_scene(
            prompt=prompt + feedback,
            reference_images=references,
            logo_image=logo,
            format_hint=format_hint,
            deliver=False,
        )

        if not settings.gemini_enabled:
            return scene_bytes, [{"attempt": attempt, "checked": False, "kept": True}]

        qc = await gemini_vision.verify_scene(
            scene_bytes, deck, slot, offer_slot=offer_slot
        )
        attempts.append({
            "attempt": attempt,
            "passed": qc.passed,
            "score": qc.score,
            "issues": qc.issues,
            "copy_defects": qc.copy_defects,
            "reserved_area_occupied": qc.reserved_area_occupied,
        })
        logger.info(
            "scene attempt %s: passed=%s score=%s copy_defects=%s issues=%s",
            attempt, qc.passed, qc.score, len(qc.copy_defects), qc.issues,
        )

        rank = (-len(qc.copy_defects), qc.score)
        if best is None or rank > best[0]:
            best = (rank, scene_bytes, len(attempts) - 1)
        if qc.passed or (not qc.copy_defects and qc.score >= SCENE_ACCEPT_SCORE):
            attempts[-1]["accepted"] = True
            attempts[-1]["kept"] = True
            return scene_bytes, attempts

        feedback = (
            "\n\n=== CORRECTIONS TO THE PREVIOUS ATTEMPT ===\n"
            "A review of your last render found these defects. Fix every one of them; "
            "keep everything else as specified above.\n"
            + "\n".join(f"- {issue}" for issue in qc.issues)
            + (f"\n{qc.improvement_feedback}" if qc.improvement_feedback else "")
        )

    if best is None:
        return scene_bytes, attempts
    attempts[best[2]]["kept"] = True
    return best[1], attempts


async def _worth_compositing(product) -> bool:
    """Whether pasting this packshot into the layout improves it.

    A photograph always earns it, occupied slot or not: it is the product's own pixels,
    which is what compositing is for, and where the layout drew something of its own the
    real product covers it.

    A depiction has to answer for itself, and the answer is the same question rung 3 asks
    before generating one — is this product known by its pack or by its contents? A
    generated punnet of redcurrants is recognisably redcurrants and is worth more than an
    empty rectangle. A generated Ariel bottle is a blank blue jug, because the generator is
    forbidden from printing lettering it would only garble, and that is not a stand-in for
    the product: it is a finished-looking advertisement for something that does not exist,
    which goes to sign-off looking done. An empty slot is visibly unfinished and somebody
    fills it. The same reasoning `_resolve_product` applies to the wrong product applies
    here to no product at all.

    Asking again at this point rather than trusting the sourcing decision is what makes the
    rule hold for a packshot that did not come from this run — one already on the product
    row from an earlier brief, sourced before the question was being asked at all.
    """
    if product is None:
        return False
    if product.packshot_is_photograph:
        return True
    return not await packshot_sourcing.is_identified_by_packaging(product.name)


#: Said to whoever opens a visual whose product was drawn rather than photographed. It is
#: the one thing they have to act on, and it is the same act either way — so it is written
#: once and the reason for it is prefixed.
_RENDERED_PRODUCT_WARNING = (
    "The product in this visual was rendered by the image model, not photographed. Check "
    "the pack, the labelling and the quantity against the real product before release."
)

#: What the compose request sends when the marketer has chosen to render the product rather
#: than composite one. Shared with `api.routes_briefs`, which validates against it, and with
#: the workspace's "Pure AI Hero Visual Staging" toggle.
NO_PACKSHOT = "__none__"


def _nothing_composited_note(*, had_depiction: bool, asked_for: bool) -> str:
    """What to tell whoever opens a visual that no packshot was pasted into.

    There is no empty rectangle to report any more. When the pipeline knows it has no
    photograph it asks the layout for the product instead of holding a space open, so the
    visual comes back complete and the thing worth saying is not that something is missing
    — it is that what is there has not been checked against the real pack by anyone.

    `asked_for` is the case this got wrong. Choosing "Pure AI Hero Visual Staging" sends
    `product_id="__none__"`, which skips the sourcing cascade entirely — and the visual then
    came back flagged "No photograph of this product could be found", which is not true and not
    actionable: nothing was looked for, because the marketer asked for it not to be. The
    warning that follows is the same one either way, and it is the part that matters; what
    changes is whether the marketer is being told about a miss or reminded of their own choice.
    """
    if asked_for:
        return (
            "Rendered without a packshot, as this composition asked for. "
            f"{_RENDERED_PRODUCT_WARNING}"
        )
    if had_depiction:
        return (
            "No photograph of this product could be found, and the generated stand-in that "
            f"was found is not one, so it was not used. {_RENDERED_PRODUCT_WARNING}"
        )
    return f"No photograph of this product could be found. {_RENDERED_PRODUCT_WARNING}"


async def _source_missing_product(session, brand_id: str, extraction) -> Product | None:
    """No packshot on file for what the brief names — go and find one.

    Runs the cascade in `services.packshot_sourcing`. A photograph is registered against the
    brand so the next brief for the product resolves straight away, with its provenance on
    the row: what the app found is not automatically as good as what the brand supplies, and
    only the caller reading `packshot_source` can tell the difference.

    A depiction is not registered. It is used for this composition and then forgotten, which
    is the only honest thing to do with it: a Product row is the app's record of what a
    product looks like, and a row saying an Ariel bottle looks like a blank blue jug is
    wrong in a way that outlasts the brief it was invented for. Worse, it wins. Every later
    brief naming that product resolves to the stored row, so the fabrication shadows the
    cascade and the real photograph is never looked for again — including the week the
    retailer's own feed finally carries it. Re-sourcing costs one render on a repeat compose
    and only ever after both rungs that return real photographs have missed.
    """
    for name in extraction.products or []:
        if not name.strip():
            continue
        sourced = await packshot_sourcing.source_packshot(name)
        if sourced is None:
            continue

        note = sourced.note
        quality = await asyncio.to_thread(cutout.inspect, sourced.image_bytes)
        if quality:
            note = f"{note} {quality}"

        product = Product(
            brand_id=brand_id,
            name=sourced.matched_name or name,
            packshot_asset_id=storage.put(sourced.image_bytes, "image/png"),
            packshot_note=note,
            packshot_source=sourced.source,
            packshot_origin=sourced.origin_url,
            packshot_is_photograph=sourced.is_photograph,
            promotion=sourced.promotion or {},
        )
        if sourced.is_photograph:
            session.add(product)
            await session.commit()
            await session.refresh(product)
        else:
            logger.info(
                "not registering a depiction of %r as a product — it would shadow the "
                "search for the real packshot on every later brief",
                name,
            )
        logger.info(
            "sourced packshot for %r from %s (photograph=%s)",
            name, sourced.source, sourced.is_photograph,
        )
        return product
    return None


async def _current_promotion(product) -> dict | None:
    """The retailer's figures for this product, or None if nobody can vouch for them today.

    Two things are going on. The stored promotion is re-read from the feed first, because a
    Product row outlives the week its price was true for and a brief re-run next Tuesday
    must not typeset last Tuesday's number. And the lookup runs for *every* product, not
    only ones the app sourced itself — a packshot someone uploaded by hand is just as
    likely to be in this week's promotion, and the feed cache makes asking nearly free.

    When the refresh misses and the stored window has closed, this returns None and the
    copy deck writes no price. That is the right failure: an empty price lockup is a
    visible gap someone fixes before sign-off, a stale price is a wrong number typeset at
    full confidence and shipped.
    """
    if product is None:
        return None

    try:
        fresh = await packshot_sourcing.promotion_for(product.name)
    except Exception:  # noqa: BLE001 — no price is a worse visual, not a failed brief
        logger.exception("promotion refresh failed for %r", product.name)
        fresh = None
    if fresh:
        return fresh

    stored = product.promotion or None
    if packshot_sourcing.promotion_is_current(stored):
        return stored
    if stored:
        logger.info("stored promotion for %r has expired — writing no price", product.name)
    return None


async def _resolve_product(
    session, brand_id: str, extraction, product_id: str | None
) -> Product | None:
    """Explicit product wins; otherwise match the brief's product names by name.

    Returns None when nothing matches, and that is the whole point. There is no sensible
    default: a brief for Iberian pork with no pork packshot on file used to fall back to
    whatever product the brand happened to have first, which composites a bag of potatoes into
    a charcuterie ad and reports success. An empty product region is obviously unfinished; the
    wrong product photographed at full fidelity is not.

    Matched in two passes, and the second one is where a wrong product shipped. A brief for
    `Bere fără alcool Carlsberg 4x0.5L` had no beer on the brand, so no name contained another
    and pass 1 missed. Pass 2 then tried the brief's words one at a time looking for one that
    picked out a single product, and `fără` picked out `Ceafă de porc iberic fără os feliată
    Wau` — the only stored name containing it. A pork tray was composited into a beer advert,
    and the pre-flight check reported it as a meat tray floating over the barrel and shipped it
    anyway, because stage 9 is a report and not a gate.

    Uniqueness is not identity. `fără` is a preposition — the beer has no alcohol, the pork has
    no bone — and it identifies neither. Nor could the `len(word) > 3` guard have caught it:
    Romanian function words are longer than three letters (fără, pentru, produs, calitatea), and
    the same brief set produces `I` from a quality grade and `5kg` from a pack size, each of
    which also picks out exactly one row.

    So pass 2 asks a narrower question: does the brief's HEAD NOUN name one of these products.
    Romanian retail names lead with the product and qualify it afterwards — bere fără alcool,
    cartofi noi românești, ceafă de porc iberic — which is the same fact `match_category_context`
    reads a category off. `packshot_sourcing.normalise` folds the diacritics and drops the
    function words, so the head noun is simply its first token.

    Scoring the whole name was the other candidate and it cannot work here. `name_score` is
    built for the promotions feed, where thousands of near-identical rows mean coverage is what
    discriminates; against a brand's own handful of unrelated products it ranks these backwards.
    Measured on the four rows that produced the bad artwork, the matches that must be rejected
    score 0.41 to 0.46 — `Pui fără os` against the pork, `Roșii românești` against the
    redcurrants — while the two that must be accepted, `cartofi albi, sac` and `Nutella promo
    next week`, both score 0.31. No threshold separates that. The head noun separates all six.

    A head noun matching several products still identifies none, which is deliberate and
    unchanged: `românești` is in both the potatoes and the redcurrants, and choosing between them
    on it is a coin toss dressed up as a decision.

    Missing a match is the cheap failure and is preferred here. It costs the sourcing cascade a
    run, which usually returns the retailer's own packshot for the product actually named —
    better than this table's nearest neighbour. A wrong match costs a finished advert for
    something the brief never mentioned.
    """
    if product_id == NO_PACKSHOT:
        return None
    if product_id:
        return await session.get(Product, product_id)

    products = (
        await session.execute(select(Product).where(Product.brand_id == brand_id))
    ).scalars().all()
    if not products:
        return None

    names = [(product, product.name.lower()) for product in products]

    for name in extraction.products or []:
        needle = name.strip().lower()
        if not needle:
            continue
        for product, pname in names:
            if needle in pname or pname in needle:
                logger.info("brief product %r resolved to %r by name", name, product.name)
                return product

    # Failing that, the brief's head noun — and only the head noun. See the docstring: this is
    # where the beer brief got a pork packshot, on the word "fără".
    words = [(product, set(packshot_sourcing.normalise(product.name))) for product in products]
    for name in extraction.products or []:
        head = packshot_sourcing.normalise(name)[:1]
        if not head:
            continue
        hits = [product for product, pwords in words if head[0] in pwords]
        if len(hits) == 1:
            logger.info(
                "brief product %r resolved to %r on its head noun %r",
                name, hits[0].name, head[0],
            )
            return hits[0]
        if hits:
            logger.info(
                "head noun %r matches %s products on brand %s — identifying none of them",
                head[0], len(hits), brand_id,
            )

    logger.info(
        "no product on brand %s matches %r — going to the sourcing cascade instead",
        brand_id, extraction.products,
    )
    return None
