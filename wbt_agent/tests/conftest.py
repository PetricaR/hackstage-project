import pytest

from wbt_agent.workflow import empty_workflow


class FakeState(dict):
    pass


class FakeSession:
    id = "sess-test"


class FakeToolContext:
    """The bits of ADK's ToolContext the tools use."""

    def __init__(self, wf=None):
        self.state = FakeState({"wbt": wf or empty_workflow()})
        self.function_call_id = "fc-1"
        self.session = FakeSession()


@pytest.fixture
def ctx():
    return FakeToolContext()


@pytest.fixture(autouse=True)
def _tmp_dirs(tmp_path, monkeypatch):
    from wbt_agent import config

    monkeypatch.setattr(config, "SESSIONS_DIR", tmp_path / "sessions")
    monkeypatch.setattr(config, "EXPORTS_DIR", tmp_path / "sessions" / "exports")
