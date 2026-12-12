"""The packshot cascade: Carrefour promotions feed → open web → generated.

Two things are being protected here. One is that the cascade actually finds a packshot, in
the right order, so a brief naming a product nobody has uploaded still finishes. The other
matters more: the three rungs are not interchangeable. The feed gives the retailer's own
photograph of the thing being advertised; the web gives a real photograph of unverified
provenance; generation gives a picture of something that was never photographed at all.
If that distinction is ever lost between finding the image and signing off the artwork, the
app quietly starts advertising products with pictures of things that do not exist.
"""

import asyncio
import io
from datetime import date

import pytest
from PIL import Image

from services import packshot_sourcing as sourcing
from services.packshot_sourcing import PackshotSource, SourcedPackshot

# A real row from the weekly-promotions feed, trimmed to the fields the code reads.
FEED = {
    "Promotions": [
        {
            "Products": [
                {
                    "Name": "Ceafă de porc dezosată marinată pentru grătar, per 100g",
                    "SKU": "24501136",
                    "Pricing": {"Price": 2.49, "OldPrice": 3.19, "Discount": "-21%"},
                    "ImgUrl": "https://example.invalid/marinata.jpg",
                },
                {
                    "Name": "Ceafă de porc iberic fără os feliată Wau per 100g",
                    "SKU": "24504876",
                    "EAN": "",
                    "Pricing": {
                        "Price": 7.99,
                        "OldPrice": 9.29,
                        "Discount": "-13%",
                        "Currency": "Lei",
                    },
                    "ImgUrl": "https://example.invalid/wau.jpg",
                    "PromotionStart": "2026-07-22T00:00:00",
                    "PromotionEnd": "2026-07-28T23:59:00",
                    "IsAFG": True,
                },
            ]
        }
    ]
}


def _png(size=(900, 900), colour=(200, 40, 40)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, colour).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture(autouse=True)
def _feed(monkeypatch):
    """conftest empties the feed URL so no test reaches the live retailer API. This module
    is about the feed, so it points at an unroutable one and patches the transport under it.

    The cache is cleared either side because it is process-wide and deliberately outlives a
    single lookup — without this, each test would assert against the previous one's fixture.
    """
    monkeypatch.setattr(
        sourcing.settings, "carrefour_promotions_url", "https://feed.invalid/promotions"
    )
    sourcing.clear_feed_cache()
    yield
    sourcing.clear_feed_cache()


# --- name matching ---------------------------------------------------------------------


def test_diacritics_do_not_decide_a_match():
    assert sourcing.name_score("Ceafa de porc iberic", "Ceafă de porc iberic") == 1.0


def test_the_right_row_beats_a_near_miss():
    """Retail feeds are full of near-misses. 'Ceafă de porc dezosată marinată' shares three
    words with the Wau product and is a different item at a different price."""
    query = "Ceafă de porc iberic fără os, feliată Wau, 100g"
    right = sourcing.name_score(query, "Ceafă de porc iberic fără os feliată Wau per 100g")
    wrong = sourcing.name_score(query, "Ceafă de porc dezosată marinată pentru grătar, per 100g")
    assert right > wrong
    assert right >= sourcing.MIN_NAME_SCORE
    assert wrong < sourcing.MIN_NAME_SCORE


def test_best_promotion_match_picks_the_named_product():
    row, score = sourcing.best_promotion_match(FEED, "Ceafă de porc iberic fără os feliată Wau")
    assert row["SKU"] == "24504876"
    assert score >= sourcing.MIN_NAME_SCORE


def test_an_unrelated_product_matches_nothing():
    """Better no packshot than a confidently wrong one — it composites at full fidelity."""
    assert sourcing.best_promotion_match(FEED, "Detergent lichid rufe albe 2L") is None


# --- the feed rung ---------------------------------------------------------------------


