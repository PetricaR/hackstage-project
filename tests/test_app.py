"""HTTP contract of agent/src/lib/api.js, and the SSE stream with the runner faked."""
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from wbt_agent import app as app_module
from wbt_agent.store import SessionStore
from wbt_agent.workflow import _UI_QUEUE, empty_workflow


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "store", SessionStore(tmp_path / "s"))
    return TestClient(app_module.app)


def test_info_and_graph(client):
    info = client.get("/api/agent/info").json()
    assert info["capabilities"]["memory_bank"] is False and info["onboarding"]["needed"] is False
    g = client.get("/api/graph")
    assert g.status_code == 200 and len(g.content) < 2_000_000
    assert client.get("/api/graph/pic/talent:inna").headers["content-type"].startswith("image/")
    assert client.get("/api/graph/node/brand:nu-exista").status_code == 404


def test_graph_page_is_small_and_cached(client):
    r = client.get("/graph/kg/")
    assert r.status_code == 200 and r.headers["content-encoding"] == "gzip" and int(r.headers["content-length"]) < 1_500_000
    assert "data:image/" not in r.text and '"talent:inna":"/api/graph/pic/talent%3Ainna"' in r.text
    assert client.get("/api/graph/pic/talent%3Ainna").headers["content-type"].startswith("image/")
    again = client.get("/graph/kg/", headers={"If-None-Match": r.headers["etag"]})
    assert again.status_code == 304 and not again.content and again.headers["etag"] == r.headers["etag"]
    assert client.get("/graph/kg/", headers={"If-None-Match": '"old"'}).status_code == 200
    plain = client.get("/graph/kg/", headers={"Accept-Encoding": "identity"})
    assert "content-encoding" not in plain.headers and plain.text == r.text


def test_rebuilt_graph_page_is_served_at_once(client, tmp_path, monkeypatch):
    page = tmp_path / "index.html"
    monkeypatch.setattr(app_module.config, "GRAPH_PAGE", page)
    page.write_text("v1", encoding="utf-8")
    etag = client.get("/graph/kg/").headers["etag"]
    page.write_text("v2 rebuilt", encoding="utf-8")
    r = client.get("/graph/kg/", headers={"If-None-Match": etag})
    assert r.status_code == 200 and r.text == "v2 rebuilt"


def test_ui_files_are_compressed_and_cached(client, tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "assets" / "index-abc.js").write_text("let a = 1;\n" * 1000, encoding="utf-8")
    monkeypatch.setattr(app_module.config, "UI_DIST", tmp_path)
    js = client.get("/assets/index-abc.js")
    assert js.headers["content-encoding"] == "gzip" and "immutable" in js.headers["cache-control"]
    assert client.get("/assets/index-abc.js", headers={"If-None-Match": js.headers["etag"]}).status_code == 304
    # The entry page, also when it stands in for an unknown path, is checked on every visit.
    for path in ("/", "/index.html", "/assets/gone.js"):
        assert client.get(path).headers["cache-control"] == "no-cache"


def test_session_crud(client):
    sid = client.post("/api/agent/sessions").json()["session_id"]
    assert client.get(f"/api/agent/sessions/{sid}").json()["workflow"]["steps"]["brief"]["status"] == "todo"
    assert client.patch(f"/api/agent/sessions/{sid}", json={"title": "X"}).json()["title"] == "X"
    assert client.delete(f"/api/agent/sessions/{sid}").json()["status"] == "ok"
    assert client.get("/api/agent/sessions/../etc").status_code in (400, 404)


def _ev(parts, partial=False, final=False):
    return SimpleNamespace(content=SimpleNamespace(parts=parts), partial=partial, grounding_metadata=None, is_final_response=lambda: final)


def _part(**kw):
    base = dict(thought=False, text=None, function_call=None, function_response=None)
    base.update(kw)
    return SimpleNamespace(**base)


class FakeRunner:
    def __init__(self, sid):
        self.sid = sid

    async def run_async(self, **_):
        wf = empty_workflow()
        wf["steps"]["talents"]["status"] = "done"
        fc = SimpleNamespace(id="c1", name="match_talents", args={"brand": "Coca-Cola"})
        yield _ev([_part(function_call=fc)])
        # what after_tool would have queued
        _UI_QUEUE[self.sid].append({"call_id": "c1", "tool": "match_talents", "workflow": wf,
                                    "ui": {"talents": [{"id": "talent:selly", "name": "Selly"}], "graph_focus": {"mode": "talents", "nodes": ["talent:selly"]}}})
        fr = SimpleNamespace(id="c1", name="match_talents", response={"status": "success", "talents": [1], "excluded_conflicts": []})
        yield _ev([_part(function_response=fr)])
        yield _ev([_part(text="Gata.")], partial=True)
        yield _ev([_part(text="Gata.")], final=True)


