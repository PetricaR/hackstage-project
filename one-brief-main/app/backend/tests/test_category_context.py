"""Which staging context a product name resolves to.

Every prompt builder that says anything about how the product is staged reads this: the
concept directs the light and the props from it, the composition names the surface, the
garnish and the corner emblem from it, and the copy deck takes the category label from it for
register. One wrong answer here is not one wrong prompt — it is a brief staged as beef by the
concept and as a bathroom shelf by the render.

Two ways it was getting them wrong, both of which are ordinary substring-matching traps and
both of which shipped:

  * **Unanchored substrings.** "ton" (tuna) is inside *carton*, "tea" is inside *steak*,
    "rice" is inside *price*. A cartoned detergent was staged on crushed sea ice under a gold
    ocean-catch seal.
  * **Insertion order deciding ties.** The library was scanned in the order the categories
    happen to be typed into the dict and the first hit won, so "Mezeluri de vită" got beef
    props because beef is declared above charcuterie.
"""

import pytest

from services.prompts import (
    CATEGORY_CONTEXT_LIBRARY,
    DEFAULT_CATEGORY_CONTEXT,
    match_category_context,
)


@pytest.mark.parametrize(
    ("name", "label"),
    [
        # The head noun leads a Romanian grocery name, and the qualifier follows it.
        ("Ton în ulei de floarea soarelui", "Fish & Seafood"),
        ("Ulei de măsline extravirgin cu ton", "Olive Oil & Condiments"),
        ("Mezeluri de vită afumate", "Charcuterie & Cold Cuts"),
        ("Antricot de vită maturat", "Beef & Steak"),
        ("Ceafă de porc iberic fără os feliată Wau", "Pork"),
        # A keyword inside a longer word is not that keyword.
        ("Detergent Persil cutie carton 4kg", "Household & Cleaning"),
        ("Steak de vită tomahawk", "Beef & Steak"),
        # The multi-word keyword beats the single word it contains, at the same position.
        ("Pizza congelată Dr. Oetker", "Frozen Foods & Ice Cream"),
        ("Gel de duș Nivea 500ml", "Personal Care & Cosmetics"),
        # The products this pipeline's own docstrings keep citing.
        ("Coacăze roșii românești 125g", "Fruit & Produce"),
        ("Cartofi albi românești 5 kg", "Fruit & Produce"),
        ("Pepene roșu", "Fruit & Produce"),
        ("Brânză telemea de oaie", "Cheese & Dairy"),
        # "roșii" is tomatoes and also the feminine plural of "red", so it is deliberately
        # not a keyword — it would take a bouquet off the florist's bench.
        ("Buchet trandafiri roșii", "Fresh Flowers & Floral"),
    ],
)
def test_the_product_resolves_to_its_own_category(name, label):
    assert match_category_context(name)["label"] == label


def test_nothing_recognised_falls_back_rather_than_guessing():
    assert match_category_context("Șervețele umede") == DEFAULT_CATEGORY_CONTEXT
    assert match_category_context(None) == DEFAULT_CATEGORY_CONTEXT
    assert match_category_context([]) == DEFAULT_CATEGORY_CONTEXT


def test_a_list_of_products_is_read_in_the_order_it_was_given():
    """`extraction.products` is a list and the first entry is the hero of the brief."""
    assert match_category_context(["Cafea boabe", "Ciocolată"])["label"] == "Coffee & Tea"
    assert match_category_context(["Ciocolată", "Cafea boabe"])["label"] == (
        "Chocolate & Confectionery"
    )


def test_the_default_is_not_shared_between_callers():
    """Every caller gets its own dict, so one editing its copy cannot change the fallback."""
    first = match_category_context(None)
    first["surface"] = "a kitchen table"
    assert match_category_context(None)["surface"] == DEFAULT_CATEGORY_CONTEXT["surface"]


@pytest.mark.parametrize("name", sorted(CATEGORY_CONTEXT_LIBRARY))
def test_every_category_states_everything_the_prompts_read(name):
    """A category missing a key would reach a prompt as an empty phrase mid-sentence."""
    context = match_category_context(CATEGORY_CONTEXT_LIBRARY[name]["keywords"][0])
    for key in DEFAULT_CATEGORY_CONTEXT:
        assert context[key], f"{name} has no {key}"
