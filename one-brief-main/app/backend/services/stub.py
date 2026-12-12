"""Deterministic stand-ins for the Gemini calls.

Active when USE_STUB_GEMINI=true or no API key is set. This exists so the whole pipeline
can be run, demoed and tested end-to-end without network access or spend — the shapes
returned here are exactly the shapes the real services return.
"""

import hashlib
import io

from PIL import Image, ImageDraw

from core.config import settings
from schemas.ai import (
    AnchorSchema,
    BrandDNASchema,
    BriefExtractionSchema,
    CampaignConceptSchema,
    CopyDeckSchema,
    ReferenceTechniqueSchema,
    VisualQualityCheckSchema,
)

# Modelled on real Carrefour Romania "Act for Good" promo creative, so stub output is
# structurally representative rather than generic filler.
_LAYOUTS = [
    "square stack: symbol logo top-left, rotated 2-line headline in the upper third, "
    "product centred, full-width rounded offer panel across the lower 35%, footer line at "
    "the base",
    "wide split: wordmark and 3-line headline in the left half, rounded offer panel "
    "lower-left, product cut-out occupying the right third, footer line bottom-right",
    "vertical stack: wordmark top-centre, headline upper third, product mid-frame, offer "
    "panel above a full-width footer",
]


def _seed(text: str) -> int:
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)


def _guess_language(lowered: str) -> str | None:
    """Crude language hint from common function words.

    Word-based rather than character-based, so a stray accented character doesn't flip the
    answer. Markers are scored rather than first-match-wins, because the shared ones matter:
    " la " and " cu " appear in both Romanian and French/Spanish, so whichever language has
    the most distinctive hits should win rather than whichever is checked first.
    """
    markers = {
        "RO": (
            " pentru ", " avem ", " nevoie ", " pret ", " preț ", " reducere ", " saptamana ",
            " săptămâna ", " publicul ", " oferta ", " și ", " cu ", " la ",
        ),
        "FR": (" le ", " les ", " pour ", " avec ", " remise ", " nous ", " besoin ", " prix "),
        "ES": (" para ", " con ", " descuento ", " necesitamos ", " precio "),
        "EN": (" the ", " for ", " with ", " off ", " need ", " price ", " week "),
    }
    padded = f" {lowered} "
    scores = {
        code: sum(1 for word in words if word in padded) for code, words in markers.items()
    }
    best = max(scores, key=lambda code: scores[code])
    return best if scores[best] else None


def refine(raw_text: str) -> str:
    return raw_text.strip() + "\n\n[stub] Refined for clarity; scope and direction unchanged."


# Capitalised words that are never product names, so the stub's naive title-case heuristic
# doesn't report scaffolding text as a product.
_NOT_PRODUCTS = {
    # Sentence scaffolding and Q/A wrapper words
    "A", "An", "And", "The", "This", "That", "We", "You", "Q", "Q:", "A:", "Refined",
    "Stub", "Shop", "Now", "Which", "What", "Who", "Target", "Answer", "Answers",
    "Brief", "Marketer", "Treat", "Part",
    # Words a brief opens with. A capital at the start of a sentence says nothing about
    # whether the word names a product, and these are the openers that kept being reported
    # as one — "Vrem o reclamă pentru coacăze" came back as a campaign for "Vrem", which
    # then became the concept, the product descriptor and the packshot the app went looking
    # for. Skipping the first word instead would drop "Coacăze roșii, caserolă 125 g", which
    # is a brief that opens with exactly the thing being advertised.
    "Vrem", "Vreau", "Dorim", "Avem", "Nevoie", "Trebuie", "Facem", "Cautam", "Căutăm",
    "Pregatim", "Pregătim", "Lansam", "Lansăm", "Pentru", "Este", "Sunt",
    "Campanie", "Campania", "Reclama", "Reclamă", "Oferta", "Ofertă", "Promotie",
    "Promoție", "Reducere", "Material", "Vizual", "Creatie", "Creație", "Ton", "Buget",
    "Need", "Want", "Create", "Make", "Design", "Build", "Launch", "Please",
    "Campaign", "Ad", "Advert", "Advertisement", "Promo", "Offer", "Discount",
    "Visual", "Asset", "Creative", "Format", "Tone", "Audience", "Budget", "Post",
    # Channels, formats and tone words that show up in answers
    "Social", "Display", "Print", "Instagram", "Facebook", "Square", "Story", "Banner",
    "Energetic", "Warm", "Friendly",
    # Languages and countries — an origin statement is not a product
    "English", "French", "Romanian", "Spanish", "Italian", "Polish",
    "Romania", "France", "Spain", "Italy", "Poland", "Carrefour",
    # The retailer's own programme and range names. "−44% cu Act For Good" is the loyalty
    # mechanic, and "Carrefour la Piață" is the range the product sits in — neither is the
    # thing being advertised, and both are capitalised in every brief that mentions them.
    "Act", "For", "Good", "AFG", "Club", "Bio",
    # Calls to action. A brief quotes its CTA, and a quoted phrase starts with a capital.
    "Doar", "Descopera", "Descoperă", "Cumpara", "Cumpără", "Vino", "Comanda", "Comandă",
    "Profita", "Profită", "Buy", "Discover", "Visit", "Order", "Grab", "Only",
}


