"""Unit tests for the pure logic: matching, compositing, aspect mapping."""

import io

import pytest
from PIL import Image

from schemas.ai import AnchorSchema
from services import compositing, matching
from services.gemini_image import aspect_for


class FakeAsset:
    def __init__(self, id, embedding, **kwargs):
        self.id = id
        self.embedding = embedding
        self.analyzed = True
        self.format = kwargs.get("format")
        self.channel = kwargs.get("channel")
        for element in matching.TECHNIQUE_ELEMENTS:
            setattr(self, element, kwargs.get(element))


class FakeExtraction:
    def __init__(self, format=None, channel=None):
        self.format = format
        self.channel = channel


def test_cosine_similarity_bounds():
    assert matching.cosine_similarity([1, 0], [1, 0]) == pytest.approx(1.0)
    assert matching.cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)
    assert matching.cosine_similarity([1, 0], [-1, 0]) == pytest.approx(-1.0)
    # Degenerate inputs must not raise
    assert matching.cosine_similarity([], [1, 0]) == 0.0
    assert matching.cosine_similarity([1, 2, 3], [1, 2]) == 0.0
    assert matching.cosine_similarity([0, 0], [1, 1]) == 0.0


def test_format_and_channel_boost_ranking():
    """An identical-similarity asset in the right format must outrank one in the wrong."""
    query = [1.0, 0.0]
    wrong_format = FakeAsset("wrong", [1.0, 0.0], format="16:9", channel="Print")
    right_format = FakeAsset("right", [1.0, 0.0], format="1:1", channel="Social")

    ranked = matching.rank_references(
        query, [wrong_format, right_format], FakeExtraction("1:1", "Social")
    )
    assert [m.reference_id for m in ranked] == ["right", "wrong"]
    assert ranked[0].score == pytest.approx(
        1.0 + matching.FORMAT_BOOST + matching.CHANNEL_BOOST
    )


def test_the_boosts_survive_the_two_sides_using_different_words():
    """Neither side of this comparison is a controlled vocabulary.

    The brief's channel is whatever the marketer wrote and stage 3 tidied — "Social Media
    (feed mobil)". The reference's is whatever stage 4 inferred from the artwork — "Social".
    Compared as strings those are never equal, so both boosts were dead code, and the Ariel
    brief picked its layout archetype, price lockup and footer from a 16:9 in-store display
    that beat the 1:1 social post on six thousandths of a cosine.
    """
    query = [1.0, 0.0]
    social = FakeAsset("social", [0.99, 0.14], format="1:1", channel="Social")
    instore = FakeAsset("instore", [1.0, 0.0], format="16:9", channel="Display")

    ranked = matching.rank_references(
        query,
        [instore, social],
        FakeExtraction("4:5", "Social Media (feed mobil)"),
    )

    assert [m.reference_id for m in ranked] == ["social", "instore"]
    assert ranked[0].score - ranked[1].score > matching.CHANNEL_BOOST / 2


def test_a_format_is_matched_as_a_frame_not_as_a_word():
    """Stage 4 reads a ratio off the artwork; a brief names a placement. Both have to land
    on the same frame before they can be found equal."""
    query = [1.0, 0.0]
    portrait = FakeAsset("portrait", [1.0, 0.0], format="Portrait")
    square = FakeAsset("square", [1.0, 0.0], format="1:1")

    ranked = matching.rank_references(query, [square, portrait], FakeExtraction("4:5"))

    assert ranked[0].reference_id == "portrait"
    assert ranked[0].score == pytest.approx(1.0 + matching.FORMAT_BOOST)


@pytest.mark.parametrize(
    ("channel", "family"),
    [
        ("Social Media (feed mobil)", "social"),
        ("Meta feed", "social"),
        ("Instagram Stories", "social"),
        ("In-store digital screen", "in-store"),
        # "display" is in there too, and the shop floor has to win it.
        ("In-store digital display", "in-store"),
        ("Ecran digital în magazin", "in-store"),
        ("Google Display banner", "display"),
        ("Print catalog", "catalogue"),
        ("Pliant / broșură săptămânală", "catalogue"),
        ("Newsletter", "email"),
        ("App push", "app"),
        ("Website hero", "web"),
        ("", None),
        (None, None),
        ("Somewhere nobody named", None),
    ],
)
def test_a_channel_is_read_as_a_placement_family(channel, family):
    assert matching.channel_family(channel) == family


