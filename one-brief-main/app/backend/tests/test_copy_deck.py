"""Stage 6b — the copy deck, and what the composition prompt does with it.

The rule the deck exists to enforce is that no word on the artwork was made up by the
image model, and no number on it was made up by anything. These check both ends: the deck
leaves undetermined fields null, and the prompt hands the image model the deck's strings
as the only text it is allowed to set.
"""

import pytest

from schemas.ai import BriefExtractionSchema, CopyDeckSchema
from services import layout, stub
from services.prompts import build_composition_prompt, build_copy_deck_prompt


class FakeDNA:
    palette = "navy #061E5A, crimson #A11227, yellow #FDDE00"
    background_system = "radial navy gradient"
    logo_lockups = "symbol mark top-left"
    logo_usage = "reversed white"
    clear_space = "one logo height"
    type_system = "heavy condensed grotesque"
    headline_system = "caps, italic, opens with 'ASTA NU-I O RECLAMĂ.'"
    price_lockup_rules = "always both prices"
    loyalty_badge = "yellow rounded square"
    mandatory_footer = "Descoperă toate ofertele din aplicația Carrefour"
    recurring_visual_devices = "rounded crimson offer panel"
    tone_of_voice = "direct second person"
    language = "RO"


def test_deck_leaves_undetermined_fields_null():
    """A brief with no prices must not produce prices — the same rule stage 3 follows."""
    extraction = BriefExtractionSchema(objective="drive footfall", products=["Roșii"])
    deck = stub.copy_deck(extraction, FakeDNA())

    assert deck.price_full_value is None
    assert deck.price_member_value is None
    assert deck.legal_line is None, "a price-history disclosure must never be invented"
    assert deck.validity_line is None


def test_deck_takes_the_footer_from_brand_dna():
    deck = stub.copy_deck(BriefExtractionSchema(products=["Roșii"]), FakeDNA())
    assert deck.footer_line == FakeDNA.mandatory_footer


def test_copy_deck_prompt_carries_the_brief_numbers_and_the_brand_voice():
    extraction = BriefExtractionSchema(
        offer_mechanic="Reducere 44% cu cardul Act For Good, 8,99 lei → 4,99 lei",
        products=["Coacăze roșii 125g"],
        language="RO",
    )
    prompt = build_copy_deck_prompt(extraction, FakeDNA())

    assert "8,99 lei" in prompt
    assert "Coacăze roșii 125g" in prompt
    assert FakeDNA.headline_system in prompt


# --- the retailer's figures ------------------------------------------------------------

# A row as `packshot_sourcing.promotion_for` returns it.
PROMOTION = {
    "name": "Ceafă de porc iberic fără os feliată Wau per 100g",
    "sku": "24504876",
    "price": 7.99,
    "old_price": 9.29,
    "discount": "-13%",
    "currency": "Lei",
    "promotion_start": "2026-07-22T00:00:00",
    "promotion_end": "2026-07-28T23:59:00",
    "is_afg": True,
    "captured_for": "2026-07-25",
}


def test_the_feed_gives_the_deck_a_price_the_brief_never_stated():
    """The whole point of reading the feed: a brief that names a product and no numbers
    used to produce an empty price lockup, because inventing one is forbidden."""
    extraction = BriefExtractionSchema(products=["Ceafă de porc iberic Wau"], language="RO")
    prompt = build_copy_deck_prompt(extraction, FakeDNA(), promotion=PROMOTION)

    assert "7,99 LEI" in prompt, "the promotional price, in Romanian decimal convention"
    assert "9,29 LEI" in prompt
    assert "-13%" in prompt
    assert "28.07.2026" in prompt, "the validity window the shopper has to be told"


def test_a_members_only_price_is_labelled_as_one():
    """OUG 34/2022: a members-only price presented as the general price is a false offer."""
    prompt = build_copy_deck_prompt(
        BriefExtractionSchema(products=["Ceafă"]), FakeDNA(), promotion=PROMOTION
    )
    assert "Act For Good members only" in prompt
    assert "never present it as the general price" in prompt.lower()


def test_the_previous_shelf_price_is_fenced_off_from_the_legal_line():
    """`OldPrice` is the price before the promotion, not the lowest price of the last 30
    days. Writing it into legal_line would be a compliant-looking false disclosure."""
    prompt = build_copy_deck_prompt(
        BriefExtractionSchema(products=["Ceafă"]), FakeDNA(), promotion=PROMOTION
    )
    assert "NOT the lowest price" in prompt
    assert "must not go into legal_line" in prompt