_PHRASE_END = ".,;:!?"
_TRIM = ".,;:!?()[]\"'„”“«»…"


def _products(text: str) -> list[str]:
    """Product names, as the phrases a brief actually writes them as.

    A capitalised word is where a product name starts, not the whole of it. Returning only
    that word gave the rest of the pipeline "Coacăze" to work with, and one word cannot
    identify anything: `packshot_sourcing.name_score` covers a one-word query perfectly
    against every row that so much as mentions it, so the brief for redcurrants came back
    holding the official packshot of a yogurt that has redcurrants in it — priced, dated
    and composited at full photographic fidelity. So the name runs on through the lowercase
    words that qualify it, and stops where the brief stops describing the product: at
    punctuation, at the next capital, or at a word that is not part of a name at all.
    """
    seen: list[str] = []
    words = text.split()
    index = 0
    while index < len(words):
        head = words[index].strip(_TRIM)
        index += 1
        if not (head and head.istitle() and head not in _NOT_PRODUCTS and len(head) > 2):
            continue

        phrase = [head]
        while index < len(words):
            word = words[index]
            token = word.strip(_TRIM)
            # A qualifier is a plain lowercase word or a pack size — anything with a percent
            # sign, a currency or an arrow in it is the offer, not the name. A capitalised
            # word only continues a name already two words long, where it reads as the
            # brand inside it ("...feliată Wau", "Cartofi albi la Piață"); at the start it
            # would run two sentences together.
            if not token or not token.replace("-", "").isalnum():
                break
            if token[:1].isupper() and (len(phrase) < 2 or token in _NOT_PRODUCTS):
                break
            phrase.append(token)
            index += 1
            if word[-1] in _PHRASE_END:
                break

        name = " ".join(phrase)
        if name not in seen:
            seen.append(name)
    return seen[:3]


def extract(text: str) -> BriefExtractionSchema:
    """Mirrors the real contract: fields it cannot determine are null + a question."""
    from services import formats

    lowered = text.lower()

    def find(*keywords: str) -> bool:
        return any(k in lowered for k in keywords)

    extraction = BriefExtractionSchema(
        objective=("Drive traffic and volume on the promoted range" if len(text) > 20 else None),
        offer_mechanic=("Percentage discount" if find("%", "discount", "off", "promo") else None),
        products=_products(text),
        audience=("Family shoppers" if find("family", "families", "parents") else None),
        tone=("Warm and energetic" if find("fun", "warm", "energetic", "friendly") else None),
        mandatory_elements=["Carrefour logo", "Legal mention on offer validity"],
        # Read with the same parser the studio uses to settle the format, rather than a rule
        # of its own: "Display digital în magazin, format 16:9" and "Story 9:16" both state
        # a format outright, and a keyword list that only knows the word "social" answered
        # None for each of them — so `formats.apply_default` filled in the square and every
        # wide brief was rendered, composited and delivered as a 1:1.
        format=formats.canonical(text),
        channel=("Social" if find("social", "instagram", "facebook") else None),
        cta=("Shop now" if find("shop", "buy", "visit") else None),
        language=_guess_language(lowered),
    )

    extraction.open_questions = [
        question
        for question, field in QUESTION_FIELDS.items()
        if not getattr(extraction, field)
    ]

    return extraction


