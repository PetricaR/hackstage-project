"""Pydantic schemas handed to Gemini as `response_schema` for structured output.

These are separate from the SQLModel tables on purpose: the model returns exactly these
shapes, and the service layer maps them onto persistence.

The technique/DNA field sets are deliberately fine-grained. Retail promo creative carries
several distinct devices — a dual price lockup, a loyalty badge, a validity date, a
persistent app footer — and collapsing them into one "typography" or "layout" field loses
exactly the detail the composition stage needs to rebuild them.
"""

from pydantic import BaseModel, Field


class BriefExtractionSchema(BaseModel):
    """Stage 3. Every field is optional — an undetermined field must be null AND raise a
    question, never be invented."""

    objective: str | None = None
    offer_mechanic: str | None = None
    products: list[str] = Field(default_factory=list)
    audience: str | None = None
    tone: str | None = None
    mandatory_elements: list[str] = Field(default_factory=list)
    format: str | None = None
    channel: str | None = None
    cta: str | None = None
    language: str | None = None
    open_questions: list[str] = Field(default_factory=list)


class ReferenceTechniqueSchema(BaseModel):
    """Stage 4 — the reusable structural technique behind a reference visual."""

    layout_archetype: str
    visual_hierarchy: str
    background_treatment: str
    colour_role_distribution: str
    typographic_treatment: str
    headline_treatment: str
    product_placement: str
    discount_badge_handling: str
    price_lockup: str
    date_and_legal: str
    footer_treatment: str
    copy_density: str
    format: str | None = None
    channel: str | None = None


class BrandDNASchema(BaseModel):
    """Stage 5 — brand constants that must hold across every output."""

    palette: str
    background_system: str
    logo_lockups: str
    logo_usage: str
    clear_space: str
    type_system: str
    headline_system: str
    price_lockup_rules: str
    loyalty_badge: str
    mandatory_footer: str
    recurring_visual_devices: str
    tone_of_voice: str
    language: str | None = None


class PackagingIdentitySchema(BaseModel):
    """Whether a product is its printed pack or its contents.

    Asked before the packshot cascade's last rung, which produces a depiction rather than a
    photograph. For a punnet of redcurrants a depiction is a picture of redcurrants and is
    recognisably the thing being sold; for Ariel Mountain Spring it is a blank white bottle,
    because the render is forbidden from printing lettering it would only garble — and an
    unbranded bottle is not that product, it is a bottle.
    """

    identified_by_packaging: bool = Field(
        description=(
            "True when a shopper recognises this product by the printing on its pack — its "
            "brand name, logo and label design. Detergent, coffee, chocolate spread, wine, "
            "stationery. False when they recognise it by the contents themselves: loose or "
            "punneted produce, meat from the counter, cheese, bakery, anything sold by "
            "weight or shown through the pack."
        )
    )
    reason: str = Field(description="One short sentence saying which it is and why.")


class CampaignConceptSchema(BaseModel):
    """Stage 6a — the idea the visual is about, decided before a word of it is written.

    Without this the pipeline produces layouts that are technically correct and creatively
    empty: the brand's headline formula demands a concrete second clause, and a model asked
    to fill it straight from a brief reaches for adjectives ("premium", "delicios",
    "răsfăț") that say nothing about the product, the shopper or the moment.
    """

    occasion: str = Field(
        default="",
        description="The concrete moment this product belongs to — a meal, a ritual, a time of week. Not a feeling.",
    )
    insight: str = Field(
        default="",
        description="What the shopper already thinks about this product or category that the offer changes.",
    )
    hook: str = Field(
        default="",
        description="The campaign idea in one sentence, in the campaign language.",
    )
    headline_direction: str = Field(
        default="",
        description="What the headline must assert: a concrete claim tied to the occasion, never an adjective.",
    )
    art_direction: str = Field(
        default="",
        description="How the product should be staged in frame — scale, prominence, the light it needs.",
    )
    avoid: str = Field(
        default="",
        description="The generic angle this brief would otherwise default to, stated so it can be rejected.",
    )


