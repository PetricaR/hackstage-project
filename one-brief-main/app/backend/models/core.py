"""Database tables.

JSON columns are used for list/dict fields so the schema runs unchanged on SQLite (dev)
and Postgres (prod). Embeddings live in a JSON column with brute-force cosine similarity
in `services/matching.py` — see that module for the pgvector upgrade path.
"""

import uuid
from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import Column, Text
from sqlalchemy.types import JSON
from sqlmodel import Field, SQLModel


def _uuid() -> str:
    return uuid.uuid4().hex


def _now() -> datetime:
    return datetime.now(timezone.utc)


class BriefStatus(str, Enum):
    """The pipeline state machine. Each stage advances the brief one step."""

    DRAFT = "draft"
    REFINED = "refined"
    NEEDS_INPUT = "needs_input"
    READY = "ready"
    MATCHED = "matched"
    COMPOSING = "composing"
    COMPOSED = "composed"
    FAILED = "failed"


class Brand(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    name: str
    created_at: datetime = Field(default_factory=_now)


class Brief(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    brand_id: str = Field(foreign_key="brand.id", index=True)
    raw_text: str = Field(sa_column=Column(Text))
    refined_text: str | None = Field(default=None, sa_column=Column(Text))
    status: BriefStatus = Field(default=BriefStatus.DRAFT, index=True)
    error: str | None = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class BriefExtraction(SQLModel, table=True):
    """Stage 3 output. Null fields are genuinely undetermined and appear in open_questions."""

    brief_id: str = Field(foreign_key="brief.id", primary_key=True)
    objective: str | None = None
    offer_mechanic: str | None = None
    products: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    audience: str | None = None
    tone: str | None = None
    mandatory_elements: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    format: str | None = None
    channel: str | None = None
    cta: str | None = None
    language: str | None = None
    open_questions: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # Answers the marketer supplies for open_questions, folded back in on re-extraction.
    answers: dict = Field(default_factory=dict, sa_column=Column(JSON))


class Product(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    brand_id: str = Field(foreign_key="brand.id", index=True)
    name: str = Field(index=True)
    packshot_asset_id: str
    # What keying the packshot revealed about it — set at upload, so a packshot that will
    # composite badly is flagged when it arrives rather than discovered in the artwork.
    packshot_note: str | None = None
    # Where the packshot came from when the app sourced it itself: the retailer's own
    # promotions feed, the open web, or a model. Kept on the row rather than discarded
    # once the bytes are stored, because "generated" has to stay visible all the way to
    # whoever signs the artwork off.
    packshot_source: str | None = None
    packshot_origin: str | None = None
    packshot_is_photograph: bool = Field(default=True)
    # The promotions-feed row the packshot came out of: SKU, EAN, price, price before the
    # promotion, discount, validity window, members-only flag. These are the numbers the
    # copy deck is forbidden to invent and would otherwise have to be retyped into the
    # brief by hand. Stored with the day's feed they were read from, because unlike the
    # packshot they expire — nothing here may be typeset without first passing
    # `services.packshot_sourcing.promotion_is_current`.
    promotion: dict = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=_now)


class ReferenceAsset(SQLModel, table=True):
    """Stage 4 output — the structural technique behind a past visual. What may vary."""

    id: str = Field(default_factory=_uuid, primary_key=True)
    brand_id: str = Field(foreign_key="brand.id", index=True)
    image_asset_id: str
    filename: str | None = None

    layout_archetype: str | None = None
    visual_hierarchy: str | None = None
    background_treatment: str | None = None
    colour_role_distribution: str | None = None
    typographic_treatment: str | None = None
    headline_treatment: str | None = None
    product_placement: str | None = None
    discount_badge_handling: str | None = None
    price_lockup: str | None = None
    date_and_legal: str | None = None
    footer_treatment: str | None = None
    copy_density: str | None = None
    format: str | None = None
    channel: str | None = None

    embedding: list[float] = Field(default_factory=list, sa_column=Column(JSON))
    analyzed: bool = Field(default=False)
    error: str | None = None
    created_at: datetime = Field(default_factory=_now)


class BrandDNA(SQLModel, table=True):
    """Stage 5 output — brand constants. What must stay fixed across every output."""

    brand_id: str = Field(foreign_key="brand.id", primary_key=True)
    palette: str | None = None
    background_system: str | None = None
    logo_lockups: str | None = None
    logo_usage: str | None = None
    clear_space: str | None = None
    type_system: str | None = None
    headline_system: str | None = None
    price_lockup_rules: str | None = None
    loyalty_badge: str | None = None
    mandatory_footer: str | None = None
    recurring_visual_devices: str | None = None
    tone_of_voice: str | None = None
    language: str | None = None
    logo_asset_id: str | None = None
    version: int = Field(default=1)
    source_asset_count: int = Field(default=0)
    # True when a human has locked these values, so extraction must not overwrite them.
    locked: bool = Field(default=False)
    updated_at: datetime = Field(default_factory=_now)


class GeneratedVisual(SQLModel, table=True):
    """Stages 6-8 output."""

    id: str = Field(default_factory=_uuid, primary_key=True)
    brief_id: str = Field(foreign_key="brief.id", index=True)
    # Which output format this row is the visual for. One brief produces one row per format
    # asked of it — the same campaign as a square, a story and a site hero — because a story
    # is not a crop of a square: the headline breaks differently, the offer block sits
    # somewhere else and the product needs a different share of the frame. Null on rows
    # written before formats were tracked; those are the brief's own format.
    format: str | None = Field(default=None, index=True)
    matched_reference_ids: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # element -> {"reference_id": ..., "value": ...}: which asset supplied each structural
    # decision, so the UI can show the marketer where every choice came from.
    match_provenance: dict = Field(default_factory=dict, sa_column=Column(JSON))
    match_scores: dict = Field(default_factory=dict, sa_column=Column(JSON))
    # Stage 6a — what the visual is about: the occasion, the insight, the hook. Kept so
    # the idea can be reviewed and rejected on its own, before anyone argues about type.
    concept: dict | None = Field(default=None, sa_column=Column(JSON))
    # Stage 6b — the exact strings typeset onto the artwork, decided before it is rendered
    # so the copy is reviewable independently of the image it ends up on.
    copy_deck: dict | None = Field(default=None, sa_column=Column(JSON))
    scene_image_asset_id: str | None = None
    product_anchor_bbox: dict | None = Field(default=None, sa_column=Column(JSON))
    final_image_asset_id: str | None = None
    composition_prompt: str | None = Field(default=None, sa_column=Column(Text))
    # What the pre-flight checks found, per attempt, for the UI and for debugging a
    # visual that came out wrong.
    quality_report: dict | None = Field(default=None, sa_column=Column(JSON))
    # Where composition has got to: {"step", "label", "index", "total"}. Stages 6a-9 are one
    # background job taking most of a minute against real models, so without this the UI can
    # only show an indeterminate spinner and guess at how long is left.
    progress: dict | None = Field(default=None, sa_column=Column(JSON))
    status: str = Field(default="pending")
    error: str | None = None
    created_at: datetime = Field(default_factory=_now)
