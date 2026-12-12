"""Stage 8 — composite the real packshot into the generated scene.

This step is deliberately deterministic: Pillow resizes and pastes the actual packshot
pixels. Nothing here goes through a model, so the product in the finished visual is the
product as photographed — which is what makes the output usable for a real campaign.
"""

import io

from PIL import Image

from schemas.ai import AnchorSchema
from services import cutout

# How far above its native resolution a packshot may be enlarged. Past this it goes soft
# against vector-sharp type and the composite reads as a paste-up, so we would rather
# place the product smaller than place it blurred.
MAX_UPSCALE = 2.2

# Contact shadow. Tuned on the brand's own navy ground, which is what makes these numbers
# look high: a shadow that reads as a soft touch on a white studio sweep disappears
# entirely against a dark gradient, and the product then floats.
SHADOW_BLUR_RATIO = 0.08
SHADOW_OPACITY = 190
SHADOW_SQUASH = 0.22

# The second, tighter pass: the dark line where the product meets the ground. Nearly opaque
# and barely blurred, because this one is not lighting — it is the contact itself, and a soft
# grey version of it is what leaves a product looking laid on the frame rather than stood on
# it.
CONTACT_BLUR_RATIO = 0.025
CONTACT_OPACITY = 240
CONTACT_SQUASH = 0.10
# How far the shadow reaches past the product's base, as a fraction of the product's height.
#
# Placing it by a fraction of the shadow's own height, which is what this did before, makes
# the result depend on the product's proportions: the offset that showed a sliver under a
# round fruit hid the shadow completely behind a flat tray, and the tray then read as
# floating. Anchoring it to the base instead gives every product the same contact — most of
# the shadow tucked behind it, this much showing below.
SHADOW_DROP = 0.045


def prepare_packshot(packshot_bytes: bytes) -> Image.Image:
    """Return the packshot as an RGBA cut-out, trimmed to the product.

    Both branches go through `cutout.cut_out`, which is the point: it is the one place that
    decides what happens to a matte, and it already leaves an existing alpha channel alone.
    Short-circuiting the has-alpha case here — crop the bbox and paste — looks like the same
    thing and is not, because it skips `cutout._decontaminate`. A stored packshot then
    composited with the white studio rim still on its soft edges, which is the fringe stage 9
    reports, and the re-key it triggers went through `cut_out` and came back cleaner for a
    reason nothing in the code explained.
    """
    return Image.open(io.BytesIO(cutout.cut_out(packshot_bytes))).convert("RGBA")


def composite_packshot(
    scene_bytes: bytes,
    packshot_bytes: bytes,
    anchor: AnchorSchema,
    padding: float = 0.04,
) -> bytes:
    """Paste `packshot_bytes` into the anchor box on `scene_bytes`, preserving aspect ratio.

    The packshot is scaled to *fit* the box (never cropped, never stretched) and centred
    horizontally, sitting on the box's bottom edge so it reads as standing in the scene.
    """
    scene = Image.open(io.BytesIO(scene_bytes)).convert("RGBA")
    packshot = prepare_packshot(packshot_bytes)

    scene_w, scene_h = scene.size

    box_x = int(anchor.x * scene_w)
    box_y = int(anchor.y * scene_h)
    box_w = max(1, int(anchor.width * scene_w))
    box_h = max(1, int(anchor.height * scene_h))

    # Inset slightly so the product doesn't touch the reserved area's edges.
    inset_x = int(box_w * padding)
    inset_y = int(box_h * padding)
    avail_w = max(1, box_w - 2 * inset_x)
    avail_h = max(1, box_h - 2 * inset_y)

    scale = min(avail_w / packshot.width, avail_h / packshot.height, MAX_UPSCALE)
    new_w = max(1, int(packshot.width * scale))
    new_h = max(1, int(packshot.height * scale))
    packshot = packshot.resize((new_w, new_h), Image.LANCZOS)

    paste_x = max(0, min(box_x + inset_x + (avail_w - new_w) // 2, max(0, scene_w - new_w)))

    # Standing on the box's inner bottom edge. `scale` fitted the product inside `avail_h`, so
    # this cannot reach past the box — the clamp below is against a degenerate anchor (a box
    # taller than the frame, or one placed off it), not against the product outgrowing its
    # slot.
    #
    # There was a second clamp here holding the product above 72% of the frame height, on the
    # stated grounds of a "ground surface limit". It could never fire, and the number was
    # actively wrong for the thing it named: the surface the product stands on is the offer
    # block's top edge, which runs from 59% of the frame on 1.91:1 to 77% on 9:16 — and
    # keeping the packshot clear of that is `layout._SLOTS`' job, enforced by
    # `test_offer_block`, not a constant here.
    calc_paste_y = box_y + inset_y + (avail_h - new_h)
    paste_y = max(0, min(calc_paste_y, max(0, scene_h - new_h)))

    # Two shadows cast by the product's own silhouette, squashed into the ground plane: a
    # broad ambient one for the light the ground picks up, and a tight dark one where the
    # product actually touches it.
    #
    # Both are placed off the product's BASE by `SHADOW_DROP`, not by a fraction of the
    # shadow's own height. That distinction is the whole reason the constant exists: placing
    # them by their own height makes the visible contact depend on the product's proportions,
    # so the offset that showed a sliver under a round fruit hid the shadow completely behind
    # a flat tray and the tray then read as floating. Anchored to the base, every product gets
    # the same contact — most of the shadow tucked behind it, `SHADOW_DROP` of its height
    # showing below.
    drop = int(new_h * SHADOW_DROP)

    def cast(blur: float, opacity: int, squash: float) -> None:
        shadow = cutout.drop_shadow(packshot, blur=blur, opacity=opacity, squash=squash)
        x = paste_x + (new_w - shadow.width) // 2
        y = paste_y + new_h + drop - shadow.height
        scene.alpha_composite(
            shadow, (max(0, x), max(0, min(y, scene_h - 1)))
        )

    cast(max(4.0, new_h * SHADOW_BLUR_RATIO), SHADOW_OPACITY, SHADOW_SQUASH)
    cast(max(2.0, new_h * CONTACT_BLUR_RATIO), CONTACT_OPACITY, CONTACT_SQUASH)

    scene.alpha_composite(packshot, (paste_x, paste_y))

    buf = io.BytesIO()
    scene.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


def to_png(data: bytes) -> bytes:
    """Normalise an upload to PNG, so downstream steps have one format to handle."""
    img = Image.open(io.BytesIO(data))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def dimensions(data: bytes) -> tuple[int, int]:
    return Image.open(io.BytesIO(data)).size
