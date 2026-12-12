"""How the composition prompt talks about the space the packshot goes into.

Two opposite failures, both read off generated artwork. Say too little about where it is and
the layout is built across the whole frame and run straight through it — on the 16:9 the
offer panel landed inside the product's column. Name it as a rectangle of its own and it
gets drawn: a rounded panel behind the product on one render, a solid white band across the
canvas on another. So the prompt names the room the layout has, and describes the rest only
as background that nothing happens to.
"""

import pytest

from schemas.ai import BriefExtractionSchema, CopyDeckSchema
from services import layout, offer_block
from services.prompts import build_composition_prompt

DECK = CopyDeckSchema(
    headline_lines=["ASTA NU-I O RECLAMĂ."],
    product_descriptor="Cartofi albi 5 kg",
    footer_line="Descoperă toate ofertele din aplicația Carrefour",
)


def _section_six(brief_format: str | None) -> str:
    """Section 6 as the pipeline actually builds it — with the studio's offer block declared.

    The block has to be passed, not omitted for brevity. It is what tells section 6 that the
    band under the product is spoken for, and a helper that leaves it out tests a prompt no
    composition has been given since the block became the studio's to print.
    """
    prompt = build_composition_prompt(
        BriefExtractionSchema(format=brief_format),
        None,
        {},
        DECK,
        layout.reserved_slot(brief_format),
        offer_slot=offer_block.anchor(brief_format),
    )
    return prompt[prompt.index("=== 6.") : prompt.index("=== 7.")]


@pytest.mark.parametrize(
    ("brief_format", "expected"),
    [
        ("16:9", "the right-hand 59% of the canvas width"),
        ("3:2", "the right-hand 59% of the canvas width"),
        ("21:9", "the right-hand 59% of the canvas width"),
        ("9:16", "the right-hand 57% of the canvas width"),
        ("4:5", "the right-hand 57% of the canvas width"),
        ("1:1", "the right-hand 57% of the canvas width"),
        ("4:3", "the right-hand 57% of the canvas width"),
    ],
)
def test_the_layout_is_told_which_part_of_the_canvas_it_has(brief_format, expected):
    assert expected in _section_six(brief_format)


@pytest.mark.parametrize("brief_format", ["1:1", "16:9", "9:16", "4:5", None])
def test_the_product_space_is_never_described_as_a_thing(brief_format):
    """Calling it something is what got it drawn. It may only be denied, never introduced."""
    section = _section_six(brief_format).lower()

    for naming in (
        "one rectangle of this canvas is reserved",
        "the reserved rectangle",
        "that rectangle is",
    ):
        assert naming not in section, f"{naming!r} introduces it as a thing to draw"

    # It is only ever named in order to be ruled out.
    assert "nothing marks the region out as reserved" in section
    assert "no panel, card, band" in section
    assert "not a space that was held open" in section


@pytest.mark.parametrize("brief_format", ["1:1", "16:9", "9:16", "4:5", None])
def test_the_region_is_staged_without_claiming_it_is_untouched(brief_format):
    """The two rules about the hero region are about two different things.

    What goes there is the food and its props; what must not is a second retail pack or any
    mark of the reservation. Section 6 used to ask for a slate board and a garnish in the
    region and then, one line later, promise that nothing there differed in tone or texture
    from the gradient around it and that nobody could tell any part of the frame had been left
    alone. Both cannot hold, and the reviewer's own section 1 now agrees with the first
    (`SCENE_QUALITY_CHECK_SYSTEM_PROMPT`: hero food staging in this area is "allowed and
    encouraged"). A render given both followed whichever it read last.
    """
    section = _section_six(brief_format).lower()

    assert "stage the hero visual according to its category context" in section
    assert "left alone" not in section
    assert "no change of tone or texture" not in section


@pytest.mark.parametrize("brief_format", ["1:1", "16:9", "9:16"])
def test_the_exact_rectangle_is_still_stated(brief_format):
    """The words say where the layout goes; the numbers still have to pin down the rest,
    because this is the same rectangle the compositor pastes into."""
    slot = layout.reserved_slot(brief_format)
    assert layout.describe(slot) in _section_six(brief_format)


def test_free_space_and_slot_do_not_overlap():
    """The share named as the layout's room is the share the slot leaves."""
    for brief_format in ("16:9", "3:2", "21:9", "9:16", "4:5", "3:4", "2:3", "1:1", "5:4", "4:3"):
        slot = layout.reserved_slot(brief_format)
        free = layout.describe_free_space(slot)
        if slot.x + slot.width < 0.5:
            assert f"{1 - (slot.x + slot.width):.0%}" in free
        elif slot.x > 0.5:
            assert f"{slot.x:.0%}" in free
        else:
            assert f"{slot.y:.0%}" in free