async def test_feed_hit_carries_prices_dates_and_provenance(monkeypatch):
    captured = {}

    class FakeResponse:
        def __init__(self, payload=None, content=None):
            self._payload = payload
            self.content = content or b""

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def get(self, url, params=None, follow_redirects=False):
            if params:
                captured["promo_date"] = params.get("promoDate")
                return FakeResponse(payload=FEED)
            captured["image_url"] = url
            return FakeResponse(content=_png())

    monkeypatch.setattr(sourcing.httpx, "AsyncClient", lambda **kw: FakeClient())

    result = await sourcing.from_carrefour_promotions(
        "Ceafă de porc iberic fără os feliată Wau per 100g"
    )

    assert result is not None
    assert result.source == PackshotSource.CARREFOUR
    assert result.is_photograph is True
    assert result.requires_review is False, "the retailer's own asset needs no rights check"
    assert captured["image_url"] == "https://example.invalid/wau.jpg"
    assert captured["promo_date"], "the feed must be asked for a specific promo date"
    # The promotion travels with the image: real prices and real validity dates.
    assert result.promotion["price"] == 7.99
    assert result.promotion["old_price"] == 9.29
    assert result.promotion["promotion_end"].startswith("2026-07-28")


async def test_a_feed_outage_is_a_miss_not_a_crash(monkeypatch):
    class ExplodingClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def get(self, *a, **kw):
            raise ConnectionError("feed down")

    monkeypatch.setattr(sourcing.httpx, "AsyncClient", lambda **kw: ExplodingClient())
    assert await sourcing.from_carrefour_promotions("anything") is None


async def test_an_image_too_small_to_composite_is_a_miss(monkeypatch):
    class FakeResponse:
        def __init__(self, payload=None, content=None):
            self._payload, self.content = payload, content or b""

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def get(self, url, params=None, follow_redirects=False):
            if params:
                return FakeResponse(payload=FEED)
            return FakeResponse(content=_png(size=(120, 120)))

    monkeypatch.setattr(sourcing.httpx, "AsyncClient", lambda **kw: FakeClient())
    assert await sourcing.from_carrefour_promotions("Ceafă de porc iberic Wau") is None


# --- ordering and provenance -----------------------------------------------------------


async def test_the_feed_wins_and_nothing_below_it_runs(monkeypatch):
    """A hit on the retailer's own feed must not also trigger a search or a render."""
    called = []

    async def feed(name, promo_date=None):
        return SourcedPackshot(
            image_bytes=_png(), source=PackshotSource.CARREFOUR, is_photograph=True, note="ok"
        )

    async def web(name):
        called.append("web")
        return None

    async def generated(name):
        called.append("generated")
        return None

    monkeypatch.setattr(sourcing, "from_carrefour_promotions", feed)
    monkeypatch.setattr(sourcing, "from_web_search", web)
    monkeypatch.setattr(sourcing, "generate_packshot", generated)

    result = await sourcing.source_packshot("Ceafă de porc iberic Wau")
    assert result.source == PackshotSource.CARREFOUR
    assert called == [], "lower rungs must not run once the feed has answered"


async def test_generation_is_the_last_resort_and_is_marked_as_not_a_photograph(monkeypatch):
    order = []

    async def feed(name, promo_date=None):
        order.append("feed")
        return None

    async def web(name):
        order.append("web")
        return None

    async def generated(name):
        order.append("generated")
        return SourcedPackshot(
            image_bytes=_png(),
            source=PackshotSource.GENERATED,
            is_photograph=False,
            note=sourcing.GENERATED_NOTE,
        )

    monkeypatch.setattr(sourcing, "from_carrefour_promotions", feed)
    monkeypatch.setattr(sourcing, "from_web_search", web)
    monkeypatch.setattr(sourcing, "generate_packshot", generated)

    result = await sourcing.source_packshot("Produs inexistent 500g")
    assert order == ["feed", "web", "generated"], "the cascade must run in order"
    assert result.source == PackshotSource.GENERATED
    assert result.is_photograph is False
    assert result.requires_review is True
    assert "not a photograph" in result.note


async def test_one_rung_raising_does_not_sink_the_cascade(monkeypatch):
    async def feed(name, promo_date=None):
        raise RuntimeError("feed exploded")

    async def web(name):
        return SourcedPackshot(
            image_bytes=_png(), source=PackshotSource.WEB, is_photograph=True, note="web"
        )

    monkeypatch.setattr(sourcing, "from_carrefour_promotions", feed)
    monkeypatch.setattr(sourcing, "from_web_search", web)
    result = await sourcing.source_packshot("anything")
    assert result.source == PackshotSource.WEB