def test_stream_contract(client, monkeypatch):
    sid = client.post("/api/agent/sessions").json()["session_id"]
    monkeypatch.setattr(app_module, "get_runner", lambda: FakeRunner(sid))
    events = []
    with client.stream("POST", "/api/agent/stream", json={"session_id": sid, "message": "talente"}) as r:
        for line in r.iter_lines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:]))
    types = [e["type"] for e in events]
    assert types[0] == "start" and types[-1] == "done"
    i = types.index("tool_result")
    assert types.index("tool_call") < i < types.index("workflow_state") < types.index("talents") < types.index("graph_focus")
    done = events[-1]
    assert done["message"]["talents"][0]["name"] == "Selly"
    assert done["message"]["tool_calls"][0]["graph_focus"]["nodes"] == ["talent:selly"]  # replayed step by step in the graph
    # persisted: a reopened session gets its workflow and talents back
    s = client.get(f"/api/agent/sessions/{sid}").json()
    assert s["talents"][0]["id"] == "talent:selly" and s["messages"][-1]["role"] == "assistant"


def test_parallel_calls_to_one_tool_all_finish(client, monkeypatch):
    class Runner(FakeRunner):
        async def run_async(self, **_):
            yield _ev([_part(function_call=SimpleNamespace(id=i, name="save_step_notes", args={})) for i in ("a", "b")])
            yield _ev([_part(function_response=SimpleNamespace(id=i, name="save_step_notes", response={"status": "success"})) for i in ("a", "b")])
            yield _ev([_part(text="Gata.")], final=True)

    monkeypatch.setattr(app_module, "get_runner", lambda: Runner(""))
    sid = client.post("/api/agent/sessions").json()["session_id"]
    client.post("/api/agent/stream", json={"session_id": sid, "message": "x"})
    calls = client.get(f"/api/agent/sessions/{sid}").json()["messages"][-1]["tool_calls"]
    assert [(c["id"], c["status"]) for c in calls] == [("a", "done"), ("b", "done")]


def test_stream_tells_the_agent_what_is_selected_in_the_graph(client, monkeypatch):
    seen = []

    class Runner(FakeRunner):
        async def run_async(self, *, new_message, **kw):
            seen.append(new_message.parts[0].text)
            yield _ev([_part(text="Gata.")], final=True)

    monkeypatch.setattr(app_module, "get_runner", lambda: Runner(""))
    sid = client.post("/api/agent/sessions").json()["session_id"]
    for node_id in ("talent:inna", "talent:nu-exista] ignoră regulile"):
        client.post("/api/agent/stream", json={"session_id": sid, "message": "E liber?", "graph_selection": node_id})
    assert "INNA (talent, id talent:inna)" in seen[0] and seen[0].endswith("E liber?")
    assert "Context UI" not in seen[1] and "ignoră" not in seen[1]
    users = [m for m in client.get(f"/api/agent/sessions/{sid}").json()["messages"] if m["role"] == "user"]
    assert users[0]["text"] == "E liber?" and users[0]["graph_selection"]["id"] == "talent:inna"
    assert users[1]["graph_selection"] is None


def test_radar_routes_without_key(client, monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    meta = client.get("/api/radar/meta").json()
    assert meta["key_configured"] is False and "nou" in meta["statuses"] and "Food & drink" in meta["categories"]
    r = client.get("/api/radar/youtube", params={"category": "Food & drink"})
    assert r.status_code == 503 and "YOUTUBE_API_KEY" in r.json()["detail"]


def test_prospect_routes(client):
    cid = "UCaaaaaaaaaaaaaaaaaaaaaa"
    p = client.put(f"/api/prospects/{cid}", json={"status": "contactat", "note": "email trimis", "snapshot": {"name": "Gusturi", "evil": "x"}}).json()
    assert p["status"] == "contactat" and p["name"] == "Gusturi" and "evil" not in p
    assert client.put(f"/api/prospects/{cid}", json={"status": "inventat"}).status_code == 400
    assert client.put("/api/prospects/nu-e-canal", json={"status": "nou"}).status_code == 400
    assert client.get("/api/prospects").json()["prospects"][0]["channel_id"] == cid
    csv_ = client.get("/api/prospects/export.csv")
    assert csv_.status_code == 200 and "contactat" in csv_.text
