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
    assert g.status_code == 200 and len(g.content) < 1_000_000
    assert client.get("/api/graph/pic/talent:inna").headers["content-type"].startswith("image/")
    assert client.get("/api/graph/node/brand:nu-exista").status_code == 404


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
    # persisted: a reopened session gets its workflow and talents back
    s = client.get(f"/api/agent/sessions/{sid}").json()
    assert s["talents"][0]["id"] == "talent:selly" and s["messages"][-1]["role"] == "assistant"
