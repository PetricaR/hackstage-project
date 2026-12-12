"""Which packshot a brief resolves to.

Getting this wrong is not a near miss. The product is composited at full photographic
fidelity, so the wrong one produces a visual that looks finished and advertises something
the brief never mentioned.
"""

import pytest

from models.core import Product
from services.pipeline import _resolve_product


class FakeSession:
    """Enough of a session for `_resolve_product`: a get() and one scalars() query."""

    def __init__(self, products):
        self._products = products

    async def get(self, _model, product_id):
        return next((p for p in self._products if p.id == product_id), None)

    async def execute(self, _statement):
        products = self._products

        class Result:
            def scalars(self):
                class Scalars:
                    def all(self):
                        return products

                return Scalars()

        return Result()


class FakeExtraction:
    def __init__(self, products):
        self.products = products


@pytest.fixture
def session():
    return FakeSession(
        [
            Product(id="p1", brand_id="b", name="Cartofi noi românești 5kg", packshot_asset_id="a"),
            Product(id="p2", brand_id="b", name="Coacăze românești 125g", packshot_asset_id="b"),
        ]
    )


async def test_explicit_product_wins(session):
    resolved = await _resolve_product(session, "b", FakeExtraction(["Cartofi"]), "p2")
    assert resolved.id == "p2"


async def test_matches_the_named_product(session):
    resolved = await _resolve_product(session, "b", FakeExtraction(["Coacăze românești 125g"]), None)
    assert resolved.id == "p2"


async def test_a_distinctive_word_identifies_a_product(session):
    resolved = await _resolve_product(session, "b", FakeExtraction(["cartofi albi, sac"]), None)
    assert resolved.id == "p1"


async def test_a_word_shared_by_several_products_identifies_none(session):
    """'românești' is in both. Matching on it is a coin toss dressed up as a decision."""
    resolved = await _resolve_product(session, "b", FakeExtraction(["Roșii românești"]), None)
    assert resolved is None


async def test_an_unmatched_brief_gets_no_packshot_rather_than_the_wrong_one(session):
    """A brief for Iberian pork with no pork packshot on file must not composite potatoes."""
    resolved = await _resolve_product(
        session, "b", FakeExtraction(["Ceafă de porc iberic fără os, feliată"]), None
    )
    assert resolved is None


async def test_no_products_at_all(session):
    assert await _resolve_product(FakeSession([]), "b", FakeExtraction(["anything"]), None) is None


# --- the wrong product, as it actually shipped --------------------------------------------


@pytest.fixture
def carrefour_ro():
    """The four products that were on the brand the day a beer advert went out with pork in it."""
    return FakeSession(
        [
            Product(id="p1", brand_id="b", name="Coacăze românești 125g", packshot_asset_id="a"),
            Product(id="p2", brand_id="b", name="Cartofi noi românești 5kg", packshot_asset_id="b"),
            Product(
                id="p3",
                brand_id="b",
                name="Ceafă de porc iberic fără os feliată Wau per 100g",
                packshot_asset_id="c",
            ),
            Product(
                id="p4",
                brand_id="b",
                name="Buchet de crizanteme 3 fire, calitatea I",
                packshot_asset_id="d",
            ),
        ]
    )


async def test_a_preposition_does_not_identify_a_product(carrefour_ro):
    """The beer brief that composited a pork tray.

    `Bere fără alcool Carlsberg 4x0.5L` names no product this brand has, so nothing should be
    composited and the layout should render the beer itself. Instead: no stored name contained
    the brief's and none was contained by it, so the distinctive-word pass ran, and `fără`
    appears in exactly one stored name — `Ceafă de porc iberic fără os feliată Wau`. It means
    the beer has no alcohol and the pork has no bone. It identifies neither, and a raw meat tray
    was pasted into the corner of a Carlsberg story at full photographic fidelity.

    `len(word) > 3` was the guard, and `fără` is four letters. Romanian function words are
    longer than three: fără, pentru, produs, calitatea, felii.
    """
    resolved = await _resolve_product(
        carrefour_ro, "b", FakeExtraction(["Bere fără alcool Carlsberg 4x0.5L"]), None
    )
    assert resolved is None, f"composited {resolved.name!r} into a beer advert"


@pytest.mark.parametrize(
    "brief",
    [
        "Bere fără alcool Carlsberg 4x0.5L",  # fără — "without"
        "Detergent pentru rufe Ariel 2.6L",  # pentru — "for"
        "Ulei produs în România 1L",  # produs — "produced"
        "Șampon de calitatea I",  # calitatea — "quality"
    ],
)
async def test_no_function_word_resolves_a_product(carrefour_ro, brief):
    """One of these shipped; the rest are the same bug waiting for a different brief.

    Every word here is over three letters, appears in exactly one of the four stored names, and
    says nothing about what the product is. They are all in `packshot_sourcing._STOPWORDS`, which
    is why taking the words from `normalise` fixes the class rather than the instance.
    """
    resolved = await _resolve_product(carrefour_ro, "b", FakeExtraction([brief]), None)
    assert resolved is None, f"{brief!r} resolved to {resolved.name!r}"


async def test_the_real_product_still_resolves(carrefour_ro):
    """The fix must not cost the matches the brand actually depends on."""
    for brief, expected in [
        ("Ceafă de porc iberic fără os feliată Wau per 100g", "p3"),  # exact
        ("ceafa de porc iberic", "p3"),  # written without diacritics
        ("Coacăze românești", "p1"),  # the head noun carries it
        ("cartofi albi, sac", "p2"),  # brief's own words, none of them the stored ones
        ("Buchet de crizanteme", "p4"),
    ]:
        resolved = await _resolve_product(carrefour_ro, "b", FakeExtraction([brief]), None)
        assert resolved is not None, f"{brief!r} matched nothing"
        assert resolved.id == expected, f"{brief!r} -> {resolved.name!r}"
