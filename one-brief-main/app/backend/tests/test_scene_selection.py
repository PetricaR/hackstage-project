"""Which of the layout renders is kept, and when the loop stops paying for another.

Stage 7 renders up to `scene_max_attempts` times and keeps one. What "best" means was a
single quality score, and that let a render whose headline read DIN FIECECARE instead of DIN
FIECARE win on the strength of its background — the misprint went into the composite and out
the other end.

A render is the most expensive thing the pipeline does, so what it takes to stop the loop
matters as much as what it takes to win it: a clean copy deck and a decent score is enough,
and a copy defect is worth re-rendering for however well the frame scores otherwise.
"""

import pytest

from schemas.ai import AnchorSchema, CopyDeckSchema, VisualQualityCheckSchema
from services import pipeline


class Recorder:
    """Stands in for the image model and the scene reviewer."""

    def __init__(self, verdicts):
        self.verdicts = list(verdicts)
        self.rendered = []

    async def generate_scene(self, prompt, reference_images, logo_image=None, **kwargs):
        self.rendered.append(prompt)
        return f"render-{len(self.rendered)}".encode()

    async def verify_scene(self, scene_bytes, deck, slot, **kwargs):
        return self.verdicts[len(self.rendered) - 1]


def verdict(score, copy_defects=(), passed=False):
    issues = list(copy_defects) or (["a layout note"] if not passed else [])
    return VisualQualityCheckSchema(
        passed=passed, score=score, issues=issues, copy_defects=list(copy_defects)
    )


@pytest.fixture
def live(monkeypatch):
    # `gemini_enabled` is derived, so the two fields it reads are what get set.
    monkeypatch.setattr(pipeline.settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(pipeline.settings, "use_stub_gemini", False)

    def install(recorder, budget=None):
        """The verdicts a test supplies are the renders it is willing to pay for.

        The budget is a setting, so pinning it here is what keeps these tests about which
        render is kept rather than about what the deployment happens to allow.
        """
        monkeypatch.setattr(
            pipeline.settings, "scene_max_attempts", budget or len(recorder.verdicts)
        )
        monkeypatch.setattr(pipeline.gemini_image, "generate_scene", recorder.generate_scene)
        monkeypatch.setattr(pipeline.gemini_vision, "verify_scene", recorder.verify_scene)
        return recorder

    return install


DECK = CopyDeckSchema(headline_lines=["BAZA PENTRU CINELE"], footer_line="Descoperă")
SLOT = AnchorSchema(x=0.14, y=0.27, width=0.72, height=0.40)


async def _render(recorder):
    return await pipeline._render_scene("prompt", [], None, "1:1", DECK, SLOT)


async def test_a_clean_render_beats_a_better_looking_misprint(live):
    """The exact case that shipped: the later render scored higher and spelled the headline
    wrong."""
    recorder = live(Recorder([
        verdict(5),
        verdict(8, copy_defects=["'DIN FIECECARE' is misspelled; the deck reads 'DIN FIECARE'"]),
    ]))

    chosen, attempts = await _render(recorder)

    assert chosen == b"render-1", "the highest-scoring render with no copy defect wins"
    assert len(attempts) == 2
    assert attempts[1]["copy_defects"]


async def test_score_still_decides_between_equally_clean_renders(live):
    # Both below the accept threshold, so neither stops the loop and the choice is the
    # ranking's alone.
    recorder = live(Recorder([verdict(4), verdict(7)]))

    chosen, _ = await _render(recorder)

    assert chosen == b"render-2"


async def test_the_least_misprinted_render_wins_when_none_are_clean(live):
    recorder = live(Recorder([
        verdict(9, copy_defects=["a", "b"]),
        verdict(3, copy_defects=["a"]),
    ]))

    chosen, _ = await _render(recorder)

    assert chosen == b"render-2", "fewer defects outranks a higher score"


async def test_a_passing_render_stops_the_loop(live):
    recorder = live(Recorder([verdict(10, passed=True), verdict(2)]))

    chosen, attempts = await _render(recorder)

    assert chosen == b"render-1"
    assert len(attempts) == 1, "no render is paid for after one passes"


async def test_a_clean_deck_and_a_good_score_are_enough_to_stop(live):
    """The reviewer fails a render for anything it can fault. Re-rendering for a note about
    the gradient buys a fresh sample, not a better one — so it does not."""
    recorder = live(Recorder([
        verdict(pipeline.SCENE_ACCEPT_SCORE),
        verdict(10, passed=True),
    ]))

    chosen, attempts = await _render(recorder)

    assert chosen == b"render-1"
    assert len(attempts) == 1
    assert attempts[0]["accepted"] is True


async def test_a_copy_defect_is_always_worth_another_render(live):
    """However well the frame scores otherwise. A misprint is a misprint at 10 out of 10."""
    recorder = live(Recorder([
        verdict(10, copy_defects=["'PRET' is missing its diacritic"]),
        verdict(9, passed=True),
    ]))

    chosen, attempts = await _render(recorder)

    assert chosen == b"render-2"
    assert len(attempts) == 2


async def test_no_more_renders_are_paid_for_than_the_budget(live):
    recorder = live(Recorder([verdict(2) for _ in range(6)]), budget=2)

    _, attempts = await _render(recorder)

    assert len(attempts) == 2
    assert len(recorder.rendered) == 2, "a render nobody asked for is a minute and a fee"


async def test_the_kept_render_is_the_one_marked_kept(live):
    """Stage 8 reads the reviewer's verdict off the kept attempt to decide whether the
    reserved slot is still free, so `kept` has to point at the render that was returned —
    not at the last one attempted."""
    recorder = live(Recorder([
        verdict(6),
        verdict(3, copy_defects=["a misprint"]),
    ]))

    chosen, attempts = await _render(recorder)

    assert chosen == b"render-1"
    assert [a.get("kept", False) for a in attempts] == [True, False]


async def test_the_findings_are_fed_back_into_the_next_render(live):
    recorder = live(Recorder([
        verdict(5, copy_defects=["'PRET' is missing its diacritic"]),
        verdict(9, passed=True),
    ]))

    await _render(recorder)

    assert "CORRECTIONS TO THE PREVIOUS ATTEMPT" in recorder.rendered[1]
    assert "missing its diacritic" in recorder.rendered[1]