async def test_a_sourced_packshot_arrives_keyed(monkeypatch):
    """Whatever rung supplies it, stage 8 must never be handed a background to paste."""

    async def feed(name, promo_date=None):
        product = Image.new("RGB", (900, 900), (255, 255, 255))
        product.paste(Image.new("RGB", (400, 400), (180, 30, 40)), (250, 250))
        buf = io.BytesIO()
        product.save(buf, format="PNG")
        return SourcedPackshot(
            image_bytes=buf.getvalue(),
            source=PackshotSource.CARREFOUR,
            is_photograph=True,
            note="ok",
        )

    monkeypatch.setattr(sourcing, "from_carrefour_promotions", feed)
    result = await sourcing.source_packshot("anything")

    keyed = Image.open(io.BytesIO(result.image_bytes)).convert("RGBA")
    assert keyed.split()[3].getpixel((0, 0)) < 40, "the white sweep must have been keyed out"
    assert max(keyed.size) < 600, "and the result trimmed to the product"


@pytest.mark.parametrize(
    ("source", "expected_review"),
    [
        (PackshotSource.CARREFOUR, False),
        (PackshotSource.WEB, True),
        (PackshotSource.GENERATED, True),
    ],
)
def test_only_the_retailers_own_asset_skips_review(source, expected_review):
    packshot = SourcedPackshot(
        image_bytes=b"", source=source, is_photograph=source != PackshotSource.GENERATED, note=""
    )
    assert packshot.requires_review is expected_review


# --- the feed as a catalog -------------------------------------------------------------


def _feed_client(monkeypatch, fetches: list, payload=FEED):
    """Patch httpx so the feed answers from `payload` and every fetch is counted."""

    class FakeResponse:
        def __init__(self, payload=None, content=None):
            self._payload, self.content = payload, content or b""

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def get(self, url, params=None, follow_redirects=False):
            if params:
                fetches.append(params.get("promoDate"))
                return FakeResponse(payload=payload)
            return FakeResponse(content=_png())

    monkeypatch.setattr(sourcing.httpx, "AsyncClient", lambda **kw: FakeClient())


async def test_the_weekly_feed_is_downloaded_once_for_many_products(monkeypatch):
    """The feed is one document per week. A brief naming three products used to download it
    three times; the whole catalog arrives in the first response."""
    fetches: list = []
    _feed_client(monkeypatch, fetches)

    for name in ("Ceafă de porc iberic Wau", "Ceafă de porc marinată", "Ceafă de porc iberic"):
        await sourcing.promotion_for(name)

    assert len(fetches) == 1, "the cached feed must serve every product after the first"


async def test_concurrent_lookups_do_not_stampede_the_feed(monkeypatch):
    """A brief resolves its products concurrently, so they all miss an empty cache at once."""
    fetches: list = []
    _feed_client(monkeypatch, fetches)

    await asyncio.gather(*(sourcing.promotion_for("Ceafă de porc iberic Wau") for _ in range(5)))
    assert len(fetches) == 1


async def test_promotion_for_reads_the_offer_without_downloading_an_image(monkeypatch):
    fetches: list = []
    _feed_client(monkeypatch, fetches)

    promotion = await sourcing.promotion_for("Ceafă de porc iberic fără os feliată Wau per 100g")

    assert promotion["sku"] == "24504876"
    assert promotion["price"] == 7.99
    assert promotion["old_price"] == 9.29
    assert promotion["discount"] == "-13%"
    assert promotion["is_afg"] is True
    assert promotion["captured_for"], "the day the figures were read must travel with them"


async def test_an_unreachable_feed_is_not_retried_for_every_product(monkeypatch):
    """An outage must cost one timeout for the brief, not one per product."""
    attempts: list = []

    class ExplodingClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def get(self, *a, **kw):
            attempts.append(1)
            raise ConnectionError("feed down")

    monkeypatch.setattr(sourcing.httpx, "AsyncClient", lambda **kw: ExplodingClient())

    assert await sourcing.promotion_for("anything") is None
    assert await sourcing.promotion_for("anything else") is None
    assert len(attempts) == 1


# --- how long a price may be trusted ---------------------------------------------------


def test_a_promotion_inside_its_window_is_current():
    promotion = {
        "promotion_start": "2026-07-22T00:00:00",
        "promotion_end": "2026-07-28T23:59:00",
    }
    assert sourcing.promotion_is_current(promotion, on=date(2026, 7, 25)) is True
    assert sourcing.promotion_is_current(promotion, on=date(2026, 7, 28)) is True


