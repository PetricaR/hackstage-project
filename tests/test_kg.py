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


def test_competitor_tie_without_a_year_is_unverified():
    kg = get_kg()
    res = kg.check_exclusivity(["Irina Rimes", "INNA"], "OPPO")["results"]
    irina, inna = res
    assert irina["status"] == "unverified" and not irina["conflicts"]
    assert [c["brand"] for c in irina["undated"]] == ["Huawei"]
    assert [c["brand"] for c in irina["older_or_same_group"]] == ["Samsung"]  # 2018: dated, so only history
    assert inna["status"] == "conflict"  # a recent competitor still decides
    top = next(t for t in kg.match_talents(brand="OPPO")["talents"] if t["name"] == "Irina Rimes")
    assert top["exclusivity"]["status"] == "unverified" and top["exclusivity"]["undated"]
    tid = kg.resolve("Irina Rimes", "talent")
    assert kg.check_creator("OPPO", [], tid)["verdict"] == "unverified"
    assert kg.check_creator("OPPO", [{"brand_id": "brand:samsung", "year": kg.ref_year}], tid)["verdict"] == "conflict"
    every = kg.check_creator_all([], tid)
    assert every["n_unverified"] > 0 and "Huawei" in [g["brand"] for g in every["undated"]]
    assert all(g["last_year"] for g in every["older"])


def test_audit_says_when_the_brand_is_a_wbt_client():
    kg = get_kg()
    client = kg.audit_brand("OPPO")["wbt_client"]
    assert client["last_seen"] == "2026-07-18" and client["confidence"] == "medium"
    assert kg.audit_brand("Samsung")["wbt_client"] is None


def test_match_talents_explains_and_excludes_conflicts():
    kg = get_kg()
    res = kg.match_talents(brand="Coca-Cola", k=6)
    names = [t["name"] for t in res["talents"]]
    assert "Selly" in names[:3]  # the top spot moves with the data (Irina Rimes 0.791 vs Selly 0.785 on 13 Dec)
    assert all(t["wbt"] for t in res["talents"])
    assert all(t["reasons"] and 0 <= t["score"] <= 1 for t in res["talents"])
    assert "Mario Fresh" in [x["name"] for x in res["excluded_conflicts"]]  # Pepsi 2025
    assert "Mario Fresh" not in names
    # talents without any brand history never make the list
    assert res["wbt_roster_without_history"] > 0


def test_missing_audience_renormalizes_weights():
    kg = get_kg()
    res = kg.match_talents(brand="Lidl", k=100, roster="all")
    no_aud = [t for t in res["talents"] if not t["audience"]]
    assert no_aud, "expected at least one talent without audience data"
    for t in no_aud:
        assert "audienta" not in t["components"]
        assert abs(sum(t["weights"].values()) - 1) < 1e-9


def test_ui_payload_has_no_pictures():
    p = get_kg().ui_payload()
    kg = get_kg()
    assert len(p["nodes"]) == len(kg.nodes) > 2000 and len(p["edges"]) == len(kg.edges) > 6000
    assert "pics" not in p


def test_reference_year_ignores_future_awards():
    kg = get_kg()
    assert any((e["p"].get("year_max") or 0) > kg.ref_year for e in kg.edges if e["pred"] == "WON_AWARD")
    assert kg.ref_year == int(kg.meta["as_of"][:4])


def test_pagerank_is_read_from_the_nodes():
    kg = get_kg()
    assert kg.talent_profile("Selly")["pagerank"] > 0
    assert any(t["components"]["pagerank"] > 0 for t in kg.match_talents(brand="Coca-Cola")["talents"])


def test_audit_does_not_list_people_as_agencies():
    kg = get_kg()
    assert all(not a["id"].startswith("person:") for a in kg.audit_brand("Coca-Cola")["agencies"])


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


