"""Dossiers and the export routes."""
from fastapi.testclient import TestClient

from wbt_agent import app as app_module
from wbt_agent import dossier
from wbt_agent.tools.report_tools import export_report, open_dossier


def test_campaign_dossier_has_the_research_and_the_facts():
    d = dossier.campaign_dossier("MMB26-AVON-COLORUP")
    titles = [c["title"] for c in d["chapters"]]
    assert titles[:3] == ["Rezumat", "Echipa", "Eficiență"] and "Cercetarea campaniei" in titles
    research = next(c for c in d["chapters"] if c["id"] == "cercetare")["markdown"]
    assert not research.startswith("# ")  # the report's own title is dropped, headings move down
    assert "#node=talent:irina-rimes" in next(c for c in d["chapters"] if c["id"] == "echipa")["markdown"]
    assert "#node=" not in dossier.to_markdown(d)


def test_brand_dossier_lists_campaigns_with_their_verdict():
    d = dossier.brand_dossier("Lidl")
    camp = next(c for c in d["chapters"] if c["id"] == "campanii")["markdown"]
    assert "#node=campaign:let-us-cook" in camp and "dovezi insuficiente" in camp
    assert dossier.brand_dossier("nu-exista-brandul") is None


def test_open_dossier_sends_the_panel_and_the_graph_focus():
    res = open_dossier(campaign="MMB26-LIDL-COOK")
    assert res["_ui"]["dossier"] == {"kind": "campaign", "id": "MMB26-LIDL-COOK", "title": res["title"]}
    assert res["_ui"]["graph_focus"]["primary"] == ["campaign:let-us-cook"]
    assert open_dossier(campaign="NU-EXISTA")["status"] == "not_found"


def test_routes_serve_dossier_and_exports(ctx):
    client = TestClient(app_module.app)
    r = client.get("/api/dossier/campaign/MMB26-LIDL-COOK")
    assert r.status_code == 200 and r.json()["chapters"]
    md = client.get("/api/dossier/brand/brand:lidl?format=md")
    assert md.status_code == 200 and md.text.startswith("# Lidl")
    assert client.get("/api/dossier/other/x").status_code == 404
    assert client.get("/api/dossier/asset/..%2F..%2Fetc/passwd.png").status_code == 404
    res = export_report("MMB26-LIDL-COOK", tool_context=ctx)
    page = client.get(res["pdf_url"])
    assert page.status_code == 200 and page.headers["content-type"].startswith("text/html")
    assert "default-src 'none'" in page.headers["content-security-policy"]
    assert client.get(res["deck_url"]).json()["theme"] == "wbt"
    assert client.get("/api/exports/..%2Fsecret.html").status_code == 404