# --- and the room the studio's own block needs ------------------------------------------


@pytest.mark.parametrize("brief_format", list(offer_block._BLOCKS))
def test_the_render_is_kept_out_of_the_block_by_its_real_geometry(brief_format):
    """The rule naming where the studio prints has to name where the studio actually prints.

    It was written twice as a flat "below y = 65%", and 65% is the block's top edge on no
    format the studio ships: `offer_block._BLOCKS` runs from 59.0% on 1.91:1 to 77.0% on 9:16.
    Low by 6% on the shortest frame, so a feature badge drawn at 63% was printed straight over;
    high by 12% on the story, where an eighth of the canvas was being sterilised for a band
    that never reaches it.
    """
    slot = offer_block.anchor(brief_format)
    section = _section_six(brief_format)

    assert layout.describe(slot) in section
    assert f"above y {slot.y:.0%}" in section
    assert "y = 65%" not in section


@pytest.mark.parametrize("brief_format", list(offer_block._BLOCKS))
def test_the_ground_still_runs_through_the_block_rectangle(brief_format):
    """What is forbidden there is the render's own furniture, not the render.

    The instruction demanded the whole lower area stay "completely clean, unbroken dark
    background gradient" — in the same section that tells the product to stand down into the
    block and be partly covered by it, which is how this brand stages a pack. The product is
    in that rectangle by construction; a second offer is what must not be.
    """
    section = _section_six(brief_format).lower()

    assert "the ground itself continues through that rectangle as unbroken gradient" in section
    assert "completely clean" not in section


# --- section 7, and what it may add to the copy ------------------------------------------


def _section_seven(deck: CopyDeckSchema, brief_format: str = "1:1") -> str:
    prompt = build_composition_prompt(
        BriefExtractionSchema(format=brief_format),
        None,
        {},
        deck,
        layout.reserved_slot(brief_format),
        offer_slot=offer_block.anchor(brief_format),
    )
    return prompt[prompt.index("=== 7.") : prompt.index("=== 8.")]


def test_emphasis_is_directed_only_when_the_deck_supplied_it():
    """Section 5 drops an emphasis it cannot honour; section 7 must not hand it back.

    `describe_headline_emphasis` lists the phrase only when the copywriter supplied one and it
    really is in the headline — a phrase that is not in the line is one the render has to invent
    to obey the instruction. Section 7 then said, unconditionally, to pick out "key trigger
    words or figures" and rule a yellow bar under them. So a deck that deliberately wrote no
    emphasis still had the model hunting for words to emphasise.
    """
    with_emphasis = CopyDeckSchema(
        headline_lines=["GRĂTARUL DE SÂMBĂTĂ"], headline_emphasis="SÂMBĂTĂ"
    )
    assert "Headline emphasis" in _section_seven(with_emphasis)

    assert "Headline emphasis" not in _section_seven(
        CopyDeckSchema(headline_lines=["GRĂTARUL DE SÂMBĂTĂ"])
    )
    # And a phrase the copywriter paraphrased is not in the headline, so it is not honoured
    # anywhere — section 5 already drops it, and section 7 has to agree.
    paraphrased = CopyDeckSchema(
        headline_lines=["GRĂTARUL DE SÂMBĂTĂ"], headline_emphasis="sâmbăta asta"
    )
    assert "Headline emphasis" not in _section_seven(paraphrased)


def test_no_other_campaigns_words_are_quoted_as_examples():
    """The examples were another campaign's copy sitting in the prompt.

    Section 7 illustrated emphasis with `e.g. "10", "IBERIC", "WAU"` — words a model can simply
    set, in a file whose every other part works to keep other campaigns' strings out of the
    frame (`_ground_block`'s references note, `BRAND_DNA_SYSTEM_PROMPT`'s "never quote copy").
    """
    section = _section_seven(
        CopyDeckSchema(headline_lines=["GRĂTARUL DE SÂMBĂTĂ"], headline_emphasis="SÂMBĂTĂ")
    )
    for quoted in ('"10"', '"IBERIC"', '"WAU"'):
        assert quoted not in section, f"{quoted} is another campaign's copy"


def test_the_two_finishes_are_distinguished_rather_than_contradicted():
    """Photographic food and vector-sharp type, said as one rule instead of two opposing ones.

    Section 7 asked for a juicy grilled steak with studio light and crisp contact shadows and
    then closed with "photographic realism is not wanted in the layout itself". Both are true of
    different parts of the frame, and stated flatly against each other the render picked one.
    """
    section = _section_seven(CopyDeckSchema(headline_lines=["GRĂTARUL DE SÂMBĂTĂ"]))

    assert "photographic realism is not wanted" not in section.lower()
    assert "The hero staging" in section
    assert "vector-sharp and flat" in section
