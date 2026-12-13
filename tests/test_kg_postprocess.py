"""Graph evidence filters used when campaign tables are enriched from the existing graph."""
from pathlib import Path

from services.kg_postprocess import LISTING_URL_RE, GraphIndex


def _graph(evidence):
    g = GraphIndex(Path("/nonexistent/graph.json"))
    g.evidence = {"talent:a|WORKED_WITH|brand:b": evidence}
    return g


EDGE = {"s": "talent:a", "pred": "WORKED_WITH", "o": "brand:b", "p": {}}


def test_tag_or_unverified_evidence_is_not_a_partnership():
    g = _graph([{"evidence_level": "L4", "source_url": "https://www.instagram.com/p/x/"},
                {"evidence_level": "UNVERIFIED", "source_url": "https://example.com/a"}])
    assert g.independent(EDGE, "MMB26-X", weak=("L4", "L2", "UNVERIFIED")) is None
    assert g.independent(EDGE, "MMB26-X") is not None  # without `weak` both stay usable


def test_listing_pages_are_never_evidence():
    assert LISTING_URL_RE.search("https://www.thewoman.ro/noutati/page/78/")
    assert LISTING_URL_RE.search("https://crazyradio.ro/author/carmen-vasilescu/page/156")
    assert not LISTING_URL_RE.search("https://www.iqads.ro/articol/73845/cojo-lanseaza-melodia-latent")
    g = _graph([{"evidence_level": "L3", "source_url": "https://www.thewoman.ro/noutati/page/78/"},
                {"evidence_level": "L3", "source_url": "https://www.instagram.com/p/ok/", "valid_from": "2026-01-02"}])
    e = g.independent(EDGE, "MMB26-X")
    assert e["ev"]["source_url"].endswith("/p/ok/") and e["p"]["valid_from"] == "2026-01-02"
