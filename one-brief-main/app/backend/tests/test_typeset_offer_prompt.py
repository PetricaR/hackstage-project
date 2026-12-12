"""What the render is told about the offer block when the studio is the one printing it.

The Ariel 2+1 brief came back with two offer panels. The studio printed its block into the
rectangle it had reserved, and underneath it was a second crimson panel the image model had
drawn — carrying another campaign's -44%, another campaign's July dates, a second Act For
Good badge, and a second footer line overprinted on the first. Three renders, all three
reviewed and faulted for it, all three the same.

The instruction not to draw the block was there. So was the instruction to draw it, four
times over and in far more detail:

  * section 2 gave the brand's price lockup rules and its loyalty badge, to reproduce;
  * section 3 gave the reference's discount badge handling, price lockup, dates and footer,
    down to the figures printed on them;
  * the paragraph under section 3 listed the offer panel, the price lockup, the discount
    figure, the loyalty badge, the legal setting and the footer as things to reproduce
    exactly;
  * section 6 named the offer block, the loyalty badge and the footer band as the shapes the
    composition lays over its ground.

Against that, one paragraph in 5b. The model resolved the contradiction the way models do —
in favour of the concrete instruction it had been given four times — and the rectangle was
reserved for a block that was then printed over the top of the one it had drawn.

These tests hold the two paths apart: when the block is the model's, it is described; when
it is the studio's, it is not described anywhere in the prompt.
"""

import pytest

from schemas.ai import (
    AnchorSchema,
    CampaignConceptSchema,
    CopyDeckSchema,
    VisualQualityCheckSchema,
)
from services import formats, layout, offer_block, prompts
from services.prompts import build_composition_prompt

# The block a real format actually gets, rather than a hand-written rectangle. It used to be
# a narrow one no format has ever shipped, which meant these tests were checking the prompt's
# arithmetic against a shape the prompt is never handed.
OFFER_SLOT = offer_block.anchor("4:5")

DECK = CopyDeckSchema(
    headline_lines=["CUMPERI 2 ARIEL", "ȘI AI 60 DE SPĂLĂRI"],
    product_descriptor="Detergent lichid Ariel Mountain Spring, 1,1 L",
    discount_figure="2+1 GRATIS",
    price_full_label="PREȚ ÎNTREG",
    price_full_value="104,97 LEI",
    price_member_label="PREȚ CU AFG",
    price_member_value="69,98 LEI",
    loyalty_badge_text="PREȚ REDUS CU",
    validity_line="22 iulie – 4 august 2026",
    unit_price_line="21,21 lei/L",
    footer_line="Descoperă toate ofertele din aplicația Carrefour",
)

#: Read off the Carrefour redcurrant reference by stage 4 — the actual values that came back
#: on the Ariel render, figures and all.
PROVENANCE = {
    "layout_archetype": {
        "reference_id": "ref",
        "value": (
            "Square stack: symbol logo top-left; 2-line rotated headline across the upper "
            "third; product cut-out centred at mid-frame; full-width rounded crimson offer "
            "panel across the lower 35%; single footer line centred at the base"
        ),
    },
    "colour_role_distribution": {
        "reference_id": "ref",
        "value": "~62% navy gradient ground, ~24% crimson offer panel, ~9% white type",
    },
    "typographic_treatment": {
        "reference_id": "ref",
        "value": "Heavy condensed grotesque throughout; headline and discount in italic caps",
    },
    "discount_badge_handling": {
        "reference_id": "ref",
        "value": (
            "'-44%' in oversized white italic condensed caps with a superscript percent "
            "sign, at the left end of the offer panel. Separate yellow rounded-square "
            "loyalty badge at the right end"
        ),
    },
    "price_lockup": {
        "reference_id": "ref",
        "value": (
            "Two prices stacked at the panel's centre-right: full price labelled 'PREȚ "
            "ÎNTREG' above, members' price labelled 'PREȚ CU AFG' below"
        ),
    },
    "date_and_legal": {
        "reference_id": "ref",
        "value": (
            "Validity range '08 iulie – 14 iulie' in small white text at the top-right of "
            "the offer panel; origin and quality line 'țară de origine România, calitatea I'"
        ),
    },
    "footer_treatment": {
        "reference_id": "ref",
        "value": "Single small white app-promotion line centred on the base of the frame",
    },
}