def test_an_unrecognised_channel_earns_no_boost_on_either_side():
    """Two channels nobody could place are not thereby the same placement — matching on
    None would boost every unknown against every other unknown."""
    query = [1.0, 0.0]
    asset = FakeAsset("a", [1.0, 0.0], channel="Somewhere nobody named")

    ranked = matching.rank_references(
        query, [asset], FakeExtraction(channel="Somewhere else nobody named")
    )

    assert ranked[0].score == pytest.approx(1.0)


def test_boost_does_not_override_a_much_better_match():
    """Format is a boost, not a filter: a far stronger match in the wrong format still wins."""
    query = [1.0, 0.0]
    strong_wrong_format = FakeAsset("strong", [1.0, 0.0], format="16:9")
    weak_right_format = FakeAsset("weak", [0.2, 0.98], format="1:1")

    ranked = matching.rank_references(
        query, [strong_wrong_format, weak_right_format], FakeExtraction("1:1")
    )
    assert ranked[0].reference_id == "strong"


def test_unanalyzed_assets_are_skipped():
    asset = FakeAsset("a", [1.0, 0.0])
    asset.analyzed = False
    assert matching.rank_references([1.0, 0.0], [asset], FakeExtraction()) == []


def test_assign_elements_prefers_top_match_but_fills_gaps():
    top = FakeAsset("top", [1.0, 0.0], layout_archetype="centred hero")
    second = FakeAsset("second", [0.9, 0.1], layout_archetype="grid", copy_density="high")

    matches = matching.rank_references([1.0, 0.0], [top, second], FakeExtraction())
    provenance = matching.assign_elements(matches, {"top": top, "second": second})

    # Top match wins the element it has...
    assert provenance["layout_archetype"] == {"reference_id": "top", "value": "centred hero"}
    # ...and the gap it leaves is filled from further down the ranking.
    assert provenance["copy_density"]["reference_id"] == "second"
    assert matching.contributions_for("second", provenance) == ["copy_density"]


def test_composite_packshot_preserves_aspect_ratio_and_stays_in_box():
    scene = Image.new("RGB", (1000, 1000), (0, 78, 159))
    scene_buf = io.BytesIO()
    scene.save(scene_buf, format="PNG")

    # A tall, narrow packshot into a wide box: must not be stretched.
    packshot = Image.new("RGBA", (100, 400), (255, 0, 0, 255))
    pack_buf = io.BytesIO()
    packshot.save(pack_buf, format="PNG")

    anchor = AnchorSchema(x=0.1, y=0.4, width=0.4, height=0.5)
    result = compositing.composite_packshot(
        scene_buf.getvalue(), pack_buf.getvalue(), anchor
    )

    out = Image.open(io.BytesIO(result))
    assert out.size == (1000, 1000), "scene dimensions must be unchanged"

    # The red packshot must appear inside the anchor box and nowhere outside it.
    pixels = out.convert("RGB").load()
    red_pixels = [
        (x, y)
        for x in range(0, 1000, 5)
        for y in range(0, 1000, 5)
        if pixels[x, y][0] > 200 and pixels[x, y][1] < 60
    ]
    assert red_pixels, "packshot should be visible in the output"
    for x, y in red_pixels:
        assert 100 <= x <= 500, f"packshot leaked outside the anchor box horizontally at {x}"
        assert 400 <= y <= 900, f"packshot leaked outside the anchor box vertically at {y}"

    # Aspect ratio preserved: 1:4 packshot stays 1:4 (within rounding).
    xs = [x for x, _ in red_pixels]
    ys = [y for _, y in red_pixels]
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)
    assert height > width * 2, "tall packshot must not be stretched to fill a wide box"


@pytest.mark.parametrize(
    ("brief_format", "expected"),
    [
        ("1:1", "1:1"),
        ("square", "1:1"),
        ("9:16", "9:16"),
        ("Story", "9:16"),
        ("16:9", "16:9"),
        ("banner", "16:9"),
        (None, "1:1"),
        ("something unmappable", "1:1"),
    ],
)
def test_aspect_ratio_follows_the_brief(brief_format, expected):
    assert aspect_for(brief_format) == expected