#: Each question this stub raises, and the field it is asking about. Kept as one mapping
#: because both directions are needed: the questions are generated from it, and an answer
#: has to land back in the field its question came from.
QUESTION_FIELDS: dict[str, str] = {
    "What is the exact offer mechanic (percentage, BOGO, loyalty points)?": "offer_mechanic",
    "Who is the target audience for this campaign?": "audience",
    "Which format is required (1:1, 9:16, 16:9)?": "format",
    "Which channel will this run on?": "channel",
    "What call to action should the visual carry?": "cta",
    "What tone should the visual strike?": "tone",
    "Which language should the copy be in?": "language",
}


def apply_answers(extraction, answers: dict[str, str]) -> None:
    """Fold the marketer's answers into the fields their questions were about.

    Re-extraction feeds the answers back in as text, which the live model reads and resolves.
    The stub's keyword matching does not: "Familii cu copii" contains none of the English
    words the audience rule looks for, so the question stopped being asked and the field
    stayed empty — the answer was accepted and then quietly dropped, and every stage
    downstream composed as though the marketer had never replied. The stub wrote the
    question, so it knows which field the answer belongs in.
    """
    for question, answer in answers.items():
        field = QUESTION_FIELDS.get(question.strip())
        if field and answer.strip() and not getattr(extraction, field, None):
            setattr(extraction, field, answer.strip())


def reference_technique(image_bytes: bytes) -> ReferenceTechniqueSchema:
    n = _seed(str(len(image_bytes)))
    return ReferenceTechniqueSchema(
        layout_archetype=_LAYOUTS[n % len(_LAYOUTS)],
        visual_hierarchy="Discount figure first (scale), then product (isolation), then "
        "headline (rotation and weight), then price lockup, then loyalty badge (colour "
        "contrast), then footer",
        background_treatment="Radial blue gradient, lightest point upper-centre around 48% "
        "across and 22% down (#5785C0), falling to near-black navy at the corners (#01143F)",
        colour_role_distribution="~60% navy gradient ground, ~25% crimson offer panel "
        "(#881427 to #A11227 left-to-right), ~8% white type, ~4% yellow loyalty badge "
        "(#FDDE00)",
        typographic_treatment="Heavy condensed grotesque throughout; ~5x scale contrast "
        "between the discount figure and the product description line; all headline copy in "
        "caps",
        headline_treatment="White heavy condensed italic caps, 2-3 lines rotated about 5° "
        "counter-clockwise, with the key phrase set largest and the qualifier smaller",
        product_placement="Photographic cut-out, no background, centred at ~40% of frame "
        "height on square formats and in the right third on wide formats, soft contact shadow",
        discount_badge_handling="Oversized white '-XX%' italic with a superscript percent "
        "sign, at the left end of the offer panel; separate yellow rounded-square loyalty "
        "badge at the right end carrying a programme roundel",
        price_lockup="Two prices stacked and rule-separated: full price labelled above, "
        "members' price below, each as a large integer with the currency and decimals set "
        "as a small two-line stack to its right",
        date_and_legal="Validity date range in small white text at the top-right of the "
        "offer panel; origin and quality statement as a second line under the product name",
        footer_treatment="Single small white app-promotion line on the base of the frame, "
        "centred on square formats and right-aligned on wide formats",
        copy_density="Medium — headline, product descriptor with quantity, origin/quality "
        "line, two prices, discount figure, date range, footer line",
        format="1:1",
        channel="Social",
    )


