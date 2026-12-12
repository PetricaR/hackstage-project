"""Stage 3 offline: what the brief names, and what the marketer answers about it.

Both of these feed the same place — `extraction.products[0]` becomes the concept's subject,
the copy deck's product descriptor and the name the packshot cascade goes shopping with, and
an answered question is the only way an undetermined field is ever filled.
"""

import pytest

from services import stub
from services.gemini_text import extract_brief


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # The opener is not the product. This is the whole bug: a brief for redcurrants
        # came back as a campaign for "Vrem", and the packshot cascade went shopping for it.
        ("Vrem o reclama pentru coacaze romanesti 125g, reducere 44%", []),
        ("Avem nevoie de un vizual pentru rosii cherry", []),
        ("We need a social post for the nutella promo, 30% off", []),
        # A name is a phrase, not the one word it starts with. "Coacăze" on its own matches
        # every row in the promotions feed that mentions redcurrants, including a yogurt.
        (
            'Coacăze roșii, caserolă 125 g, −44% cu Act For Good, valabil 22–28 iulie 2026. '
            'Post social 1:1 pentru familii, CTA „Doar în Carrefour".',
            ["Coacăze roșii"],
        ),
        ("Cartofi noi românești, sac 5 kg, −21% cu Act For Good", ["Cartofi noi românești"]),
        # The brand inside a name is part of it; the loyalty programme after it is not.
        (
            "Ceafă de porc iberic fără os feliată Wau, 100 g, 9,25 lei cu Act For Good",
            ["Ceafă de porc iberic fără os feliată Wau"],
        ),
        (
            "Campanie social media pentru Cartofi albi la Piata 5 kg. Reducere de 21%.",
            ["Cartofi albi la Piata 5 kg"],
        ),
    ],
)
def test_a_product_name_is_the_phrase_the_brief_wrote_not_its_first_word(text, expected):
    assert stub._products(text) == expected


def test_a_one_word_name_would_match_the_wrong_row_in_the_feed():
    """Why the phrase matters, stated against the matcher it feeds.

    `name_score` covers a one-word query perfectly against anything that mentions the word,
    so the floor cannot separate the product from a different product that has it as an
    ingredient. Two words are enough, and two words are what the brief wrote.
    """
    from services import packshot_sourcing as sourcing

    yogurt = "Iaurt cu specific grecesc cu coacăze Olympus 125g"
    punnet = "Coacăze roșii caserolă 125g, calitatea I"

    assert sourcing.name_score("Coacăze", yogurt) >= sourcing.MIN_NAME_SCORE
    assert sourcing.name_score("Coacăze roșii", yogurt) < sourcing.MIN_NAME_SCORE
    assert sourcing.name_score("Coacăze roșii", punnet) >= sourcing.MIN_NAME_SCORE


async def test_an_answer_lands_in_the_field_its_question_was_about():
    """The answer used to be accepted, close the question, and then be dropped: the stub's
    keyword rules do not recognise "Familii cu copii" as an audience, so the field stayed
    null and everything downstream composed as though nobody had replied."""
    questions = [
        "Who is the target audience for this campaign?",
        "What tone should the visual strike?",
        "Which channel will this run on?",
        "What call to action should the visual carry?",
    ]
    answers = {
        questions[0]: "Familii cu copii",
        questions[1]: "Cald și orientat spre familie",
        questions[2]: "Ecran digital în magazin",
        questions[3]: "Vino în magazin",
    }

    extraction = await extract_brief("Coacăze roșii, caserolă 125 g, −44%", answers)

    assert extraction.audience == "Familii cu copii"
    assert extraction.tone == "Cald și orientat spre familie"
    assert extraction.channel == "Ecran digital în magazin"
    assert extraction.cta == "Vino în magazin"
    assert not [q for q in extraction.open_questions if q in answers]


async def test_an_answer_never_overwrites_what_the_brief_already_said():
    answers = {"Which channel will this run on?": "Newsletter"}

    extraction = await extract_brief("Post social pentru Instagram, 30% off", answers)

    assert extraction.channel == "Social", "the brief itself outranks an answer about it"


async def test_an_answer_is_not_mistaken_for_part_of_the_brief():
    """The answers are appended to the brief as prose before re-extraction, and the stub
    reads prose by picking words out of it — so "Families with children" came back listed
    as one of the products the campaign is advertising, and then as the campaign's subject
    and the name the packshot cascade went looking for."""
    answers = {
        "Who is the target audience for this campaign?": "Families with children",
        "What tone should the visual strike?": "Urgent and promotional",
    }

    extraction = await extract_brief("Coacăze roșii, caserolă 125 g, −44%", answers)

    assert extraction.products == ["Coacăze roșii"]
    assert extraction.audience == "Families with children"


async def test_an_unanswered_question_stays_open():
    extraction = await extract_brief(
        "make something nice", {"Who is the target audience for this campaign?": "   "}
    )

    assert "Who is the target audience for this campaign?" in extraction.open_questions
    assert extraction.audience is None


def test_a_brief_is_never_stopped_to_ask_what_its_offer_is_for():
    """The Ariel brief names its product, its mechanic, both prices, its dates and its
    mandatory elements, and still came back `needs_input` — the model had asked what the
    commercial objective was. The workspace stops the run on any open question, so a brief
    with nothing left to decide sat waiting for a marketer to type the offer back in prose.
    """
    from schemas.ai import BriefExtractionSchema
    from services.gemini_text import _drop_objective_question

    extraction = BriefExtractionSchema(
        open_questions=[
            "Care este obiectivul comercial specific al campaniei?",
            "What is the commercial objective of this campaign?",
            "Care e scopul campaniei — vânzări sau notorietate?",
            # The one that must survive: a real gap the offer does not fill in.
            "Care a fost cel mai mic preț din ultimele 30 de zile?",
        ]
    )

    _drop_objective_question(extraction)

    assert extraction.open_questions == [
        "Care a fost cel mai mic preț din ultimele 30 de zile?"
    ]


def test_dropping_the_objective_question_leaves_real_ones_alone():
    """The match is on words, not sentences, so it has to be narrow enough that a question
    which merely mentions a claim or an aim is not swept up with it."""
    from schemas.ai import BriefExtractionSchema
    from services.gemini_text import _drop_objective_question

    keep = [
        "Ce gramaj de Nutella? (350 g, 750 g și 1 kg sunt articole diferite)",
        "What claim should the pack carry?",
        "Who is the target audience for this campaign?",
        "Which channel will this run on?",
    ]
    extraction = BriefExtractionSchema(open_questions=list(keep))

    _drop_objective_question(extraction)

    assert extraction.open_questions == keep


def test_the_stub_never_raises_the_question_either():
    """Both paths through stage 3 agree, so the offline pipeline does not stop where the
    live one runs through."""
    assert "objective" not in stub.QUESTION_FIELDS.values()


def test_every_question_the_stub_raises_names_a_field_it_can_fill():
    """The questions are generated from the same mapping the answers are folded back
    through, so neither side can drift out of the other's reach."""
    from schemas.ai import BriefExtractionSchema

    for question, field in stub.QUESTION_FIELDS.items():
        assert field in BriefExtractionSchema.model_fields, question
