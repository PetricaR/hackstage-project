"""Stage 6a — the campaign concept, and what depends on it.

The failure this stage exists to prevent is not a crash. It is a visual that is technically
correct and says nothing: the brand's headline formula opens with "ASTA NU-I O RECLAMĂ."
and demands a concrete second clause, and a model asked to fill that straight from a brief
reaches for "E RĂSFĂȚUL TĂU PREMIUM." — an adjective that could be pasted onto any product
in the store.
"""

from schemas.ai import BriefExtractionSchema, CampaignConceptSchema, CopyDeckSchema
from services import layout, stub
from services.prompts import (
    build_composition_prompt,
    build_concept_prompt,
    build_copy_deck_prompt,
)

# The words that made the first Iberian pork visual say nothing.
EMPTY_ADJECTIVES = ("premium", "delicios", "răsfăț", "savoare", "gustos", "de calitate")


class FakeDNA:
    palette = "navy, crimson, yellow"
    background_system = "radial navy gradient"
    logo_lockups = "symbol mark top-left"
    logo_usage = "reversed white"
    clear_space = "one logo height"
    type_system = "heavy condensed grotesque"
    headline_system = "opens with 'ASTA NU-I O RECLAMĂ.' then a campaign-specific clause"
    price_lockup_rules = "always both prices"
    loyalty_badge = "yellow rounded square"
    mandatory_footer = "Descoperă toate ofertele din aplicația Carrefour"
    recurring_visual_devices = "rounded crimson offer panel"
    tone_of_voice = "direct second person"
    language = "RO"


def test_the_concept_prompt_asks_for_an_occasion_not_a_mood():
    extraction = BriefExtractionSchema(products=["Ceafă de porc iberic Wau"], language="RO")
    prompt = build_concept_prompt(extraction, FakeDNA())
    assert "Ceafă de porc iberic Wau" in prompt
    assert FakeDNA.headline_system in prompt


def test_the_stub_concept_is_concrete_rather_than_adjectival():
    """The stub models the contract, so the offline pipeline cannot drift back to filler."""
    concept = stub.concept(BriefExtractionSchema(products=["Ceafă de porc iberic"]), FakeDNA())
    assert concept.occasion
    assert concept.headline_direction
    for adjective in EMPTY_ADJECTIVES:
        assert adjective not in concept.occasion.lower()
    # The stub names the trap explicitly so the real prompt's rule is visible in tests too.
    assert any(a in concept.avoid.lower() for a in EMPTY_ADJECTIVES)


def test_the_concept_reaches_the_copy_deck():
    extraction = BriefExtractionSchema(products=["Ceafă de porc iberic Wau"], language="RO")
    concept = stub.concept(extraction, FakeDNA())
    prompt = build_copy_deck_prompt(extraction, FakeDNA(), concept)

    assert concept.occasion in prompt
    assert concept.headline_direction in prompt
    assert concept.avoid in prompt, "the trap has to be named for the writer to avoid it"


def test_the_concept_and_the_product_both_reach_the_layout():
    """Stage 7 used to be rendered blind: no idea to serve, and no knowledge of what would
    be dropped into the hole it was leaving."""
    extraction = BriefExtractionSchema(format="1:1", language="RO")
    concept = stub.concept(extraction, FakeDNA())
    deck = CopyDeckSchema(headline_lines=["A"], product_descriptor="P", footer_line="F")
    product_brief = "- It is wider than it is tall.\n- The product is predominantly dark."

    prompt = build_composition_prompt(
        extraction,
        FakeDNA(),
        {},
        deck,
        layout.reserved_slot("1:1"),
        concept,
        product_brief,
    )
    assert concept.occasion in prompt
    assert concept.art_direction in prompt
    assert "predominantly dark" in prompt
    assert "says nothing is a failed layout" in prompt


def test_a_visual_without_a_concept_still_renders():
    """Concept is an improvement, not a new hard dependency."""
    prompt = build_composition_prompt(
        BriefExtractionSchema(format="1:1"),
        None,
        {},
        CopyDeckSchema(headline_lines=["A"], footer_line="F"),
        layout.reserved_slot("1:1"),
    )
    assert "no concept on file" in prompt
    assert "not yet known" in prompt


def test_concept_schema_defaults_are_empty_not_invented():
    blank = CampaignConceptSchema()
    assert blank.occasion == ""
    assert blank.hook == ""
