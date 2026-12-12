"""Talent topic families and which of them fit a brand category.

Shared by pipelines/graph/build_kg3.py (the graph build) and services/youtube_radar.py (YouTube scouting),
so both read a channel's niche the same way.
"""

TOPIC_PARENT = {
    "pop": "music", "songwriting": "music", "dance": "music", "hip-hop": "music", "trap": "music", "urban pop": "music",
    "electronic": "music", "latin": "music", "alternative": "music", "music": "music",
    "entertainment": "entertainment", "comedy": "entertainment", "vlogging": "entertainment", "film": "entertainment",
    "acting": "entertainment", "media": "entertainment",
    "lifestyle": "lifestyle", "travel": "lifestyle", "wellness": "health & wellness", "health": "health & wellness",
    "parenting": "family", "beauty": "beauty & fashion", "fashion": "beauty & fashion", "food": "food",
    "sport": "sport", "automotive": "sport", "art": "art", "business": "business",
}
FAMILIES = sorted(set(TOPIC_PARENT.values()))

# which talent topic families fit a brand category (Q1 heuristic, v0)
CATEGORY_FIT = {
    "Beauty & personal care": ["beauty & fashion", "lifestyle"],
    "Fashion & accessories": ["beauty & fashion", "lifestyle"],
    "Food & drink": ["food", "lifestyle", "entertainment", "music"],
    "Restaurants": ["food", "entertainment", "lifestyle"],
    "Finance": ["lifestyle", "business", "family", "entertainment"],
    "Electronics & telecom": ["entertainment", "music", "lifestyle"],
    "Retail": ["lifestyle", "food", "family"],
    "Tobacco & nicotine": ["music", "art", "lifestyle"],
    "Travel & leisure": ["lifestyle", "music", "entertainment"],
    "Toys & kids": ["family"],
    "Healthcare": ["health & wellness", "family"],
    "Automotive": ["sport", "lifestyle"],
    "Media & entertainment": ["entertainment", "music"],
    "Household": ["family", "lifestyle"],
    "Home appliances": ["food", "family", "lifestyle"],
    "Software & apps": ["entertainment", "business"],
    "NGO": ["family", "music"],
}
