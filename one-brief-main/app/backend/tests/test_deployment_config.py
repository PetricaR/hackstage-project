"""Whether this process is allowed to serve, given how it was configured.

There is one question here and it is not about convenience. With no API key `gemini_enabled` is
false and every stage calls `services.stub`, so the app returns campaign visuals made of
placeholder artwork carrying invented prices — through the same endpoints, with the same shapes,
at the same speed. Nothing downstream can tell the difference, `/api/health` reported
`status: "ok"`, and the Dockerfile's HEALTHCHECK asserts that 200 and nothing else, so Docker and
Cloud Run both called a keyless revision healthy.

That is survivable in development, where offline stub mode is the point. In a deployment it is
the worst failure this app has: it typesets prices into advertising and it looks like it worked.

So stubs have to be asked for. `USE_STUB_GEMINI=true` is honoured anywhere. A missing key with no
such request is a misconfiguration, and in a deployment the process refuses to start — a revision
that fails to deploy is found by whoever deployed it.
"""

import pytest

from core.config import Settings

#: `Settings` reads `.env` by default, and the developer machine running this suite has one with
#: a real key in it — which would make every case below pass for the wrong reason.
LIVE = {"gemini_api_key": "AIza-not-a-real-key", "use_stub_gemini": False}
NO_KEY = {"gemini_api_key": "", "use_stub_gemini": False}
ASKED_FOR_STUBS = {"gemini_api_key": "", "use_stub_gemini": True}


def settings(**overrides) -> Settings:
    return Settings(_env_file=None, **overrides)


@pytest.mark.parametrize("env", ["production", "prod", "staging", "PRODUCTION", " Production "])
def test_a_deployment_without_a_key_refuses_to_start(env):
    problem = settings(env=env, **NO_KEY).misconfigured

    assert problem, f"ENV={env!r} with no key was allowed to serve stub artwork"
    # The message has to be actionable from inside a container, where the obvious fix is wrong:
    # there is no .env in the image, `app/.dockerignore` excludes `**/.env`.
    assert "GEMINI_API_KEY" in problem
    assert "USE_STUB_GEMINI" in problem
    assert "no .env in the image" in problem


@pytest.mark.parametrize("env", ["development", "dev", "test", "local", ""])
def test_development_without_a_key_still_runs(env):
    """A fresh checkout with no .env has to start, or offline stub mode is not a mode."""
    assert settings(env=env, **NO_KEY).misconfigured is None


def test_stubs_are_allowed_anywhere_when_they_are_asked_for():
    """`USE_STUB_GEMINI=true` is a choice, and the choice is honoured in a deployment too."""
    for env in ("production", "development"):
        assert settings(env=env, **ASKED_FOR_STUBS).misconfigured is None
        assert settings(env=env, **ASKED_FOR_STUBS).gemini_enabled is False

    # Even with a key present — the flag wins, which is what makes it usable for a demo.
    stubbed = settings(env="production", gemini_api_key="AIza-x", use_stub_gemini=True)
    assert stubbed.misconfigured is None
    assert stubbed.gemini_enabled is False


def test_a_configured_deployment_serves_live():
    live = settings(env="production", **LIVE)
    assert live.misconfigured is None
    assert live.gemini_enabled is True


def test_the_env_field_is_actually_read():
    """`extra="ignore"` silently discards anything not declared.

    `ENV=production` was already being set in `app/docker-compose.yml` and in `.env`, and was
    going nowhere — there was no field for it, so the setting that decides how hard a missing key
    fails could not have been read.
    """
    assert "env" in Settings.model_fields
    assert settings(env="production").is_production is True
    assert settings(env="development").is_production is False


async def test_health_reports_which_kind_of_process_this_is(client):
    """`gemini: stub` is not a detail — it means nothing this process returns is real.

    Reported under `status: "ok"`, which is why it needs `env` beside it: the pair is the answer.
    Stub in development is the offline mode; stub in production is either deliberate or a
    deployment that `misconfigured` should have stopped.
    """
    body = (await client.get("/api/health")).json()

    assert body["status"] == "ok"
    assert body["gemini"] == "stub", "the suite runs on stubs — conftest sets that"
    assert "env" in body, "no way to tell a stub deployment from stub development"
