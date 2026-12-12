"""How a price reaches the image model.

Every defect here was read off finished artwork the app generated, not imagined: a price
lockup reading "18,99" with an invented "25" stacked under the LEI; another reading
"9,29 LEI" with "20" over "25" beside it; and a brief whose copy deck correctly wrote no
price at all coming back as a finished advertisement quoting 39,90 LEI.
"""

import pytest

from schemas.ai import BriefExtractionSchema, CopyDeckSchema
from services import layout
from services.prompts import build_composition_prompt, describe_price_lockup, split_price


class FakeDNA:
    """The brand's real price rule — the one the deck's inline string contradicted."""

    palette = "navy ground, crimson offer panel"
    background_system = None
    logo_lockups = None
    logo_usage = None
    clear_space = None
    type_system = None
    headline_system = None
    price_lockup_rules = (
        "Always show both prices. Each price is a large integer with 'LEI' and the decimals "
        "set as a small two-line stack immediately to its right"
    )
    loyalty_badge = None
    recurring_visual_devices = None
    mandatory_footer = "Descoperă toate ofertele din aplicația Carrefour"
    language = "RO"


def _prompt(deck: CopyDeckSchema, offer_slot=None) -> str:
    """The composition prompt. `offer_slot` set means the block is typeset afterwards, so
    the prompt reserves its rectangle instead of listing what goes in it."""
    return build_composition_prompt(
        BriefExtractionSchema(format="1:1", language="RO"),
        FakeDNA(),
        {},
        deck,
        layout.reserved_slot("1:1"),
        offer_slot=offer_slot,
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("18,99 LEI", ("18", "99", "LEI")),
        ("7,99 Lei", ("7", "99", "Lei")),
        ("4.89 RON", ("4", "89", "RON")),
        ("  12,50  ", ("12", "50", "LEI")),
        ("gratis", None),
        ("", None),
        (None, None),
    ],
)
def test_a_price_splits_into_the_parts_the_brand_sets_it_in(value, expected):
    assert split_price(value) == expected


def test_the_prompt_names_where_each_part_of_a_price_goes():
    """The brand sets a large integer with a two-line stack beside it; the deck supplies one
    finished string. Handed both descriptions the model built both, and filled the stack it
    had no digits for with a year."""
    block = describe_price_lockup("Full price value", "18,99 LEI")

    assert "18,99 LEI" in block, "the string the marketer reviewed is still what is set"
    assert "'18' large" in block
    assert "'LEI' on the upper line" in block
    assert "'99' on the lower line" in block
    assert "not a place for a third line, a year, a date" in block


def test_a_price_that_is_not_a_decimal_figure_is_set_as_written():
    assert describe_price_lockup("Full price value", "gratis") == (
        "    Full price value >> gratis\n"
    )


def test_a_deck_with_prices_states_them_in_full():
    prompt = _prompt(
        CopyDeckSchema(
            headline_lines=["ASTA NU-I O RECLAMĂ."],
            product_descriptor="Cartofi albi 5 kg",
            discount_figure="-21%",
            price_full_label="PREȚ ÎNTREG",
            price_full_value="18,99 LEI",
            price_member_label="PREȚ CU AFG",
            price_member_value="14,99 LEI",
            footer_line="Descoperă toate ofertele din aplicația Carrefour",
        )
    )

    assert "PREȚ ÎNTREG" in prompt
    assert "'18' large" in prompt
    assert "'14' large" in prompt


def test_a_label_with_no_price_never_reaches_the_image_model():
    """This is the one that shipped. The deck was right — no promotion on file, so no
    figure — but it kept the label, and a label is a promise of a number. The artwork came
    back reading 'PREȚ ÎNTREG 39,90 LEI', a price nobody in the chain ever stated."""
    prompt = _prompt(
        CopyDeckSchema(
            headline_lines=["PROSPEȚIMEA ZILNICĂ"],
            product_descriptor="Coacăze roșii, caserolă 125 g",
            discount_figure="-44%",
            price_full_label="PREȚ ÎNTREG",
            price_full_value=None,
            price_member_label="PREȚ CU AFG",
            price_member_value=None,
            footer_line="Descoperă toate ofertele din aplicația Carrefour",
        )
    )

    deck_section = prompt[prompt.index("=== 5.") : prompt.index("=== 5b.")]
    assert "PREȚ ÎNTREG" not in deck_section
    assert "PREȚ CU AFG" not in deck_section
    assert "-44%" in deck_section, "the offer still stands on the discount figure"
    assert "no label, no figure, no currency, no empty lockup waiting to be filled" in prompt


def test_no_price_reaches_the_image_model_at_all_once_the_block_is_typeset():
    """The stronger version of the rule above, and the reason it stopped needing enforcing.

    A price the model is never shown is a price it cannot mis-set, invent a companion for,
    or rule a line through. `services.offer_block` prints the figures afterwards from the
    same deck, so the render is told the rectangle they land in and nothing else about them.
    """
    from services import offer_block

    deck = CopyDeckSchema(
        headline_lines=["PROSPEȚIMEA ZILNICĂ"],
        product_descriptor="Coacăze roșii, caserolă 125 g",
        discount_figure="-44%",
        price_full_label="PREȚ ÎNTREG",
        price_full_value="8,99 LEI",
        price_member_label="PREȚ CU AFG",
        price_member_value="4,99 LEI",
        loyalty_badge_text="PREȚ REDUS CU",
        unit_price_line="39,92 lei/kg",
        footer_line="Descoperă toate ofertele din aplicația Carrefour",
    )
    prompt = _prompt(deck, offer_slot=offer_block.anchor("1:1"))

    for figure in ("8,99", "4,99", "-44%", "39,92", "PREȚ ÎNTREG", "PREȚ CU AFG"):
        assert figure not in prompt, f"{figure} must not reach the image model"
    assert "PROSPEȚIMEA ZILNICĂ" in prompt, "the headline is still the model's to set"
    assert "THE OFFER IS NOT YOURS TO SET" in prompt