def test_creator_conflict_from_posts_and_graph():
    kg = get_kg()
    ties = [{"brand_id": "brand:pepsi", "year": kg.ref_year, "videos": 2},
            {"brand_id": "brand:fanta", "year": kg.ref_year},  # same group as Coca-Cola: a note, not a conflict
            {"brand_id": "brand:coca-cola", "year": kg.ref_year},  # the brand itself
            {"brand_id": "brand:nu-exista", "year": kg.ref_year}]  # not in the graph: ignored
    res = kg.check_creator("Coca-Cola", ties)
    assert res["verdict"] == "conflict"
    assert [c["brand"] for c in res["from_posts"]["conflicts"]] == ["Pepsi"]
    assert res["from_posts"]["conflicts"][0]["videos"] == 2
    assert [c["brand"] for c in res["from_posts"]["same_group"]] == ["Fanta"]
    assert res["from_posts"]["brands_read"] == 3 and res["from_graph"] is None


def test_creator_old_competitor_is_warning_and_graph_ties_count():
    kg = get_kg()
    res = kg.check_creator("Coca-Cola", [{"brand_id": "brand:pepsi", "year": kg.ref_year - 4}])
    assert res["verdict"] == "warning" and not res["from_posts"]["conflicts"]
    # A creator the graph already has: its own ties decide too (Alina Ceusan worked with H&M, a Motivi competitor).
    tid = kg.resolve("Alina Ceusan", "talent")
    res = kg.check_creator("Motivi", [], tid)
    assert res["verdict"] == "conflict" and res["from_graph"]["status"] == "conflict"
    assert kg.check_creator("brand inexistent", [])["status"] == "not_found"


def test_creator_checked_against_every_brand():
    kg = get_kg()
    res = kg.check_creator_all([{"brand_id": "brand:pepsi", "year": kg.ref_year}])
    assert res["verdict"] == "conflict" and res["brands_seen"] == ["Pepsi"]
    assert [c["brand"] for c in res["conflicts"]] == ["Pepsi"]
    # The same answer as asking brand by brand.
    assert {b["id"] for b in res["conflicts"][0]["blocks"]} == set(kg.competitors("brand:pepsi"))
    assert res["n_conflict"] == len(kg.competitors("brand:pepsi"))
    old = kg.check_creator_all([{"brand_id": "brand:pepsi", "year": kg.ref_year - 4}])
    assert old["verdict"] == "warning" and not old["conflicts"] and old["older"][0]["last_year"] == kg.ref_year - 4
    # Nothing seen is not "no conflict"; a talent of the graph brings its own ties.
    assert kg.check_creator_all([])["verdict"] == "unknown"
    res = kg.check_creator_all([], kg.resolve("Alina Ceusan", "talent"))
    assert res["verdict"] == "conflict" and any(b["name"] == "Motivi" for c in res["conflicts"] for b in c["blocks"])


def test_prospect_layer_stays_outside_the_graph():
    kg = get_kg()
    n_nodes, n_edges = len(kg.nodes), len(kg.edges)
    tid = kg.resolve("Alina Ceusan", "talent")
    layer = kg.prospect_layer([
        {"channel_id": "UCaaaaaaaaaaaaaaaaaaaaaa", "status": "nou", "name": "Nou",
         "brand_ties": [{"brand_id": "brand:pepsi", "year": 2025}, {"brand_id": "brand:pepsi", "year": 2026, "videos": 3}, {"brand_id": "brand:nu-exista", "year": 2026}]},
        {"channel_id": "alina", "platform": "instagram", "status": "contactat", "graph_talent": tid},
        {"channel_id": "UCbbbbbbbbbbbbbbbbbbbbbb", "status": "nou"},  # name blanked after 30 days, no ties
    ])
    a, b, c = layer["nodes"]
    assert a["id"] == "prospect:yt:UCaaaaaaaaaaaaaaaaaaaaaa" and a["anchors"] == ["brand:pepsi"]
    assert [e for e in layer["edges"] if e["s"] == a["id"]] == [{"s": a["id"], "o": "brand:pepsi", "pred": "SEEN_WITH", "year": 2026, "videos": 4}]
    assert b["id"] == "prospect:ig:alina" and b["anchors"] == [tid] and b["talent"] == tid
    assert c["name"] == "UCbbbbbbbbbbbbbbbbbbbbbb" and c["anchors"] == []
    assert layer["unplaced"] == 1
    assert (len(kg.nodes), len(kg.edges)) == (n_nodes, n_edges)
