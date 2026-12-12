"""Stage 6 — the matching engine.

Ranks a brand's reference assets against a brief's requirements, then picks which asset
supplies which structural element so the composition prompt can cite its sources.

Similarity is brute-forced in Python over embeddings stored as JSON. For a per-brand
library (tens to low hundreds of assets) that is well under a millisecond and keeps the
app running on SQLite with no extensions. To move to pgvector: make
`ReferenceAsset.embedding` a `Vector(EMBEDDING_DIMENSIONS)` column and replace
`rank_references` with `ORDER BY embedding <=> :query LIMIT n` — the function's signature
and return shape are designed not to change.
"""

from dataclasses import dataclass, field

from services import formats

# Structural elements the composition step needs, each sourced from one reference asset.
TECHNIQUE_ELEMENTS = (
    "layout_archetype",
    "visual_hierarchy",
    "background_treatment",
    "colour_role_distribution",
    "typographic_treatment",
    "headline_treatment",
    "product_placement",
    "discount_badge_handling",
    "price_lockup",
    "date_and_legal",
    "footer_treatment",
    "copy_density",
)

# Which of those are taken from the references unless the marketer says otherwise.
#
# The split is the difference between a brand asset and a reprint of an old one. The brand's
# frame, its colour roles, its type, and above all the offer furniture — price lockup,
# discount badge, dates, footer — have to be reproduced exactly or the visual stops reading
# as this retailer's and the price stops being legible at a glance.
#
# The other four are where a campaign is actually made. Take a past visual's background, its
# product staging, its headline shape and its copy density as well and there is nothing left
# that is this campaign's own — the model reproduces last month's advertisement with new
# numbers in it, which is exactly what it does when handed all twelve.
DEFAULT_ELEMENTS = (
    "layout_archetype",
    "colour_role_distribution",
    "typographic_treatment",
    "discount_badge_handling",
    "price_lockup",
    "date_and_legal",
    "footer_treatment",
)

# A reference built for the same format/channel as the brief is a materially better
# structural fit, so it gets a ranking boost rather than being a hard filter — a strong
# match in the wrong format still beats a weak match in the right one.
FORMAT_BOOST = 0.15
CHANNEL_BOOST = 0.10


@dataclass
class Match:
    reference_id: str
    score: float
    contributes: list[str] = field(default_factory=list)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    if not norm_a or not norm_b:
        return 0.0
    return dot / (norm_a * norm_b)


#: What a brief or a reference may call a placement, mapped to the family that matters for
#: ranking. Scanned in order, because the specific placement has to beat the generic word
#: inside it: an in-store digital display is a screen in a shop, not a Google display unit.
#:
#: Both sides of this comparison are free text written by a model — the brief says whatever
#: the marketer wrote ("Social Media (feed mobil)", "Meta feed"), and the reference says
#: whatever stage 4 inferred from the artwork ("Social", "Display"). They are never the same
#: string, which is the whole reason the families exist.
_CHANNEL_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("in-store", ("in-store", "in store", "instore", "în magazin", "in magazin", "dooh",
                  "shelf", "raft", "pos", "screen", "ecran")),
    ("catalogue", ("catalog", "leaflet", "brosur", "broșur", "revist", "print", "magazine",
                   "pliant")),
    ("email", ("newsletter", "email", "e-mail", "mail", "crm")),
    ("app", ("app push", "push", "aplicati", "aplicaţi", "aplicați", "in-app", "mobile app")),
    ("social", ("social", "meta", "facebook", "instagram", "tiktok", "youtube", "feed",
                "story", "stories", "reel", "post", "snapchat", "pinterest")),
    ("display", ("display", "google ads", "google", "banner", "programmatic", "adwords",
                 "leaderboard")),
    ("web", ("website", "web site", "site", "homepage", "prima pagin", "ecommerce",
             "e-commerce", "online")),
)


def channel_family(channel: str | None) -> str | None:
    """The placement family a channel string names, or None when it names nothing known."""
    if not channel:
        return None
    text = channel.strip().lower()
    for family, words in _CHANNEL_FAMILIES:
        if any(word in text for word in words):
            return family
    return None


