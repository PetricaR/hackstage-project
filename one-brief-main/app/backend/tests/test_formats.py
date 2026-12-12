"""The house output-format standard — Google's asset spec, applied when a brief is silent."""

import pytest

from schemas.ai import BriefExtractionSchema
from services import formats
from services.gemini_image import aspect_for
from services.layout import reserved_slot


@pytest.mark.parametrize(
    ("stated", "expected"),
    [
        ("1:1", "1:1"),
        ("  16:9 ", "16:9"),
        ("Square", "1:1"),
        ("Story", "9:16"),
        ("Google Display banner", "1.91:1"),
        ("1200x628", "1.91:1"),
        # The placement, not the generic word inside it: an in-store display is a screen.
        ("In-store digital display", "16:9"),
        # The ratio is in there, just not on its own.
        ("Post social 1:1 pentru familii", "1:1"),
        ("Display digital în magazin, format 16:9", "16:9"),
        ("carrier pigeon", None),
        (None, None),
        # --- the retailer's own placements ---
        ("Hero desktop", "21:9"),
        ("Banner site", "21:9"),
        ("Banner pentru prima pagină a site-ului", "21:9"),
        # "banner site" beats "banner" on length, so the site hero is not read as Google's
        # display asset. The two are 1920x823 and 1200x628 — not a crop of one another.
        ("banner site pentru homepage", "21:9"),
        ("Google Display banner", "1.91:1"),
        ("Card aplicație Carrefour", "3:2"),
        ("app card", "3:2"),
        ("Card vertical", "2:3"),
        ("Newsletter săptămânal", "5:4"),
        ("Revistă", "3:4"),
        ("Catalog print", "3:4"),
    ],
)
def test_canonical_reads_ratios_placements_and_prose(stated, expected):
    assert formats.canonical(stated) == expected


@pytest.mark.parametrize("ratio", list(formats.SPECS))
def test_every_shipped_ratio_names_itself(ratio):
    """A brief may always state the ratio outright, whatever else it says."""
    assert formats.canonical(ratio) == ratio


def test_an_unstated_format_settles_on_the_google_square():
    extraction = BriefExtractionSchema(
        objective="Drive footfall",
        open_questions=["What are the required dimensions or aspect ratios for the visuals?"],
    )

    formats.apply_default(extraction)

    assert extraction.format == "1:1"
    assert formats.spec_for(extraction.format).width == 1200
    assert extraction.open_questions == [], "the format question must not block the pipeline"


def test_a_stated_placement_is_normalised_to_its_ratio():
    extraction = BriefExtractionSchema(format="Instagram Story")

    formats.apply_default(extraction)

    assert extraction.format == "9:16"


@pytest.mark.parametrize(
    "question",
    [
        "What aspect ratio should the visual be?",
        "Care sunt dimensiunile sau raporturile de aspect pentru materialele vizuale?",
        "Ce format trebuie să aibă vizualul?",
        "Should the asset be 1:1 or 9:16?",
    ],
)
def test_format_questions_are_recognised(question):
    assert formats.is_format_question(question)


@pytest.mark.parametrize(
    "question",
    [
        "What pack size is the punnet?",
        "Which audience is this campaign for?",
        "Ce preț de membru se afișează?",
    ],
)
def test_other_questions_still_reach_the_marketer(question):
    assert not formats.is_format_question(question)


def test_googles_landscape_renders_at_the_nearest_ratio_the_model_accepts():
    """1.91:1 isn't a ratio the image model takes — it renders 16:9 and is delivered cropped."""
    assert aspect_for("1.91:1") == "16:9"
    spec = formats.spec_for("1.91:1")
    assert (spec.width, spec.height) == (1200, 628)
    # And the packshot slot has to follow it, or stage 8 composites into the wrong rectangle.
    assert reserved_slot("1.91:1") == reserved_slot("16:9")