def brand_dna(image_count: int) -> BrandDNASchema:
    return BrandDNASchema(
        palette="Navy ground gradient #061E5A to #133A82 with a #5785C0 highlight; crimson "
        "offer panel gradient #881427 to #A11227; loyalty badge yellow #FDDE00; white type",
        background_system="Radial blue gradient with the highlight upper-centre (~48% "
        "across, ~22% down) falling to near-black navy at the corners",
        logo_lockups="Symbol-only mark reversed in white, top-left, on square formats; full "
        "horizontal wordmark plus symbol, top-centre-left, on wide formats",
        logo_usage="Reversed white, top-left, ~15% of frame width, never on the offer panel",
        clear_space="Minimum one logo-height clear area around the mark; frame margin ~4%",
        type_system="Heavy condensed grotesque italic caps for headlines and the discount "
        "figure; medium/regular sans for product descriptors, price labels, dates and footer",
        headline_system="All caps, italic, rotated ~5° counter-clockwise, 2-3 lines with "
        "mixed sizes so the key phrase dominates; opens with a fixed provocation formula "
        "('ASTA NU-I O RECLAMĂ.') followed by the campaign-specific line",
        price_lockup_rules="Always show both the full price and the members' price, each "
        "labelled, separated by a thin vertical rule, with currency and decimals as a small "
        "stack to the right of the integer",
        loyalty_badge="Yellow #FDDE00 rounded square with navy caps wording and the "
        "programme roundel, at the right end of the offer panel",
        mandatory_footer="Descoperă toate ofertele din aplicația Carrefour",
        recurring_visual_devices="Large-radius rounded offer panel; thin vertical rules "
        "between price blocks; superscript percent sign; photographic cut-out products",
        tone_of_voice="Direct and conversational second person, short declarative caps "
        "sentences, value-led, opening with a provocation that reframes the ad as an offer",
        language="RO",
    )


def concept(extraction, brand_dna) -> CampaignConceptSchema:
    """Stage 6a offline. Deliberately concrete rather than adjectival, so the stub models
    the contract the real prompt enforces."""
    product = (extraction.products or ["produsul săptămânii"])[0]
    return CampaignConceptSchema(
        occasion="masa de seară în timpul săptămânii",
        insight=f"{product} pare rezervat ocaziilor speciale, nu unei zile obișnuite",
        hook=f"{product}, la un preț care îl mută din sărbătoare în rutină",
        headline_direction=(
            "Afirmă că produsul aparține unei zile obișnuite, nu unei ocazii — concret, "
            "fără adjective"
        ),
        art_direction=(
            "Produsul ocupă centrul cadrului la scară de erou, pe fundalul gradient al "
            "brandului, cu lumina cea mai puternică în spatele lui"
        ),
        avoid="adjective generice de tip „premium”, „delicios”, „răsfăț”",
    )


def copy_deck(extraction, brand_dna, promotion=None) -> CopyDeckSchema:
    """Stage 6b offline. Follows the real contract's central rule: a field the brief does
    not supply stays null rather than being filled with a plausible-looking number.

    `promotion` is the one thing that can fill the price fields, because it is the only
    input here that actually states a price. Legal_line stays null even so: the feed's
    previous price is not the 30-day reference figure OUG 34/2022 asks for."""
    from services.prompts import _feed_day, _money

    product = (extraction.products or ["Produsul săptămânii"])[0]
    language = extraction.language or (getattr(brand_dna, "language", None) if brand_dna else None)
    promotion = promotion or {}

    discount = promotion.get("discount")
    if not discount and extraction.offer_mechanic:
        for token in extraction.offer_mechanic.replace("-", " -").split():
            if token.strip("-").rstrip("%").isdigit() and "%" in token:
                discount = f"-{token.strip('-')}"
                break
    if not discount and promotion.get("price") and promotion.get("old_price"):
        try:
            p, op = float(promotion["price"]), float(promotion["old_price"])
            if op > p > 0:
                pct = int(round((1 - p / op) * 100))
                if pct > 0:
                    discount = f"-{pct}%"
        except (TypeError, ValueError):
            pass

    currency = promotion.get("currency")
    members_only = bool(promotion.get("is_afg"))
    promo_price = _money(promotion.get("price"), currency)
    was_price = _money(promotion.get("old_price"), currency)
    # Members-only makes the feed's price the member price and the previous price the
    # general one; otherwise the promotional price is simply the price everyone pays.
    price_full_value = was_price if members_only else promo_price
    price_member_value = promo_price if members_only else None

    valid_until = _feed_day(promotion.get("promotion_end"))

    return CopyDeckSchema(
        headline_lines=["ASTA NU-I O RECLAMĂ.", "E OFERTA TA DE AZI."],
        product_descriptor=promotion.get("name") or product,
        product_qualifier=None,
        discount_figure=discount,
        # A label only where there is a figure for it to label — see
        # `gemini_text._drop_orphan_price_labels`.
        price_full_label="PREȚ ÎNTREG" if price_full_value else None,
        price_full_value=price_full_value,
        price_member_label="PREȚ CU AFG" if price_member_value else None,
        price_member_value=price_member_value,
        loyalty_badge_text="PREȚ REDUS CU" if discount else None,
        validity_line=f"Ofertă valabilă până la {valid_until}" if valid_until else None,
        legal_line=None,
        unit_price_line=None,
        footer_line=(
            getattr(brand_dna, "mandatory_footer", None)
            or "Descoperă toate ofertele din aplicația Carrefour"
        ),
        language=language or "RO",
    )