def test_no_promotion_changes_nothing():
    extraction = BriefExtractionSchema(products=["Roșii"], language="RO")
    assert build_copy_deck_prompt(extraction, FakeDNA()) == build_copy_deck_prompt(
        extraction, FakeDNA(), promotion={}
    )


def test_a_partial_feed_row_states_only_what_it_knows():
    """A missing figure is left out rather than defaulted, so the deck still returns null."""
    prompt = build_copy_deck_prompt(
        BriefExtractionSchema(products=["Ceafă"]),
        FakeDNA(),
        promotion={"price": 2.49, "currency": "Lei", "captured_for": "2026-07-25"},
    )
    assert "2,49 LEI" in prompt
    assert "- Price before the promotion:" not in prompt
    assert "- Valid until:" not in prompt
    assert "- Discount:" not in prompt
    assert "None" not in prompt


def test_the_deck_typesets_the_feeds_prices():
    deck = stub.copy_deck(
        BriefExtractionSchema(products=["Ceafă de porc iberic Wau"]), FakeDNA(), PROMOTION
    )
    assert deck.price_member_value == "7,99 LEI", "the AFG price is the member price"
    assert deck.price_full_value == "9,29 LEI"
    assert deck.discount_figure == "-13%"
    assert deck.validity_line == "Ofertă valabilă până la 28.07.2026"
    assert deck.legal_line is None, "the feed does not supply the 30-day reference figure"


def test_composition_prompt_quotes_every_deck_string_and_forbids_the_rest():
    deck = CopyDeckSchema(
        headline_lines=["ASTA NU-I O RECLAMĂ.", "E OFERTA TA DE SEZON."],
        product_descriptor="Coacăze roșii, 125g",
        discount_figure="-44%",
        price_full_value="8,99 LEI",
        legal_line="Cel mai mic preț din ultimele 30 de zile: 8,99 LEI",
        footer_line="Descoperă toate ofertele din aplicația Carrefour",
        language="RO",
    )
    extraction = BriefExtractionSchema(format="1:1", language="RO")
    prompt = build_composition_prompt(
        extraction, FakeDNA(), {}, deck, layout.reserved_slot("1:1")
    )

    for value in (
        "ASTA NU-I O RECLAMĂ.",
        "E OFERTA TA DE SEZON.",
        "Coacăze roșii, 125g",
        "-44%",
        "Cel mai mic preț din ultimele 30 de zile: 8,99 LEI",
    ):
        assert f">> {value}\n" in prompt, f"{value!r} must be handed over verbatim"

    assert "no invented price" in prompt
    # Delimiters get typeset: guillemets wrapped around each string, however clearly they
    # were labelled as delimiters, came back drawn into the rendered headline. Nothing may
    # wrap a deck value.
    for wrapper in ('"', "'", "«", "»", "[", "]"):
        assert f"{wrapper}-44%" not in prompt
        assert f"-44%{wrapper}" not in prompt
    # A null field must not reach the prompt as an empty value for the model to fill.
    assert ">> \n" not in prompt
    assert "None" not in prompt


def test_composition_prompt_is_not_specific_to_any_one_campaign():
    """It once carried a hardcoded coacăze brief, so every visual came out about berries
    whatever the brief said."""
    deck = CopyDeckSchema(
        headline_lines=["PREȚURI MICI LA LACTATE."],
        product_descriptor="Lapte de consum 1,5%, 1L",
        footer_line="Descoperă toate ofertele din aplicația Carrefour",
    )
    prompt = build_composition_prompt(
        BriefExtractionSchema(format="16:9"), None, {}, deck, layout.reserved_slot("16:9")
    )

    for leaked in ("coacăze", "8,99", "-30%", "Act For Good", "iulie"):
        assert leaked.lower() not in prompt.lower()
    assert "Lapte de consum 1,5%, 1L" in prompt