def test_last_weeks_price_is_not_current():
    """The packshot stays right for as long as the product exists; the price does not. A
    brief re-run after the promotion closes must typeset no price rather than a stale one."""
    promotion = {
        "promotion_start": "2026-07-22T00:00:00",
        "promotion_end": "2026-07-28T23:59:00",
    }
    assert sourcing.promotion_is_current(promotion, on=date(2026, 7, 29)) is False
    assert sourcing.promotion_is_current(promotion, on=date(2026, 7, 21)) is False


def test_an_undated_row_is_current_only_on_the_day_it_was_read():
    """Some feed rows carry no validity dates. They can be vouched for on the day they were
    published and not one day further."""
    promotion = {"price": 2.49, "captured_for": "2026-07-25"}
    assert sourcing.promotion_is_current(promotion, on=date(2026, 7, 25)) is True
    assert sourcing.promotion_is_current(promotion, on=date(2026, 7, 26)) is False


def test_no_promotion_is_never_current():
    assert sourcing.promotion_is_current(None) is False
    assert sourcing.promotion_is_current({}) is False


# --- the packaging question is asked once ------------------------------------------------


class _Classifier:
    """Stands in for the packaging-identity model call, recording what it was asked."""

    def __init__(self, verdict: bool = True, fail: bool = False):
        self.verdict = verdict
        self.fail = fail
        self.asked: list[str] = []

    def install(self, monkeypatch) -> None:
        import services.gemini_client as gemini_client
        import services.gemini_text as gemini_text

        classifier = self

        class Verdict:
            identified_by_packaging = classifier.verdict
            reason = "recorded by the fake classifier"

        class Models:
            async def generate_content(self, **kwargs):
                classifier.asked.append(kwargs["contents"])
                if classifier.fail:
                    raise RuntimeError("classifier unavailable")
                return "response"

        class Client:
            aio = type("Aio", (), {"models": Models()})

        # `gemini_enabled` is derived from the key and the stub flag, so it is those that
        # have to move — the property itself has no setter.
        monkeypatch.setattr(sourcing.settings, "use_stub_gemini", False)
        monkeypatch.setattr(sourcing.settings, "gemini_api_key", "test-key")
        monkeypatch.setattr(gemini_client, "get_client", lambda: Client())
        monkeypatch.setattr(gemini_text, "_parse", lambda response, schema: Verdict)


@pytest.fixture(autouse=True)
def _forget_packaging_answers():
    """The cache below outlives a test by design, so each one starts from nothing."""
    sourcing.clear_packaging_identity_cache()
    yield
    sourcing.clear_packaging_identity_cache()


async def test_the_packaging_question_is_asked_once_per_product(monkeypatch):
    """Whether a product is known by its pack is a fact about the product, not about the
    week. It was being asked twice in every composition that reached rung 3 — once here to
    decide whether generating a depiction was worth it at all, and once again by
    `pipeline._worth_compositing` to decide whether to composite the one it got. Those are
    the same question about the same name, and the second is a model round-trip the render
    sits waiting on.
    """
    classifier = _Classifier(verdict=True)
    classifier.install(monkeypatch)

    assert await sourcing.is_identified_by_packaging("Detergent Ariel 1,1 L") is True
    assert await sourcing.is_identified_by_packaging("Detergent Ariel 1,1 L") is True
    assert len(classifier.asked) == 1, "the same product was classified twice"

    # Keyed on the product, not on the exact string: the pipeline asks with the brief's
    # spelling and the cascade with the feed's.
    assert await sourcing.is_identified_by_packaging("detergent ariel 1,1 l") is True
    assert len(classifier.asked) == 1

    # A different product is still a different question.
    assert await sourcing.is_identified_by_packaging("Telemea de vacă Delaco 400 g") is True
    assert len(classifier.asked) == 2


async def test_a_failed_classification_is_not_remembered(monkeypatch):
    """It fails open so an outage cannot stop the cascade — but False then means "nobody
    answered", not "this product is known by its contents". Recorded, one timeout would
    mislabel the product for the life of the process."""
    classifier = _Classifier(fail=True)
    classifier.install(monkeypatch)

    assert await sourcing.is_identified_by_packaging("Detergent Ariel 1,1 L") is False
    assert await sourcing.is_identified_by_packaging("Detergent Ariel 1,1 L") is False
    assert len(classifier.asked) == 2, "a fail-open answer was cached as if it were a verdict"
