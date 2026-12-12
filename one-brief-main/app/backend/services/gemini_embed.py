"""Embeddings for the stage-6 matching engine.

`gemini-embedding-2` takes its task type in the prompt rather than a `task_type`
parameter, hence the "task: search result | ..." / "task: search query | ..." prefixes.
"""

from google.genai import types

from core.config import settings
from services import stub
from services.gemini_client import get_client


def reference_to_text(asset) -> str:
    """Flatten a ReferenceAsset's extracted technique into embeddable text."""
    fields = [
        ("layout", asset.layout_archetype),
        ("visual hierarchy", asset.visual_hierarchy),
        ("background", asset.background_treatment),
        ("colour roles", asset.colour_role_distribution),
        ("typography", asset.typographic_treatment),
        ("headline treatment", asset.headline_treatment),
        ("product placement", asset.product_placement),
        ("discount and badge handling", asset.discount_badge_handling),
        ("price lockup", asset.price_lockup),
        ("dates and legal", asset.date_and_legal),
        ("footer", asset.footer_treatment),
        ("copy density", asset.copy_density),
        ("format", asset.format),
        ("channel", asset.channel),
    ]
    return "; ".join(f"{label}: {value}" for label, value in fields if value)


def extraction_to_text(extraction) -> str:
    """Flatten a brief's requirements into the same space as the reference assets."""
    fields = [
        ("objective", extraction.objective),
        ("offer mechanic", extraction.offer_mechanic),
        ("audience", extraction.audience),
        ("tone", extraction.tone),
        ("format", extraction.format),
        ("channel", extraction.channel),
        ("call to action", extraction.cta),
        ("products", ", ".join(extraction.products or [])),
        ("mandatory elements", "; ".join(extraction.mandatory_elements or [])),
    ]
    return "; ".join(f"{label}: {value}" for label, value in fields if value)


async def embed_document(text: str) -> list[float]:
    """Embed a stored reference asset."""
    return await _embed(f"task: search result | {text}")


async def embed_query(text: str) -> list[float]:
    """Embed a brief's requirements, to search reference assets with."""
    return await _embed(f"task: search query | {text}")


async def _embed(text: str) -> list[float]:
    if not settings.gemini_enabled:
        return stub.embedding(text)

    client = get_client()
    result = await client.aio.models.embed_content(
        model=settings.gemini_embedding_model,
        contents=text,
        config=types.EmbedContentConfig(output_dimensionality=settings.embedding_dimensions),
    )
    if not result.embeddings:
        raise ValueError("embedding model returned no vectors")
    return list(result.embeddings[0].values or [])
