"""What the layout is asked for when no packshot is coming.

Stage 7 used to hold a rectangle open on every brief, whether or not there was a photograph
to put in it. On a brief with none that instruction cost the render twice: the model was
told to leave a hole for a product it would never be given, drew the product there anyway
because that is the better advertisement, and the reviewer failed it for doing so — on every
attempt, until the budget ran out and the pipeline kept the render that had ignored the
instruction. Three 2K renders to arrive at the first one's answer.

The pipeline knows before it renders whether a packshot is coming. When one is not, the
product belongs to the layout and is asked for outright.
"""

import pytest

from schemas.ai import AnchorSchema, CampaignConceptSchema, CopyDeckSchema
from services import layout
from services.prompts import build_composition_prompt

SLOT = AnchorSchema(x=0.12, y=0.26, width=0.76, height=0.38)
DECK = CopyDeckSchema(
    headline_lines=["AI SPĂLĂRI ASIGURATE"],
    product_descriptor="Detergent lichid Ariel Mountain Spring, 1,1 L",
    discount_figure="2+1 GRATIS",
    footer_line="Descoperă toate ofertele",
)


class Extraction:
    objective = "stoc de detergent"
    offer_mechanic = "2+1 gratis"
    audience = "familii"
    tone = "practic"
    channel = "social"
    products = ["Detergent lichid Ariel Mountain Spring, 1,1 L"]
    mandatory_elements = []
    format = "4:5"
    language = "ro"


def prompt(slot):
    return build_composition_prompt(
        Extraction(), None, {}, DECK, slot, CampaignConceptSchema(hook="stoc"), None
    )


def test_a_reserved_rectangle_is_described_when_a_packshot_is_coming():
    text = prompt(SLOT)

    assert "reserved rectangle" in text.lower()
    # The pack is the compositor's to paste, so the render is told not to draw one there. The
    # food and props around it are a different matter — see `test_reserved_space`.
    assert "the retail pack itself is not yours to draw" in text


@pytest.mark.parametrize(
    "forbidden",
    [
        "reserved rectangle",
        "the retail pack itself is not yours to draw",
        "with the product absent",
        "Do not indicate it",
    ],
)
def test_no_rectangle_is_mentioned_when_none_is_coming(forbidden):
    """Every one of these fails a render for doing what the render was asked to do."""
    assert forbidden not in prompt(None)


def test_the_product_is_asked_for_outright_when_none_is_coming():
    text = prompt(None)

    assert "The product in section 1c is yours to render" in text
    assert "an unbranded version of a branded product is a different product" in text


def test_the_multibuy_quantity_is_bounded():
    """A rendered product can be drawn any number of times; the offer says how many."""
    assert "may show the quantity it prices and no more" in prompt(None)


def test_the_light_still_has_somewhere_to_go():
    """Section 8 lifts the region the product stands in — which is the slot, or wherever
    the model decides to stage it."""
    assert "the reserved rectangle described in section 6" in prompt(SLOT)
    assert "the area the product stands in" in prompt(None)


def test_type_is_kept_off_the_product_either_way():
    assert "Keep the reserved rectangle described in section 6 clear" in prompt(SLOT)
    assert "no block of type crosses the product" in prompt(None)


def test_the_copy_deck_is_unchanged_by_any_of_this():
    """The words are the words. Nothing about the product changes what gets typeset."""
    for text in (prompt(SLOT), prompt(None)):
        assert ">> AI SPĂLĂRI ASIGURATE" in text
        assert ">> Descoperă toate ofertele" in text


def test_the_slot_is_still_built_from_the_format():
    """Unchanged behaviour where a packshot does exist."""
    assert layout.reserved_slot("4:5").width > 0