def _same_format(a: str | None, b: str | None) -> bool:
    """Whether two format strings name the same delivered frame.

    Compared as ratios rather than as strings, for the same reason the channels are compared
    as families: one side is a marketer's word for a placement and the other is a ratio stage
    4 read off the artwork, so "Portrait", "4:5" and "Meta feed portrait" all have to land in
    the same place before they can be found equal.
    """
    left, right = formats.canonical(a), formats.canonical(b)
    return bool(left) and left == right


def _same_channel(a: str | None, b: str | None) -> bool:
    left, right = channel_family(a), channel_family(b)
    return bool(left) and left == right


def rank_references(
    query_embedding: list[float],
    assets: list,
    extraction,
    limit: int = 10,
) -> list[Match]:
    """Score every analyzed asset, boosting references built for the same frame and placement.

    The boosts are what separate two references that describe similar artwork, and on a small
    library that is most of the ranking: the Ariel brief ranked a 16:9 in-store display above
    nothing and below a 1:1 social post by six thousandths of a cosine, which is a coin toss
    deciding the layout archetype, the price lockup and the footer for the whole campaign.
    Comparing the frame and the placement rather than the words used for them is what makes
    that decision the brief's instead of the embedding's.
    """
    matches: list[Match] = []
    for asset in assets:
        if not asset.analyzed or not asset.embedding:
            continue
        score = cosine_similarity(query_embedding, asset.embedding)
        if _same_format(asset.format, getattr(extraction, "format", None)):
            score += FORMAT_BOOST
        if _same_channel(asset.channel, getattr(extraction, "channel", None)):
            score += CHANNEL_BOOST
        matches.append(Match(reference_id=asset.id, score=round(score, 4)))

    matches.sort(key=lambda m: m.score, reverse=True)
    return matches[:limit]


def assign_elements(matches: list[Match], assets_by_id: dict) -> dict[str, dict]:
    """Pick which reference supplies each structural element.

    The top-ranked asset that actually has a value for an element wins it. This keeps the
    composition coherent (most elements come from the best overall fit) while still filling
    gaps from lower-ranked assets, and records provenance so the marketer can see where
    each decision came from.

    Returns element -> {"reference_id": ..., "value": ...}.
    """
    provenance: dict[str, dict] = {}
    for element in TECHNIQUE_ELEMENTS:
        for match in matches:
            asset = assets_by_id.get(match.reference_id)
            value = getattr(asset, element, None) if asset else None
            if value:
                provenance[element] = {"reference_id": match.reference_id, "value": value}
                match.contributes.append(element)
                break
    return provenance


def select_provenance(
    provenance: dict,
    elements: list[str] | None = None,
    primary_reference_id: str | None = None,
    assets_by_id: dict | None = None,
) -> dict[str, dict]:
    """The marketer's edit of what stage 7 inherits from the references.

    Matching decides a sensible default; this is where it can be overruled. `elements` is
    the set to take at all — anything left out is simply not described to the image model,
    which then has to invent it for this campaign. `primary_reference_id` re-points every
    element it can supply at one chosen reference, so "use that one instead" is one click
    rather than a re-run of the ranking.

    Returns a fresh dict; the stored provenance from matching is left intact, so the choice
    can be changed and re-composed without re-matching.
    """
    wanted = tuple(elements) if elements is not None else DEFAULT_ELEMENTS
    primary = (assets_by_id or {}).get(primary_reference_id) if primary_reference_id else None

    selected: dict[str, dict] = {}
    for element in TECHNIQUE_ELEMENTS:
        if element not in wanted:
            continue
        # The chosen reference wins any element it actually has a value for; the ranked
        # assignment fills the rest, so choosing a reference that never described its
        # footer doesn't cost the layout its footer.
        value = getattr(primary, element, None) if primary else None
        if value:
            selected[element] = {"reference_id": primary_reference_id, "value": value}
            continue
        source = provenance.get(element)
        if isinstance(source, dict) and source.get("value"):
            selected[element] = source
    return selected


def contributions_for(reference_id: str, provenance: dict) -> list[str]:
    """Which structural elements a given reference asset ended up supplying."""
    return [
        element
        for element, source in provenance.items()
        if isinstance(source, dict) and source.get("reference_id") == reference_id
    ]
