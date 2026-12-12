"""Stage 7a — scene composition, and the optional stage-7b touch-up.

Image generation goes through the Interactions API (`client.interactions.create`), not
`generate_content` and not the older `generate_images`.
"""

import asyncio
import base64

from core.config import settings
from services import stub
from services.gemini_client import get_client

# Nano Banana Pro accepts up to 14 reference images. The brand logo takes one slot.
MAX_REFERENCE_IMAGES = 14

# The ratios the image model will render, keyed by the ratio the studio ships. The model
# accepts 1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9, 1:4, 4:1, 1:8 and 8:1, so
# every shipped format but one maps to itself. The exception is Google's landscape asset at
# 1.91:1, which is rendered at 16:9 and delivered cropped to 1200x628.
_ASPECT_BY_RATIO = {
    "1:1": "1:1",
    "4:5": "4:5",
    "9:16": "9:16",
    "16:9": "16:9",
    "1.91:1": "16:9",
    "21:9": "21:9",
    "3:2": "3:2",
    "2:3": "2:3",
    "5:4": "5:4",
    "3:4": "3:4",
    "4:3": "4:3",
}


def aspect_for(format_hint: str | None) -> str:
    """Drive aspect ratio off the brief's format field rather than hardcoding it."""
    from services import formats

    return _ASPECT_BY_RATIO.get(formats.canonical(format_hint) or formats.DEFAULT, "1:1")


def _image_part(data: bytes, mime_type: str = "image/png") -> dict:
    return {
        "type": "image",
        "data": base64.b64encode(data).decode(),
        "mime_type": mime_type,
    }


async def generate_scene(
    prompt: str,
    reference_images: list[tuple[bytes, str]],
    logo_image: tuple[bytes, str] | None = None,
    format_hint: str | None = None,
    image_size: str | None = None,
    thinking_level: str | None = None,
    deliver: bool = True,
) -> bytes:
    """Generate the background, layout and copy, leaving the product area empty.

    The reserved-slot instruction lives in the prompt (see `prompts.build_composition_prompt`);
    the real packshot is composited in afterwards by `services.compositing`.

    The frame comes back at the delivered size for `format_hint` rather than at whatever the
    model rendered — see `formats.deliver`. Doing it here means everything downstream, from
    the anchor to the stored asset, works in the frame that actually ships.

    `deliver=False` returns the render at full resolution instead. That is for the one
    caller that looks at a frame before deciding whether to keep it: the delivered size is
    smaller than the render, and the review is being asked to find marks — a comma below a
    Ț, a stray tick between two words — that are a couple of pixels tall once the frame has
    been scaled down to 1200px. Judged at that size the reviewer both invents defects and
    misses them, and since the render loop ranks attempts on the count it returns, a
    miscount picks the wrong render. So the check reads the full frame and the winner is
    delivered afterwards.

    `image_size` and `thinking_level` default to the configured ones. They are arguments as
    well as settings because not every render is a deliverable: sourcing a packshot renders
    a stand-in that gets keyed, scaled and composited into a corner of a frame, and paying
    the layout render's budget for it is money and minutes spent on detail that nothing
    downstream can see.
    """
    from services import formats

    if not settings.gemini_enabled:
        return stub.scene_image(prompt, format_hint)

    images: list[dict] = []
    if logo_image:
        images.append(_image_part(*logo_image))

    # Cap total attachments at the model's limit, leaving the logo its slot.
    budget = MAX_REFERENCE_IMAGES - len(images)
    for data, mime in reference_images[:budget]:
        images.append(_image_part(data, mime))

    client = get_client()
    interaction = await client.aio.interactions.create(
        model=settings.gemini_image_model,
        input=[{"type": "text", "text": prompt}, *images],
        response_format={
            "type": "image",
            "aspect_ratio": aspect_for(format_hint),
            "image_size": image_size or settings.gemini_image_size,
        },
        generation_config={
            "thinking_level": thinking_level or settings.gemini_image_thinking_level
        },
    )
    rendered = _output_image(interaction)
    if not deliver:
        return rendered
    # Cropping and resizing a 2K frame is Pillow work, and this runs inside the request's
    # event loop with the rest of the pipeline waiting on it.
    return await asyncio.to_thread(formats.deliver, rendered, format_hint)


async def touch_up(image_bytes: bytes) -> bytes:
    """Optional: blend lighting and add a contact shadow under the composited product.

    Off by default (`ENABLE_IMAGE_TOUCHUP`). This re-renders the whole frame, so it gives
    up the pixel-exact packshot guarantee that compositing exists to provide. Only enable
    it where brand/legal accept a re-rendered product.

    Runs on the same model as the scene, deliberately. It used to have a lighter one of its
    own, which reads as a saving until you remember what this pass does: it re-renders the
    finished artwork, type and all. A second model is a second set of letterforms, and the
    one thing this frame has already been checked for is its type.
    """
    if not settings.gemini_enabled:
        return image_bytes

    client = get_client()
    interaction = await client.aio.interactions.create(
        model=settings.gemini_image_model,
        input=[
            {
                "type": "text",
                "text": (
                    "Blend the lighting between the product and the background, and add a "
                    "soft contact shadow beneath the product. Change nothing else: do not "
                    "alter the product's shape, colour, label or packaging, and do not "
                    "alter any text in the image."
                ),
            },
            _image_part(image_bytes),
        ],
        response_format={"type": "image"},
    )
    return _output_image(interaction)


def _output_image(interaction) -> bytes:
    output = getattr(interaction, "output_image", None)
    data = getattr(output, "data", None)
    if not data:
        raise ValueError(
            "image model returned no image "
            f"(status={getattr(interaction, 'status', 'unknown')})"
        )
    if isinstance(data, bytes):
        return data
    return base64.b64decode(data)