def anchor(image_bytes: bytes) -> AnchorSchema:
    """The reserved slot, read back off the frame it was drawn into.

    The format is not passed to this call — the real one only gets a rendered scene — so it
    is recovered from the frame's own proportions. That is what keeps the stub honest: a
    fixed box would agree with the planned slot on square formats and sit on the wrong side
    of the frame on wide ones, so `layout.reconcile` would silently fall back to the plan and
    the offline pipeline would stop exercising the path it exists to stand in for.
    """
    from services import formats, layout

    with Image.open(io.BytesIO(image_bytes)) as image:
        return layout.reserved_slot(formats.format_of(image.size))


def visual_quality_check(image_bytes: bytes) -> VisualQualityCheckSchema:
    return VisualQualityCheckSchema(
        passed=True,
        score=10,
        cutout_quality_score=10,
        lighting_consistency_score=10,
        shadow_realism_score=10,
        perspective_consistency_score=10,
        packaging_fidelity_score=10,
        text_accuracy_score=10,
        brand_compliance_score=10,
        issues=[],
        improvement_feedback=None,
    )


def embedding(text: str) -> list[float]:
    """Deterministic pseudo-embedding: hash-seeded, L2-normalised, so cosine similarity
    behaves sensibly and identical text always embeds identically."""
    import random

    rng = random.Random(_seed(text))
    dims = settings.embedding_dimensions
    vec = [rng.gauss(0, 1) for _ in range(dims)]
    norm = sum(v * v for v in vec) ** 0.5 or 1.0
    return [v / norm for v in vec]


def scene_image(prompt: str, format_hint: str | None = None) -> bytes:
    """A placeholder 'generated scene' with a visibly reserved product slot, so the
    stage-7b compositing step has something real to paste into.

    Rendered at the delivered size for the brief's format, and with the slot drawn where
    `services.layout` planned it. A stub that always returned a square would have every
    non-square brief composite into a frame of the wrong shape, which is the one thing a
    stand-in for the image model must not get wrong.
    """
    from services import formats, layout

    spec = formats.spec_for(format_hint)
    size = (spec.width, spec.height)
    slot = layout.reserved_slot(format_hint)

    img = Image.new("RGB", size, (0, 78, 159))
    draw = ImageDraw.Draw(img)
    w, h = size

    # Everything else is laid out around the reserved slot rather than across it, the way a
    # real render is asked to: the offer block goes in whichever band the slot leaves free.
    left, top = slot.x * w, slot.y * h
    right, bottom = (slot.x + slot.width) * w, (slot.y + slot.height) * h
    if slot.x > 0.4:  # slot on the right — offer block down the left
        offer = [int(w * 0.04), int(h * 0.55), int(left - w * 0.03), int(h * 0.93)]
    else:  # slot across the middle — offer block below it
        offer = [int(w * 0.08), int(bottom + h * 0.04), int(w * 0.92), int(h * 0.93)]
    draw.rounded_rectangle(offer, radius=int(w * 0.03), fill=(136, 20, 39))
    draw.text((offer[0] + int(w * 0.03), offer[1] + int(h * 0.04)), "OFFER", fill=(255, 255, 255))
    draw.text(
        (offer[0] + int(w * 0.03), offer[1] + int(h * 0.10)), "[stub scene]", fill=(240, 200, 200)
    )

    # Logo placeholder, top left
    draw.rectangle(
        [int(w * 0.05), int(h * 0.05), int(w * 0.28), int(h * 0.12)], fill=(255, 255, 255)
    )
    draw.text((int(w * 0.07), int(h * 0.07)), "CARREFOUR", fill=(0, 78, 159))

    # The reserved product slot — the same rectangle stub.anchor() reads back off this frame
    draw.rectangle([int(left), int(top), int(right), int(bottom)], outline=(255, 255, 255), width=3)
    draw.text(
        (int(left) + 8, int(top) + 8), "reserved for packshot", fill=(200, 220, 255)
    )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