class DNA:
    palette = "Ground navy #061E5A; offer panel crimson #881427"
    background_system = "Radial blue gradient on every asset"
    logo_lockups = "Symbol-only mark top-left on square formats"
    logo_usage = "Reversed white, top of frame"
    clear_space = "Frame margin ~4% of the shorter edge"
    type_system = "Heavy condensed grotesque italic caps for headlines"
    headline_system = "All caps, italic, rotated 4-5° counter-clockwise"
    price_lockup_rules = (
        "Always show both prices: 'PREȚ ÎNTREG' above 'PREȚ CU AFG', separated by a thin "
        "vertical white rule"
    )
    loyalty_badge = (
        "Yellow #FDDE00 rounded square reading 'PREȚ REDUS CU' above the Act For Good "
        "roundel; always at the right-hand end of the offer panel"
    )
    recurring_visual_devices = "Large-radius rounded crimson offer panel"
    language = "Romanian"


class Extraction:
    objective = "Drive sales for Ariel through the 2+1 promotion"
    offer_mechanic = "2+1 gratis cu card Act For Good"
    audience = "Gospodării cu 2+ persoane"
    tone = "Practic și direct"
    channel = "Social Media"
    products = ["Detergent lichid Ariel Mountain Spring 1,1 L"]
    mandatory_elements = ["Logo Carrefour", "Badge Act For Good"]
    format = "4:5"
    language = "Romanian"


def prompt(offer_slot):
    return build_composition_prompt(
        Extraction(),
        DNA(),
        PROVENANCE,
        DECK,
        None,
        CampaignConceptSchema(hook="stoc de detergent"),
        None,
        offer_slot,
    )


# --- what the studio owns is not described to the model ---------------------------------


@pytest.mark.parametrize("element", offer_block.TECHNIQUE_ELEMENTS)
def test_the_references_description_of_the_block_is_withheld(element):
    """These four elements ARE the offer block. Handed over while the studio is printing it,
    they are a specification for the panel that gets printed over."""
    text = prompt(OFFER_SLOT)

    assert PROVENANCE[element]["value"] not in text
    assert element.replace("_", " ").title() not in text


@pytest.mark.parametrize("field", offer_block.DNA_FIELDS)
def test_the_brands_own_rules_for_the_block_are_withheld_too(field):
    text = prompt(OFFER_SLOT)

    assert getattr(DNA, field) not in text


@pytest.mark.parametrize(
    "figure",
    [
        "-44%",  # the redcurrant campaign's discount, rendered onto an Ariel visual
        "08 iulie – 14 iulie",  # and its validity window
        "țară de origine România, calitatea I",  # and a claim nobody made about detergent
    ],
)
def test_another_campaigns_figures_never_reach_the_render(figure):
    """The worst of it. These are literal strings off a different product's artwork, handed
    to the model as instructions, and it set them — a price and a date on finished Carrefour
    creative that no one in the chain ever wrote for this product."""
    assert figure not in prompt(OFFER_SLOT)


def test_the_frame_the_block_sits_in_is_still_described():
    """Withholding the block must not cost the layout its structure. The archetype, the
    colour roles and the type system are about the whole frame and stay."""
    text = prompt(OFFER_SLOT)

    assert PROVENANCE["layout_archetype"]["value"] in text
    assert PROVENANCE["colour_role_distribution"]["value"] in text
    assert PROVENANCE["typographic_treatment"]["value"] in text
    assert DNA.headline_system in text
    assert DNA.palette in text


def test_the_panel_the_archetype_still_mentions_is_named_as_someone_elses_work():
    """The archetype is one sentence about the whole frame and cannot be cut in half, so it
    still says 'crimson offer panel across the lower 35%'. What stops that being read as a
    thing to draw is being told whose it is."""
    text = prompt(OFFER_SLOT)

    assert "NOT telling you to draw them" in text
    assert "Section 5b is the instruction that governs them" in text


def test_the_ground_carries_no_offer_furniture_at_all():
    """Section 6 used to name the offer block, the loyalty badge and the footer band as the
    shapes the composition lays over its ground — which is an instruction to draw all
    three, in the middle of the paragraph forbidding every other container."""
    text = prompt(OFFER_SLOT)

    assert "The offer block and the footer are printed onto this artwork afterwards" in text
    assert "shapes laid over it are the ones section 3 names" not in text


def test_the_reproduce_exactly_list_no_longer_names_the_block():
    text = prompt(OFFER_SLOT)

    assert "the logo and its placement, the palette, and the type system" in text
    assert "the price lockup, the discount figure, the loyalty badge" not in text


# --- the block's rectangle is not the product's to stand in -----------------------------


def test_the_product_is_given_the_room_the_canvas_actually_has():
    """Told it stood in `reserved_slot`, the render ignored it — the slot is a landscape box
    sized for a packshot the compositor *scales* to fit, and a group of three bottles
    composed to fill its width is half as tall again as the box.

    So the room is described as what the canvas actually leaves: everything above the block,
    plus the column beside it. Measured off the fourth render, 7,500 pixels of product were
    already standing correctly in that column, which no instruction had ever mentioned.
    """
    text = prompt(OFFER_SLOT)

    assert "the full width of the canvas above y 72%" in text
    # And it is told there is nothing beside the block, in those words. Falling silent is
    # what left the renders using a side column the block no longer leaves them.
    assert "there is no column of canvas beside it" in text
    assert "is the hero of the frame" in text


