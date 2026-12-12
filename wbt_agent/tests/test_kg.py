"""The knowledge-graph index, on the real graph export."""
from wbt_agent.kg import get_kg


def test_resolve_ignores_diacritics_and_case():
    kg = get_kg()
    assert kg.resolve("Coca Cola", "brand") == "brand:coca-cola"
    assert kg.resolve("Rareș Mariș", "talent") == "talent:rares-maris"
    assert kg.resolve("nimic-de-felul-asta", "brand") is None


def test_competitors_exclude_own_group():
    kg = get_kg()
    comps = kg.competitors("brand:coca-cola")
    assert "brand:pepsi" in comps
    assert "brand:fanta" not in comps  # same group: The Coca-Cola Company


def test_exclusivity_catches_known_conflict():
    kg = get_kg()
    res = kg.check_exclusivity(["Alina Ceusan"], "Motivi")["results"][0]
    assert res["status"] == "conflict"
    assert any(c["brand"] == "H&M" for c in res["conflicts"])


def test_old_competitor_tie_is_warning_not_conflict():
    kg = get_kg()
    res = kg.check_exclusivity(["Costi Max"], "Coca-Cola")["results"][0]
    assert res["status"] == "warning"  # Pepsi 2022, outside the window
    assert not res["conflicts"]


def test_match_talents_explains_and_excludes_conflicts():
    kg = get_kg()
    res = kg.match_talents(brand="Coca-Cola", k=6)
    names = [t["name"] for t in res["talents"]]
    assert names[0] == "Selly"
    assert all(t["wbt"] for t in res["talents"])
    assert all(t["reasons"] and 0 <= t["score"] <= 1 for t in res["talents"])
    assert "Mario Fresh" in [x["name"] for x in res["excluded_conflicts"]]  # Pepsi 2025
    assert "Mario Fresh" not in names
    # talents without any brand history never make the list
    assert res["wbt_roster_without_history"] > 0


def test_missing_audience_renormalizes_weights():
    kg = get_kg()
    res = kg.match_talents(brand="Coca-Cola", k=10)
    no_aud = [t for t in res["talents"] if not t["audience"]]
    assert no_aud, "expected at least one talent without audience data"
    for t in no_aud:
        assert "audienta" not in t["components"]
        assert abs(sum(t["weights"].values()) - 1) < 1e-9


def test_ui_payload_has_no_pictures():
    p = get_kg().ui_payload()
    assert len(p["nodes"]) == 490 and len(p["edges"]) == 1061
    assert "pics" not in p


def test_category_names_are_matched_loosely_and_never_crash():
    from wbt_agent.kg import get_kg
    from wbt_agent.tools.graph_tools import match_talents

    kg = get_kg()
    assert kg.resolve_category("beauty", None) == ("Beauty & personal care", None)
    assert kg.resolve_category("Cosmetics", None) == ("Beauty & personal care", "cosmetics")
    assert kg.resolve_category(None, "bank") == ("Finance", "bank")
    assert match_talents(category="beauty")["talents"]
    assert match_talents(category="xyz")["status"] == "error"
    empty = match_talents(category="NGO", roster="wbt")
    assert empty["status"] == "success" and "excluded_conflicts" in empty
