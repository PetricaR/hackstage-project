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
    monkeypatch.setattr(config, "YT_CACHE_DIR", tmp_path / "youtube_cache")
    monkeypatch.setattr("services.instagram_discovery.VAR", tmp_path / "var")
    monkeypatch.setattr(config, "PROSPECTS_DIR", tmp_path / "prospects")
    monkeypatch.setattr(config, "FEEDBACK_DIR", tmp_path / "feedback")
    monkeypatch.setattr(config, "BQ_CACHE_DIR", tmp_path / "bq_cache")
    monkeypatch.setattr(config, "BQ_ENABLED", False)
    monkeypatch.setattr("services.radar_prefilter.gemini_ask", lambda prompt: None)  # no model in tests
    monkeypatch.setattr(config, "TOKENS_DIR", tmp_path / "tokens")