def test_the_pack_may_run_behind_the_block_but_its_face_may_not():
    """Five renders established that the constraint was wrong, not the render.

    The block is printed in front and is opaque, so a pack running down behind it is partly
    hidden by it — which is exactly what this brand's reference does: product cut-out
    centred at mid-frame, crimson panel across the lower 35%. Demanding strict separation
    left the product 30% of a 4:5 frame's height to be the hero in, and the renders refused
    it five times out of five while the reviewer failed them for refusing.

    What replaces it is a rule about which part of the pack survives the printing, not about
    where the pack ends.
    """
    text = prompt(OFFER_SLOT)

    assert "The product may run down behind it and be partly covered by it" in text
    assert "sits above y 72% where the printing cannot reach it" in text
    assert "Its base, its shadow and its reflection may go behind the block freely" in text


async def test_the_reviewer_is_told_the_same_rule_as_the_renderer(monkeypatch):
    """The two disagreeing is what cost the five renders: the prompt permitted the product
    nothing below the block and the reviewer failed it for going there, so no frame either
    of them would accept could be produced at all.

    Asserted on the text the reviewer is actually handed, not on the source that builds it.
    """
    from services import gemini_vision

    seen = {}

    async def capture(image_bytes, mime_type, system_prompt, schema, user_prompt):
        seen["prompt"] = user_prompt
        return VisualQualityCheckSchema()

    # `gemini_enabled` is derived, so the two fields it reads are what get set.
    monkeypatch.setattr(gemini_vision.settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(gemini_vision.settings, "use_stub_gemini", False)
    monkeypatch.setattr(gemini_vision, "_analyze", capture)

    await gemini_vision.verify_scene(b"", DECK, None, offer_slot=OFFER_SLOT)
    text = seen["prompt"]

    # The product behind the block is not a defect...
    assert "Do not report that as a defect" in text
    assert "do not report the product's base, shadow or reflection reaching into" in text
    # ...but the pack's identifying face being covered still is...
    assert "the part of the pack a shopper identifies it by" in text
    # ...and a second offer block of the model's own invention always is.
    assert "that is a second offer block under the real one" in text


async def test_the_reviewer_still_fails_a_panel_the_layout_drew_for_itself(monkeypatch):
    """Loosening the product rule must not loosen the one that mattered. The double-panel
    render is the defect this whole area exists to prevent."""
    from services import gemini_vision

    seen = {}

    async def capture(image_bytes, mime_type, system_prompt, schema, user_prompt):
        seen["prompt"] = user_prompt
        return VisualQualityCheckSchema()

    # `gemini_enabled` is derived, so the two fields it reads are what get set.
    monkeypatch.setattr(gemini_vision.settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(gemini_vision.settings, "use_stub_gemini", False)
    monkeypatch.setattr(gemini_vision, "_analyze", capture)

    await gemini_vision.verify_scene(b"", DECK, None, offer_slot=OFFER_SLOT)

    assert (
        "Do report any panel, price, badge, placeholder or invented copy the layout has "
        "drawn for itself" in seen["prompt"]
    )


@pytest.mark.parametrize("ratio", list(formats.SPECS))
def test_every_format_gives_the_product_the_whole_width_above_the_block(ratio):
    """The block runs the full width of every frame, so the room above it is the room there
    is — and the prompt has to say the second half out loud.

    Saying only the first half is the tempting version and it is what this test exists to
    stop. The sentence this replaced offered a column of canvas beside the block; four
    renders used it; and a model told nothing about a column it used last time carries on
    using it. The denial has to be as explicit as the offer was."""
    x, y, w, h = offer_block.block_slot(ratio)
    room = layout.describe_product_room(AnchorSchema(x=x, y=y, width=w, height=h))

    assert f"above y {y:.0%}" in room
    assert "there is no column of canvas beside it" in room, f"{ratio}: side column offered"
    assert "beside the block" not in room


def test_all_three_sections_say_the_same_thing_about_the_rectangle():
    """5b, 6 and 7 each describe it, and a render follows whichever it finds most concrete —
    which is how the panel got drawn in the first place."""
    text = prompt(OFFER_SLOT)

    assert "Draw no offer furniture there and none anywhere else" in text  # 5b
    assert "in front of everything already there" in text  # 6
    assert "Keep it clear of type and of any panel or badge of your own" in text  # 7
    assert text.count(layout.describe(OFFER_SLOT).split(",")[0]) >= 3


def test_a_composited_packshot_still_reserves_its_own_rectangle_instead():
    """Only one rectangle is ever held open. With a photograph coming, section 7 names the
    product's slot and says nothing about the offer block's."""
    text = build_composition_prompt(
        Extraction(),
        DNA(),
        PROVENANCE,
        DECK,
        AnchorSchema(x=0.12, y=0.26, width=0.76, height=0.30),
        CampaignConceptSchema(hook="stoc"),
        None,
        OFFER_SLOT,
    )

    assert "Keep the reserved rectangle described in section 6 clear" in text
    assert "The product stays out of" not in text


# --- and when the block IS the model's, none of this applies ----------------------------


@pytest.mark.parametrize("element", offer_block.TECHNIQUE_ELEMENTS)
def test_the_model_drawing_the_block_is_told_how(element):
    """The withholding is conditional on the studio printing it, not a deletion. With the
    typeset block off, the model needs every one of these to build the panel itself."""
    text = prompt(None)

    assert PROVENANCE[element]["value"] in text


def test_the_model_drawing_the_block_still_gets_the_brands_rules_for_it():
    text = prompt(None)

    assert DNA.price_lockup_rules in text
    assert DNA.loyalty_badge in text
    assert "the price lockup, the discount figure, the loyalty badge" in text


# --- what the layout may draw that is not an offer ---------------------------------------


def test_the_brands_own_marks_are_allowed_but_never_carry_a_figure():
    """The blanket "no badge, no roundel, no container" rule was written to stop a second
    offer panel being drawn under the one the studio prints. Read literally it also forbids
    the quality seal and the cut diagram this product line puts on its own packaging, which
    are provenance rather than offer — so the rule is scoped to what it was aimed at, and the
    marks are permitted in the same breath they are fenced."""
    text = prompt(OFFER_SLOT)

    assert "It is not against the brand's own marks" in text
    assert "quality seal, a range mark, an origin stamp or a cut diagram" in text
    # And fenced: the moment a mark carries an offer it is an offer panel again.
    assert "They carry no price, no percentage and no date" in text
    # The old lesson survives the loosening — curved rim type is letter-shaped noise.
    assert "never curved around a rim" in text


def test_the_reserved_region_rule_keeps_every_container_it_had():
    """The loosening above is the kind of edit that quietly drops a noun. Each of these is in
    the list because a render once drew that exact thing over the reserved region."""
    text = prompt(OFFER_SLOT)
    for shape in ("panel", "card", "band", "tile", "window", "inset", "plate", "frame", "box"):
        assert shape in text, f"{shape} fell out of the container list"


# --- the headline's accent word ----------------------------------------------------------


def _emphasis(deck) -> str:
    return prompts.describe_headline_emphasis(deck)


def test_the_emphasised_phrase_is_coloured_not_added():
    """The accent word is set once, in its place in the line. The failure to design against
    is it being listed as a string of its own and therefore typeset twice."""
    deck = DECK.model_copy(
        update={"headline_lines": ["CINA TA DE MARȚI", "GATA ÎN 10 MINUTE"],
                "headline_emphasis": "10 MINUTE"}
    )
    text = _emphasis(deck)

    assert "already inside the headline above" in text
    assert "This adds NO text" in text


def test_an_emphasis_that_is_not_in_the_headline_is_dropped():
    """A copywriter who paraphrased it is asking the render to find words that are not there,
    and a render asked for missing words supplies them — which is a headline nobody wrote."""
    deck = DECK.model_copy(
        update={"headline_lines": ["GATA ÎN 10 MINUTE"], "headline_emphasis": "ZECE MINUTE"}
    )
    assert _emphasis(deck) == ""


def test_no_emphasis_says_nothing_at_all():
    deck = DECK.model_copy(update={"headline_emphasis": None})
    assert _emphasis(deck) == ""


# --- the benefit strip, which is off unless asked for ------------------------------------


def test_no_benefit_strip_is_described_when_the_brief_did_not_ask_for_one():
    """The default path pays nothing for it. A strip of captions under icons is micro-type,
    which is where letterforms turn to noise, and describing it "in case" would buy that risk
    on every render of every brief."""
    text = prompt(OFFER_SLOT)

    assert "benefit strip" not in text.lower()


def test_a_requested_benefit_strip_is_placed_clear_of_the_offer_block():
    deck = DECK.model_copy(
        update={"benefit_lines": ["Selecție atentă", "Calitate superioară", "Prospețime garantată"]}
    )
    text = build_composition_prompt(
        Extraction(), DNA(), PROVENANCE, deck, None,
        CampaignConceptSchema(hook="stoc de detergent"), None, OFFER_SLOT,
    )

    assert "Benefit strip item 1 >> Selecție atentă" in text
    assert "clear of the offer block's rectangle" in text
    # The words are the deck's. An icon with invented lettering beside it is the failure here.
    assert "an icon with invented lettering beside it is worse" in text