def test_the_prompt_gives_every_copy_role_a_place_to_be_set():
    """Naming the strings is not enough — the layout has to be told where they go.

    Left to itself the model sets the product name under the headline, which lands it in
    the middle of the canvas: three renders in a row failed pre-flight for exactly that,
    because the product name is the one string with no obvious home of its own.

    The places are the header, the display area and the offer block — three things the
    layout actually draws. The product's space is deliberately not among them: listing it
    as a fourth got it drawn as a panel, which is what section 6 exists to prevent.
    """
    deck = CopyDeckSchema(
        headline_lines=["GUSTAREA DE DUPĂ-AMIAZĂ"],
        product_descriptor="Nectarine caserolă 500g",
        product_qualifier="calitatea I",
        price_member_value="4,89 LEI",
        unit_price_line="9,78 lei/kg",
        footer_line="Descoperă toate ofertele din aplicația Carrefour",
    )
    prompt = build_composition_prompt(
        BriefExtractionSchema(format="1:1"), None, {}, deck, layout.reserved_slot("1:1")
    )

    zones = prompt[prompt.index("=== 5b.") : prompt.index("=== 6.")]
    # Each role the deck filled is placed, using the same role name section 5 lists it under.
    for role in ("Product descriptor", "Product qualifier line", "Unit price", "Footer line"):
        assert role in zones, f"{role} is typeset but never given a zone"
    assert "offer block" in zones
    assert "reserved rectangle" not in zones, (
        "the product's space must not be listed as a place — naming it gets it drawn"
    )
    assert "carries nothing but background" in zones


@pytest.mark.parametrize("brief_format", ["1:1", "16:9", "9:16", None])
def test_the_prompt_states_the_same_empty_region_the_compositor_uses(brief_format):
    slot = layout.reserved_slot(brief_format)
    prompt = build_composition_prompt(
        BriefExtractionSchema(format=brief_format),
        None,
        {},
        CopyDeckSchema(headline_lines=["X"], footer_line="Y"),
        slot,
    )
    assert layout.describe(slot) in prompt


def test_the_copywriter_is_forbidden_from_comparing_against_other_products():
    """A comparison the brief did not make is an unsubstantiated advertising claim.

    The concept once resolved a nectarine promotion into "cheaper than biscuits" — a price
    comparison against a category the retailer also sells, with no biscuit price anywhere in
    the brief or the promotions feed to support it.
    """
    from services.prompts import CONCEPT_SYSTEM_PROMPT, COPY_DECK_SYSTEM_PROMPT

    for prompt in (CONCEPT_SYSTEM_PROMPT, COPY_DECK_SYSTEM_PROMPT):
        lowered = prompt.lower()
        assert "cheaper than" in lowered
        assert "retailer" in lowered
        assert "former price" in lowered, (
            "the one permitted comparison — its own previous price — has to be named, "
            "or the rule reads as a ban on mentioning price at all"
        )


# --- which language the renderer is told to set --------------------------------------------


def test_the_language_is_named_rather_than_coded():
    """"The copy is in RO" heads the paragraph naming the alphabet's diacritics.

    `CopyDeckSchema.language` defaults to the two-letter code, and the prompt passed it straight
    into the sentence that has to tell the model which letters are different letters.
    """
    from schemas.ai import BriefExtractionSchema, CopyDeckSchema
    from services.prompts import build_composition_prompt

    prompt = build_composition_prompt(
        BriefExtractionSchema(format="1:1", language="Romanian"),
        None,
        {},
        CopyDeckSchema(headline_lines=["PREȚ MIC"]),
        None,
    )
    assert "The copy is in Romanian." in prompt
    assert "The copy is in RO." not in prompt


def test_the_brief_decides_the_language_when_the_deck_did_not_state_one():
    """Every arm of the fallback chain has to be reachable.

    The deck's field has a default, so `deck.language or extraction.language or ...` could never
    reach past the first arm: a brief whose extraction says Hungarian, and whose deck came back
    without the field, was rendered as Romanian on the strength of a default nobody chose.
    """
    from schemas.ai import BriefExtractionSchema, CopyDeckSchema
    from services.prompts import build_composition_prompt

    def language_of(extraction_language, **deck_kwargs):
        prompt = build_composition_prompt(
            BriefExtractionSchema(format="1:1", language=extraction_language),
            None,
            {},
            CopyDeckSchema(headline_lines=["X"], **deck_kwargs),
            None,
        )
        line = next(
            row for row in prompt.splitlines() if row.startswith("- The copy is in ")
        )
        return line.removeprefix("- The copy is in ").split(".")[0]

    # Deck silent, brief speaks.
    assert language_of("Hungarian") == "Hungarian"
    # Deck speaks, and wins.
    assert language_of("Hungarian", language="RO") == "Romanian"
    # Neither speaks: the studio's own default.
    assert language_of(None) == "Romanian"
