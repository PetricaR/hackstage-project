"""Request/response bodies for the HTTP API."""

from datetime import date
from typing import Any

from pydantic import BaseModel, Field, field_validator

from models.core import BriefStatus


class BrandCreate(BaseModel):
    name: str


class BrandRead(BaseModel):
    id: str
    name: str


class BriefCreate(BaseModel):
    brand_id: str
    raw_text: str = Field(min_length=1)


class DraftEnhanceRequest(BaseModel):
    raw_text: str = Field(min_length=1)
    brand_id: str | None = None
    product_id: str | None = None
    selected_products: list[dict[str, Any]] | None = None


class DraftEnhanceResponse(BaseModel):
    enhanced_text: str


class ExtractionRead(BaseModel):
    objective: str | None
    offer_mechanic: str | None
    products: list[str]
    audience: str | None
    tone: str | None
    mandatory_elements: list[str]
    format: str | None
    channel: str | None
    cta: str | None
    language: str | None
    open_questions: list[str]
    answers: dict


class BriefRead(BaseModel):
    id: str
    brand_id: str
    raw_text: str
    refined_text: str | None
    status: BriefStatus
    error: str | None
    extraction: ExtractionRead | None = None


class AnswerQuestions(BaseModel):
    """Marketer's answers to the open questions raised in stage 3, keyed by question text."""

    answers: dict[str, str]


class ReferenceAssetRead(BaseModel):
    id: str
    brand_id: str
    image_asset_id: str
    filename: str | None
    layout_archetype: str | None
    visual_hierarchy: str | None
    background_treatment: str | None
    colour_role_distribution: str | None
    typographic_treatment: str | None
    headline_treatment: str | None
    product_placement: str | None
    discount_badge_handling: str | None
    price_lockup: str | None
    date_and_legal: str | None
    footer_treatment: str | None
    copy_density: str | None
    format: str | None
    channel: str | None
    analyzed: bool
    error: str | None


class BrandDNARead(BaseModel):
    brand_id: str
    palette: str | None
    background_system: str | None
    logo_lockups: str | None
    logo_usage: str | None
    clear_space: str | None
    type_system: str | None
    headline_system: str | None
    price_lockup_rules: str | None
    loyalty_badge: str | None
    mandatory_footer: str | None
    recurring_visual_devices: str | None
    tone_of_voice: str | None
    language: str | None
    logo_asset_id: str | None
    version: int
    source_asset_count: int
    locked: bool


class BrandDNAWrite(BaseModel):
    """Manually set Brand DNA.

    Brand teams need to correct or lock these constants rather than trusting extraction —
    getting the palette or the logo rule wrong is reproduced into every generated visual.
    Only the fields supplied are changed.
    """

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
    locked: bool | None = Field(
        default=None,
        description="When true, background extraction stops overwriting these values.",
    )


class ReferenceTechniqueWrite(BaseModel):
    """Manually set or correct a reference asset's extracted technique."""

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


class ProductSourceRequest(BaseModel):
    """Ask the app to find a product's packshot instead of uploading one."""

    brand_id: str
    name: str
    promo_date: date | None = Field(
        default=None,
        description="Which day's promotions feed to search. Defaults to today.",
    )


class ProductRead(BaseModel):
    id: str
    brand_id: str
    name: str
    packshot_asset_id: str
    packshot_note: str | None = None
    packshot_source: str | None = None
    packshot_origin: str | None = None
    packshot_is_photograph: bool = True
    # The retailer's own figures for this product, when it came from the promotions feed.
    # Empty for an uploaded packshot. May be out of date — see `promotion_is_current`.
    promotion: dict = Field(default_factory=dict)

    @field_validator("promotion", mode="before")
    @classmethod
    def _absent_promotion_is_an_empty_one(cls, value):
        """Rows written before the column existed carry NULL, which is not a missing field
        as far as pydantic is concerned. No promotion and an empty one are the same thing."""
        return value or {}


class MatchRead(BaseModel):
    reference_id: str
    score: float
    contributes: list[str]
    image_asset_id: str
    layout_archetype: str | None


class GeneratedVisualRead(BaseModel):
    id: str
    brief_id: str
    # Which output format this visual is. One brief produces one of these per format asked
    # of it. Null only on rows written before formats were tracked.
    format: str | None = None
    matched_reference_ids: list[str]
    match_provenance: dict
    # Needed to rebuild the ranked match list when a past brief is reopened, rather than
    # re-running the matching engine just to redraw what it already decided.
    match_scores: dict = Field(default_factory=dict)
    concept: dict | None = None
    copy_deck: dict | None = None
    scene_image_asset_id: str | None
    product_anchor_bbox: dict | None
    final_image_asset_id: str | None
    composition_prompt: str | None
    quality_report: dict | None = None
    # Which step of composition is running — see GeneratedVisual.progress.
    progress: dict | None = None
    status: str
    error: str | None


class ComposeRequest(BaseModel):
    formats: list[str] | None = Field(
        default=None,
        description=(
            "Output formats to render, as ratios or placement names — '1:1', '9:16', "
            "'hero desktop'. Each is rendered, reviewed and composited on its own, because "
            "a story is not a crop of a square. The brief's own format is always included "
            "whether or not it is listed. Defaults to the brief's format alone."
        ),
    )
    product_id: str | None = Field(
        default=None,
        description=(
            "Packshot to composite. Defaults to the first product matching the brief. Send "
            "'__none__' to composite nothing and have the layout render the product itself — "
            "the sourcing cascade is then not run at all, and the finished visual is flagged "
            "as a rendering rather than as a failed search."
        ),
    )
    primary_reference_id: str | None = Field(
        default=None,
        description=(
            "Reference asset to build from. Every selected element it can supply is taken "
            "from it; the ranked matches fill the rest. Defaults to the ranking's own choice."
        ),
    )
    elements: list[str] | None = Field(
        default=None,
        description=(
            "Which structural elements to inherit from the references. Anything left out is "
            "invented fresh for this campaign. Defaults to `matching.DEFAULT_ELEMENTS`."
        ),
    )