def test_the_copy_deck_drops_a_label_it_has_no_figure_for():
    from services.gemini_text import _drop_orphan_price_labels

    deck = CopyDeckSchema(
        price_full_label="PREȚ ÎNTREG",
        price_full_value=None,
        price_member_label="PREȚ CU AFG",
        price_member_value="14,99 LEI",
    )

    _drop_orphan_price_labels(deck)

    assert deck.price_full_label is None
    assert deck.price_member_label == "PREȚ CU AFG", "a label with its figure is untouched"


async def test_the_offline_deck_writes_no_label_without_a_price():
    """The stub used to label a price it did not have whenever there was a discount."""
    from services import stub

    deck = stub.copy_deck(
        BriefExtractionSchema(products=["Coacăze roșii"], offer_mechanic="-44%"), FakeDNA()
    )

    assert deck.discount_figure == "-44%"
    assert deck.price_full_value is None
    assert deck.price_full_label is None
    assert deck.price_member_label is None


def test_a_members_price_above_the_full_price_never_reaches_the_image_model():
    """The Ariel 2+1 gratis visual. Both figures were in the brief and both were right —
    34,99 lei a bottle, 69,98 lei for all three — and setting them under 'PREȚ ÎNTREG' and
    'PREȚ CU AFG' told the shopper the loyalty card doubles the price."""
    from services.gemini_text import _drop_inverted_price_pair, _drop_orphan_price_labels

    deck = CopyDeckSchema(
        discount_figure="2+1 GRATIS",
        price_full_label="PREȚ ÎNTREG",
        price_full_value="34,99 LEI",
        price_member_label="PREȚ CU AFG",
        price_member_value="69,98 LEI",
    )

    _drop_inverted_price_pair(deck)
    _drop_orphan_price_labels(deck)

    assert deck.price_full_value is None and deck.price_full_label is None
    assert deck.price_member_value is None and deck.price_member_label is None
    assert deck.discount_figure == "2+1 GRATIS", "the offer still stands on the mechanic"


def test_a_correctly_ordered_pair_is_left_alone():
    from services.gemini_text import _drop_inverted_price_pair

    deck = CopyDeckSchema(
        price_full_label="PREȚ ÎNTREG",
        price_full_value="104,97 LEI",
        price_member_label="PREȚ CU AFG",
        price_member_value="69,98 LEI",
    )

    _drop_inverted_price_pair(deck)

    assert deck.price_full_value == "104,97 LEI"
    assert deck.price_member_value == "69,98 LEI"


@pytest.mark.parametrize(
    ("full", "member"),
    [
        ("34,99 LEI", "gratis"),  # not a decimal figure — nothing to compare
        ("34,99 LEI", None),
        (None, "69,98 LEI"),
    ],
)
def test_only_a_pair_that_can_be_compared_is_dropped(full, member):
    from services.gemini_text import _drop_inverted_price_pair

    deck = CopyDeckSchema(price_full_value=full, price_member_value=member)

    _drop_inverted_price_pair(deck)

    assert deck.price_full_value == full
    assert deck.price_member_value == member


def test_the_copywriter_is_told_a_multibuy_prices_the_pack():
    """The rule that stops the pair being written inverted in the first place."""
    from services.prompts import COPY_DECK_SYSTEM_PROMPT

    assert "must be strictly lower than" in COPY_DECK_SYSTEM_PROMPT
    assert "multi-buy mechanic prices a pack, not a unit" in COPY_DECK_SYSTEM_PROMPT


def test_the_reviewer_reads_the_lockup_the_way_a_shopper_does():
    from services.prompts import SCENE_QUALITY_CHECK_SYSTEM_PROMPT

    assert "not lower than the full price" in SCENE_QUALITY_CHECK_SYSTEM_PROMPT


def test_a_discount_that_is_not_a_percentage_is_set_without_a_percent_sign():
    """The brand's discount rule says the figure 'always carries a superscript percent
    sign'. Handed '2+1 GRATIS' the model obeyed it: 'GRATIS%' on one render, '2+1% GRATIS'
    on the next."""
    from services.prompts import describe_discount_figure

    block = describe_discount_figure("2+1 GRATIS")

    assert "2+1 GRATIS" in block
    assert "not a percentage" in block
    assert "no percent sign" in block


def test_a_percentage_discount_is_stated_plainly():
    from services.prompts import describe_discount_figure

    assert describe_discount_figure("-30%") == "    Discount figure >> -30%\n"
    assert describe_discount_figure(None) == ""


def test_the_composition_prompt_fences_off_a_non_percentage_discount():
    prompt = _prompt(
        CopyDeckSchema(
            headline_lines=["AI 60 DE SPĂLĂRI"],
            product_descriptor="Detergent lichid Ariel Mountain Spring, 1,1 L",
            discount_figure="2+1 GRATIS",
            footer_line="Descoperă toate ofertele din aplicația Carrefour",
        )
    )

    deck_section = prompt[prompt.index("=== 5.") : prompt.index("=== 5b.")]
    assert "2+1 GRATIS" in deck_section
    assert "not a percentage" in deck_section