class CopyDeckSchema(BaseModel):
    """Stage 6b — every word that appears on the visual, decided before it is rendered.

    An image model asked to "write a compliant Romanian headline" produces plausible-looking
    Romanian with dropped diacritics, invented prices and legal lines that read right but say
    the wrong thing. Splitting the decision out means the text model writes the copy, under
    the brief's own numbers, and the image model only sets type it has been handed.
    """

    headline_lines: list[str] = Field(
        default_factory=list, description="1-3 headline lines, in display order"
    )
    # Carried beside the headline rather than marked up inside it. The obvious design is to
    # wrap the emphasised span in asterisks or brackets and tell the render not to draw them
    # — and a render that draws them anyway has typeset a headline with punctuation in it
    # that nobody approved, which is the exact defect class (a stray mark between two words)
    # that costs this pipeline the most re-renders. A separate field cannot be printed by
    # accident, because the string in `headline_lines` is never touched.
    headline_emphasis: str | None = Field(
        default=None,
        description=(
            "The one word or short phrase inside `headline_lines` that carries the accent "
            "colour, copied character for character from the line it appears in — e.g. '10 "
            "MINUTE'. Null when the headline is set in one weight throughout. Never a phrase "
            "that is not in the headline, and never the whole headline."
        ),
    )
    product_descriptor: str = Field(
        default="", description="Product name with pack size, e.g. 'Coacăze roșii, 125g'"
    )
    product_qualifier: str | None = Field(
        default=None, description="Origin/quality second line, e.g. 'țară de origine România, calitatea I'"
    )
    discount_figure: str | None = Field(default=None, description="e.g. '-30%'")
    price_full_label: str | None = Field(default=None, description="e.g. 'PREȚ ÎNTREG'")
    price_full_value: str | None = Field(default=None, description="e.g. '8,99 LEI'")
    price_member_label: str | None = Field(default=None, description="e.g. 'PREȚ CU AFG'")
    price_member_value: str | None = Field(default=None, description="e.g. '6,29 LEI'")
    loyalty_badge_text: str | None = Field(default=None, description="e.g. 'PREȚ REDUS CU'")
    validity_line: str | None = Field(default=None, description="e.g. '22 iulie – 28 iulie'")
    legal_line: str | None = Field(
        default=None,
        description="Lowest-price-in-30-days disclosure required by OUG 34/2022, or null if the brief gives no reference price",
    )
    unit_price_line: str | None = Field(default=None, description="e.g. '50,32 lei/kg'")
    # Off unless the brief asks for it, and deliberately so. A strip of four small captions
    # under four small icons is the single most defect-prone thing this pipeline can ask an
    # image model for — micro-type is where letterforms turn to noise, and it would be paid
    # for on every render of every brief. Gated on `mandatory_elements`, the default path is
    # exactly what it was.
    benefit_lines: list[str] = Field(
        default_factory=list,
        description=(
            "Optional benefit strip above the footer: 3-4 very short claims, each at most "
            "four words, e.g. 'Calitate superioară'. Write these ONLY when the brief's "
            "mandatory elements ask for a benefit or reassurance strip. Empty otherwise."
        ),
    )
    footer_line: str = Field(default="", description="Persistent brand footer line")
    language: str = Field(default="RO", description="Language the copy is written in")


class AnchorSchema(BaseModel):
    """Stage 7b — where the real packshot goes, in fractions of image width/height so the
    result is resolution-independent."""

    x: float = Field(default=0.0, description="left edge, fraction of width (0.0 to 1.0)")
    y: float = Field(default=0.0, description="top edge, fraction of height (0.0 to 1.0)")
    width: float = Field(default=0.5, description="fraction of width (0.0 to 1.0)")
    height: float = Field(default=0.5, description="fraction of height (0.0 to 1.0)")


class VisualQualityCheckSchema(BaseModel):
    """Stage 9 — Visual Quality verification pass to ensure zero visual bugs."""

    passed: bool = Field(default=True, description="True if visual is clean, professional and free of text or packshot artifacts")
    score: int = Field(default=10, description="Overall quality score from 1 to 10")
    
    # Technical consistency criteria scores (1-10)
    cutout_quality_score: int = Field(default=10, description="Product cut-out quality: no visible artefacts, clean edges (1-10)")
    lighting_consistency_score: int = Field(default=10, description="Lighting consistency: product and background share same lighting direction (1-10)")
    shadow_realism_score: int = Field(default=10, description="Shadow realism: soft, coherent shadow anchors product (1-10)")
    perspective_consistency_score: int = Field(default=10, description="Perspective consistency: all elements share believable viewpoint (1-10)")
    packaging_fidelity_score: int = Field(default=10, description="Packaging fidelity: packaging matches real product (1-10)")
    text_accuracy_score: int = Field(default=10, description="Text accuracy: no hallucinated text or spelling errors (1-10)")
    brand_compliance_score: int = Field(default=10, description="Brand compliance: correct logo, colours, fonts, and mandatory badges (1-10)")

    issues: list[str] = Field(default_factory=list, description="List of specific visual issues detected")
    # Reported separately from the rest because they are not comparable to the rest. A
    # softer gradient is a matter of degree; a headline reading DIN FIECECARE instead of DIN
    # FIECARE is a misprint, and no amount of anything else makes up for it. Keeping them in
    # one list let a render with a misspelling outscore a clean one and ship.
    copy_defects: list[str] = Field(
        default_factory=list,
        description=(
            "Issues from the COPY FIDELITY and PRICE LOCKUP checks only: a string that is "
            "misspelled, missing a diacritic, paraphrased, duplicated, garbled, or not in "
            "the copy deck at all — including any invented digit or price. Every one of "
            "these must also appear in `issues`."
        ),
    )
    # Reported as its own field rather than left to be read back out of `issues`, because
    # this one is not a note for a human — stage 8 decides whether to composite at all on
    # it, and a decision cannot be taken on whether a sentence happened to contain the word
    # "reserved". Only the scene check (stage 7c) sets it; the finished-composite check has
    # no reserved area left to judge and leaves it false.
    reserved_area_occupied: bool = Field(
        default=False,
        description=(
            "Scene check only. True when an object is drawn inside the reserved rectangle "
            "— a product, packaging, food, a silhouette, a placeholder shape. False when "
            "the rectangle holds only background, even if that background is faulted for "
            "its tone or texture."
        ),
    )
    improvement_feedback: str | None = Field(default=None, description="Feedback to refine prompt if retrying generation")
