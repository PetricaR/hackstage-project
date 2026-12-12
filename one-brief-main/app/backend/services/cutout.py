"""Packshot preparation — turn a product photo into a clean cut-out with real alpha.

Stage 8 pastes the packshot's actual pixels into the generated scene. That only looks
like a photographed product if the packshot has no background of its own: paste a JPEG
crop straight in and the result is a rectangle of someone else's backdrop sitting on the
brand gradient, which is the single most obvious tell that a retail visual was assembled
rather than shot.

So every packshot goes through here first. It is deliberately deterministic — Pillow and
the standard library, no model — because the product pixels are the one thing in the
pipeline that must survive untouched.

The background is found by flooding inward from the frame edges. Each step compares a
pixel to the neighbour it was reached from rather than to a single seed colour, so a
smooth studio gradient is followed all the way in while a product edge, which is a step
change, stops it. A total-drift cap stops the flood walking a gradient onto the product.
"""

import io
from collections import deque

import numpy as np
from PIL import Image, ImageChops, ImageFilter

# Flooding runs on a downscaled copy and the mask is scaled back up: the frontier walk is
# pure Python and costs a fixed amount per pixel, so this is the single biggest lever on
# how long keying a packshot takes. 900px is about where the mask stops improving — what
# it buys above that is edge detail that the feather in `_clean` immediately softens away
# and the upscale back to full resolution reconstructs anyway.
MASK_MAX_EDGE = 900

# Tolerance ladder: (per-step colour distance that still counts as background, total
# distance the flood may drift from the border colour it started at).
#
# One fixed tolerance does not work across real packshots. Too tight and it cannot cross
# the grain in a compressed photograph, so the mask is a ragged fringe around an
# otherwise opaque rectangle; too loose and it walks a gradient into the shadows inside
# the product and eats holes in it. Which one an image needs depends on its noise, not on
# anything visible up front — so the key runs at all of these and `_complexity` picks.
TOLERANCE_LADDER = ((16, 70), (22, 100), (30, 140), (40, 190), (52, 250))

# Below this the flood has eaten the product rather than the background.
MIN_SUBJECT = 0.04

# How many consecutive rungs may score worse than the best before the ladder stops.
LADDER_PATIENCE = 2

# The reclaim pass. A product photographed on a studio sweep casts a shadow on it, and the
# shadow is a long smooth ramp away from the white the flood started at — so the drift cap
# stops the flood at its edge and the shadow is kept as part of the subject. Against a white
# page nobody notices. Composited onto the brand's navy it is a white smear under the
# product with a torn edge, and it is the single most common reason a finished visual reads
# as assembled rather than shot.
#
# So once the silhouette is chosen, the flood runs again from the border it reached with its
# drift budget reset. The shadow ramp is smooth and gets crossed; the product edge is a step
# change and still stops it.
# What separates the shadow from the product is not how far it is from white — a nectarine's
# pale yellow patch is nearer to white than the shadow's core is, and a flood given enough
# drift to cross the shadow eats the fruit. It is that a shadow on a neutral sweep stays
# neutral, and produce does not. So the reclaim is gated on chroma and can then be given a
# drift budget generous enough to follow the ramp all the way down.
RECLAIM_STEP = 26
RECLAIM_DRIFT = 1100
RECLAIM_MAX_CHROMA = 30

# ...and on brightness, which is what keeps a black bottle or a dark carton out of the
# flood's reach: a sweep and the shadow on it stay light, and the drift budget above is
# sized to reach exactly this floor and no further.
RECLAIM_MIN_LUMA = 105

# The floor leaves the darkest core of a contact shadow behind, as a small dark sliver
# tucked under the product. So a second, deeper pass runs after it — and is kept only if it
# takes a sliver's worth. A dark product would lose far more than this and the pass is
# dropped, which is the whole reason the floor exists.
RECLAIM_DEEP_LUMA = 55
RECLAIM_DEEP_MAX_LOSS = 0.04

# The reclaim may only take backdrop. Losing more of the subject than this means it broke
# through into the product, and the pass is discarded.
RECLAIM_MAX_LOSS = 0.35

# Fraction of pixels that must already be transparent for us to treat the upload as a
# cut-out someone else already made and leave it alone.
EXISTING_ALPHA_MIN = 0.02


def has_alpha(img: Image.Image) -> bool:
    """True if the image already carries a usable cut-out mask."""
    if img.mode not in ("RGBA", "LA", "P"):
        return False
    alpha = img.convert("RGBA").split()[3]
    if alpha.getextrema()[0] >= 250:
        return False
    transparent = sum(count for value, count in enumerate(alpha.histogram()) if value < 16)
    return transparent >= EXISTING_ALPHA_MIN * (img.width * img.height)


def _weighted(channels: np.ndarray) -> np.ndarray:
    """Colour distance over an array of absolute channel differences.

    Manhattan, weighted towards green the way perceived brightness is.
    """
    return 2 * channels[..., 0] + 3 * channels[..., 1] + 2 * channels[..., 2]


# State of each pixel during a flood. The frame is padded by one pixel of CLOSED so the
# frontier walk can take a neighbour on any side without a bounds check — the padding is
# never enterable and never appears in the returned mask.
_OPEN, _BACKGROUND, _CLOSED = 0, 1, 2


def _flood_background(
    img: Image.Image,
    step_tolerance: int,
    max_drift: int,
    seed_mask: Image.Image | None = None,
    max_chroma: int | None = None,
    min_luma: int | None = None,
) -> Image.Image:
    """Return an L mask of `img` where 0 is background and 255 is subject.

    Seeded from the frame edges, or — when `seed_mask` is given — from the background it
    already found, with each seed's drift reference reset to its own colour. That second
    form is how a flood that ran out of drift budget is continued from where it stopped.

    Everything that can be settled for the whole frame at once is settled with numpy
    before the walk starts: the chroma and luma gates, which depend only on the pixel; the
    per-step colour test, which depends only on the two pixels either side of an edge and
    so is the same for every path that ever crosses it; and, in the seeded form, which
    background pixels are on the frontier. What is left in Python is the one thing that is
    genuinely path-dependent — the drift back to the seed the path started from — and it
    reads two flat buffers per neighbour instead of calling into Pillow four times per
    pixel. Same mask, bit for bit, in about a third of the time.
    """
    width, height = img.size
    rgb = np.asarray(img.convert("RGB"), dtype=np.int16)

    stride, rows = width + 2, height + 2
    padded = np.zeros((rows, stride, 3), dtype=np.int16)
    padded[1:-1, 1:-1] = rgb
    flat = padded.reshape(-1, 3)

    # Whether a single step across each horizontal / vertical edge stays within tolerance.
    horizontal = np.zeros((rows, stride), dtype=np.uint8)
    horizontal[:, :-1] = _weighted(np.abs(padded[:, 1:] - padded[:, :-1])) <= step_tolerance
    vertical = np.zeros((rows, stride), dtype=np.uint8)
    vertical[:-1, :] = _weighted(np.abs(padded[1:, :] - padded[:-1, :])) <= step_tolerance
    horizontal, vertical = bytes(horizontal), bytes(vertical)

    state = np.zeros((rows, stride), dtype=np.uint8)
    state[0, :] = state[-1, :] = state[:, 0] = state[:, -1] = _CLOSED
    interior = state[1:-1, 1:-1]
    if max_chroma is not None:
        interior[(rgb.max(2) - rgb.min(2)) > max_chroma] = _CLOSED
    if min_luma is not None:
        interior[rgb.sum(2) < min_luma * 3] = _CLOSED

    if seed_mask is None:
        seeds = np.zeros((height, width), dtype=bool)
        seeds[0, :] = seeds[-1, :] = seeds[:, 0] = seeds[:, -1] = True
        background = seeds
    else:
        subject = np.asarray(seed_mask.convert("L")) > 0
        background = ~subject
        # Only the frontier can extend the flood — a background pixel with no subject
        # neighbour has nowhere new to go.
        seeds = np.zeros_like(background)
        seeds[:-1, :] |= background[:-1, :] & subject[1:, :]
        seeds[1:, :] |= background[1:, :] & subject[:-1, :]
        seeds[:, :-1] |= background[:, :-1] & subject[:, 1:]
        seeds[:, 1:] |= background[:, 1:] & subject[:, :-1]

    # Seeds are background whatever the gates say — the gates bound where the flood may
    # travel, not where it may start.
    interior[background] = _BACKGROUND
    state = bytearray(state.tobytes())

    queued = np.zeros((rows, stride), dtype=bool)
    queued[1:-1, 1:-1] = seeds
    start = np.flatnonzero(queued.reshape(-1)).tolist()

    # Each path carries the colour of the seed it began at. Carrying which seed that was —
    # one integer — rather than the colour itself keeps the accept branch to a single store.
    origins = [(int(r), int(g), int(b)) for r, g, b in flat[start]]
    carried = [0] * (rows * stride)
    for slot, index in enumerate(start):
        carried[index] = slot

    red = np.ascontiguousarray(flat[:, 0].astype(np.uint8)).tobytes()
    green = np.ascontiguousarray(flat[:, 1].astype(np.uint8)).tobytes()
    blue = np.ascontiguousarray(flat[:, 2].astype(np.uint8)).tobytes()

    queue: deque[int] = deque(start)
    popleft, append = queue.popleft, queue.append
    while queue:
        index = popleft()
        slot = carried[index]
        origin_r, origin_g, origin_b = origins[slot]

        # Unrolled over the four neighbours: at this size the loop overhead of iterating
        # them is a measurable share of the whole key.
        left = index - 1
        if not state[left] and horizontal[left]:
            if (
                2 * abs(red[left] - origin_r)
                + 3 * abs(green[left] - origin_g)
                + 2 * abs(blue[left] - origin_b)
            ) <= max_drift:
                state[left] = _BACKGROUND
                carried[left] = slot
                append(left)

        right = index + 1
        if not state[right] and horizontal[index]:
            if (
                2 * abs(red[right] - origin_r)
                + 3 * abs(green[right] - origin_g)
                + 2 * abs(blue[right] - origin_b)
            ) <= max_drift:
                state[right] = _BACKGROUND
                carried[right] = slot
                append(right)

        up = index - stride
        if not state[up] and vertical[up]:
            if (
                2 * abs(red[up] - origin_r)
                + 3 * abs(green[up] - origin_g)
                + 2 * abs(blue[up] - origin_b)
            ) <= max_drift:
                state[up] = _BACKGROUND
                carried[up] = slot
                append(up)

        down = index + stride
        if not state[down] and vertical[index]:
            if (
                2 * abs(red[down] - origin_r)
                + 3 * abs(green[down] - origin_g)
                + 2 * abs(blue[down] - origin_b)
            ) <= max_drift:
                state[down] = _BACKGROUND
                carried[down] = slot
                append(down)

    walked = np.frombuffer(bytes(state), dtype=np.uint8).reshape(rows, stride)[1:-1, 1:-1]
    return Image.fromarray(np.where(walked == _BACKGROUND, 0, 255).astype(np.uint8), "L")


def _reclaim_backdrop(img: Image.Image, mask: Image.Image) -> Image.Image:
    """Take the studio shadow the first flood stopped at, or keep the mask as it was."""
    before = _subject_share(mask)
    if before <= 0:
        return mask

    def pass_at(seed: Image.Image, min_luma: int) -> Image.Image:
        return _flood_background(
            img,
            RECLAIM_STEP,
            RECLAIM_DRIFT,
            seed_mask=seed,
            max_chroma=RECLAIM_MAX_CHROMA,
            min_luma=min_luma,
        )

    reclaimed = pass_at(mask, RECLAIM_MIN_LUMA)
    if _subject_share(reclaimed) < before * (1 - RECLAIM_MAX_LOSS):
        return mask

    # Then the shadow's darkest core, on a budget only a sliver can fit inside.
    kept = _subject_share(reclaimed)
    deeper = pass_at(reclaimed, RECLAIM_DEEP_LUMA)
    if _subject_share(deeper) >= kept * (1 - RECLAIM_DEEP_MAX_LOSS):
        return deeper
    return reclaimed


def _despeckle(mask: Image.Image, min_share: float = 0.02) -> Image.Image:
    """Drop subject fragments too small to be part of the product.

    Keying a photograph leaves crumbs — a highlight on the backdrop, a bit of grain the
    flood could not cross. They are invisible in the packshot and obvious in the finished
    artwork, where they read as dirt floating beside the product against a flat gradient.
    Anything under `min_share` of the largest piece is one of those.
    """
    width, height = mask.size
    stride, rows = width + 2, height + 2

    # Padded flat buffer, as in `_flood_background`: the border of zeros stands in for the
    # bounds check on every neighbour.
    filled = np.zeros((rows, stride), dtype=np.uint8)
    filled[1:-1, 1:-1] = np.asarray(mask.convert("L")) >= 128
    subject = bytes(filled)
    labels = bytearray(rows * stride)
    components: list[list[int]] = []

    for start in np.flatnonzero(filled.reshape(-1)).tolist():
        if labels[start]:
            continue
        component = [start]
        labels[start] = 1
        queue = deque([start])
        popleft, append = queue.popleft, queue.append
        while queue:
            index = popleft()
            for neighbour in (index - 1, index + 1, index - stride, index + stride):
                if labels[neighbour] or not subject[neighbour]:
                    continue
                labels[neighbour] = 1
                component.append(neighbour)
                append(neighbour)
        components.append(component)

    if not components:
        return mask

    threshold = max(len(c) for c in components) * min_share
    kept = bytearray(rows * stride)
    for component in components:
        if len(component) >= threshold:
            for index in component:
                kept[index] = 255

    grid = np.frombuffer(bytes(kept), dtype=np.uint8).reshape(rows, stride)[1:-1, 1:-1]
    return Image.fromarray(np.ascontiguousarray(grid), "L")


def _clean(mask: Image.Image, feather: float) -> Image.Image:
    """Close pinholes inside the subject, pull the edge in, then soften it.

    MaxFilter/MinFilter in that order fills speckle the flood left inside the product
    (specular highlights read as background often enough to matter), and the extra
    MinFilter pass afterwards pulls the matte just inside the subject so none of the old
    backdrop survives as a fringe.
    """
    mask = mask.filter(ImageFilter.MaxFilter(3))
    mask = mask.filter(ImageFilter.MinFilter(3))
    mask = mask.filter(ImageFilter.MinFilter(3))
    if feather > 0:
        mask = mask.filter(ImageFilter.GaussianBlur(feather))
    return mask


def _subject_share(mask: Image.Image) -> float:
    return sum(v * c for v, c in enumerate(mask.histogram())) / (
        255 * mask.width * mask.height
    )


def _complexity(mask: Image.Image) -> float:
    """Perimeter over root area — how lacy the silhouette is.

    This is what tells a good key from a bad one, and it catches both ways of being
    wrong with one number. A flood still stalled in a noisy background leaves a ragged
    fringe biting into the frame; a flood that has broken through the product leaves a
    lace of holes around every berry and every highlight. Both have far more edge per
    unit of area than a product outline does, so the tolerance that cuts this particular
    image is the one whose silhouette is smoothest.
    """
    binary = mask.point(lambda v: 255 if v > 127 else 0)
    edge = ImageChops.difference(binary, binary.filter(ImageFilter.MinFilter(3)))
    perimeter = sum(c for v, c in enumerate(edge.histogram()) if v > 127)
    area = sum(c for v, c in enumerate(binary.histogram()) if v > 127)
    return perimeter / max(1.0, area**0.5)


def cut_out(data: bytes, feather: float = 1.0, force: bool = False) -> bytes:
    """Return `data` as a PNG whose background is transparent and trimmed away.

    An upload that already has a real alpha channel is not re-keyed — someone has already
    chosen where the product ends and re-deciding that can only lose edge quality. Its matte
    is kept exactly as it arrived; what it does get is `_decontaminate` and a trim, neither of
    which moves an edge: the first repaints backdrop colour left under soft edge pixels, the
    second crops to the alpha it was given.

    Pass `force=True` to key it from scratch regardless. That is for the one case where the
    supplied matte is the problem — see `pipeline._recut_and_recomposite`.
    """
    source = Image.open(io.BytesIO(data))

    if has_alpha(source) and not force:
        return _trim(_decontaminate(source.convert("RGBA")))

    rgb = source.convert("RGB")
    scale = min(1.0, MASK_MAX_EDGE / max(rgb.size))
    small = (
        rgb.resize((max(1, int(rgb.width * scale)), max(1, int(rgb.height * scale))), Image.LANCZOS)
        if scale < 1.0
        else rgb
    )

    # Cut at every tolerance on the ladder and keep the one with the smoothest silhouette.
    # There is no tolerance that is right for photographs in general — it depends on the
    # grain in this image and the contrast this product happens to have against the
    # backdrop it was shot on — but there is one that is right for this image, and
    # `_complexity` recognises it.
    mask = None
    best = float("inf")
    worsened = 0
    for step_tolerance, max_drift in TOLERANCE_LADDER:
        candidate = _flood_background(small, step_tolerance, max_drift)
        if _subject_share(candidate) < MIN_SUBJECT:
            break  # looser rungs can only eat more of the product
        score = _complexity(candidate)
        if score < best:
            mask, best = candidate, score
            worsened = 0
        else:
            # The ladder runs from tight to loose and the silhouette gets smoother until
            # the flood starts breaking into the product, after which it only gets lacier.
            # Two rungs in a row past the minimum is that turn, not noise — and stopping
            # there saves a full pass over the frame per rung skipped.
            worsened += 1
            if worsened >= LADDER_PATIENCE:
                break

    if mask is None:
        # Nothing separable — an opaque packshot is wrong but recoverable; an empty one
        # is not.
        return _to_png(rgb.convert("RGBA"))

    # Before upscaling: the component walk is pure Python, and it costs the same on the
    # downscaled mask as it would on a full-resolution one that says the same thing.
    mask = _despeckle(mask)
    mask = _reclaim_backdrop(small, mask)

    if mask.size != rgb.size:
        mask = mask.resize(rgb.size, Image.BICUBIC)
    mask = _clean(mask, feather)

    if _subject_share(mask) < 0.02:
        return _to_png(rgb.convert("RGBA"))

    out = rgb.convert("RGBA")
    out.putalpha(mask)
    return _trim(_decontaminate(out))


# The reach of the colour fill, in pixels, and what counts as backdrop still clinging to an
# edge pixel. `_clean`'s feather is a couple of pixels wide, so the colour to fill an edge
# with is always within a few pixels of it — a wider reach starts importing colour from the
# other side of a thin product.
DECONTAMINATE_REACH = 4
DECONTAMINATE_WHITE = 175


def _decontaminate(img: Image.Image) -> Image.Image:
    """Repaint white backdrop remnants on soft edge pixels, and drop stray alpha.

    Feathering the matte mixes each edge pixel's colour with whatever it was shot against, so
    a product keyed off a studio sweep keeps a rim of that sweep. Against a white page nobody
    notices; composited onto the brand's navy it is the fringe the pre-flight reviewer reports
    as a halo. The alpha is right — it is the RGB underneath it that is wrong — so the fix is
    to give those pixels the subject's own colour and leave the matte alone.

    Two things this deliberately does NOT do, both learned from the version it replaces:

      * It touches only edge pixels that actually read as backdrop (all three channels above
        `DECONTAMINATE_WHITE`). Repainting every semi-transparent pixel repaints correct ones
        too, and since the fill is a local maximum it lightens them — which manufactures the
        very halo this exists to remove.
      * The fill comes from one neighbouring pixel, not from a per-channel maximum. Taking the
        largest red, the largest green and the largest blue independently invents a colour that
        is in the image nowhere: a red cap beside a green label fills the edge between them
        with yellow.

    Pillow only, on purpose. This ran through `scipy.ndimage` inside a bare `except Exception`,
    and scipy is not a dependency of this backend — so the import failed on every call and the
    whole pass silently did nothing but the stray-alpha clean below.
    """
    if img.mode != "RGBA":
        img = img.convert("RGBA")

    arr = np.array(img, dtype=np.uint8)
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]

    # Isolated crumbs of alpha are dirt beside the product, not part of it.
    stray_alpha = (a > 0) & (a < 30)
    if np.any(stray_alpha):
        arr[:, :, 3] = np.where(stray_alpha, 0, a)
        a = arr[:, :, 3]

    solid = a >= 220
    edge = (a > 0) & (a < 254)
    halo = (
        edge
        & (r > DECONTAMINATE_WHITE)
        & (g > DECONTAMINATE_WHITE)
        & (b > DECONTAMINATE_WHITE)
    )
    if not np.any(solid) or not np.any(halo):
        return Image.fromarray(arr, "RGBA")

    # Spread the solid subject's colour outward over the edge, one ring at a time, so a halo
    # pixel takes the colour of the nearest real subject pixel rather than the brightest one
    # within reach. Carrying the three channels together is what keeps the fill a colour that
    # is actually in the product.
    # Padded by more than the fill can reach, so a neighbour offset never has to be bounds
    # checked and a subject touching the frame edge cannot take its colour from the opposite
    # side of the image — which is what a wrapping shift would have done, on exactly the
    # tight-cropped packshots `_trim` produces. The outermost ring stays empty for the whole
    # loop, which is what makes the wrap harmless rather than merely unlikely.
    pad = DECONTAMINATE_REACH + 1
    filled = np.zeros((arr.shape[0] + pad * 2, arr.shape[1] + pad * 2), dtype=bool)
    filled[pad:-pad, pad:-pad] = solid
    rgb = np.zeros((filled.shape[0], filled.shape[1], 3), dtype=np.uint8)
    rgb[pad:-pad, pad:-pad] = arr[:, :, :3]

    offsets = ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1))
    for _ in range(DECONTAMINATE_REACH):
        grown = np.asarray(
            Image.fromarray(np.where(filled, 255, 0).astype(np.uint8), "L").filter(
                ImageFilter.MaxFilter(3)
            ),
            dtype=np.uint8,
        ) > 0
        ring = grown & ~filled
        if not np.any(ring):
            break
        # Every channel is shifted by the same offset, so the triple a pixel takes is the
        # triple one real subject pixel actually has.
        taken = np.zeros(filled.shape, dtype=bool)
        for dy, dx in offsets:
            shifted_have = np.roll(np.roll(filled, dy, axis=0), dx, axis=1)
            usable = ring & shifted_have & ~taken
            if not np.any(usable):
                continue
            shifted_rgb = np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
            rgb[usable] = shifted_rgb[usable]
            taken |= usable
        if not np.any(taken):
            break
        filled |= taken

    arr[:, :, :3] = np.where(
        halo[..., None], rgb[pad:-pad, pad:-pad], arr[:, :, :3]
    )
    return Image.fromarray(arr, "RGBA")


def _trim(img: Image.Image) -> bytes:
    """Crop to the subject's alpha bounding box so the packshot's own framing does not
    decide how large it lands in the scene."""
    box = img.split()[3].getbbox()
    if box:
        img = img.crop(box)
    return _to_png(img)


def _to_png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def alpha_coverage(data: bytes) -> float:
    """Share of the frame the subject occupies — used by tests and by the packshot
    quality warning on upload."""
    img = Image.open(io.BytesIO(data)).convert("RGBA")
    alpha = img.split()[3]
    return sum(v * c for v, c in enumerate(alpha.histogram())) / (255 * img.width * img.height)


def edge_contact(data: bytes) -> float:
    """Share of the border ring that the subject touches.

    A packshot cropped through the product (a detail lifted out of a finished ad, say)
    still keys cleanly but composites badly — it reads as cut off by a straight line.
    Worth warning about at upload time rather than discovering it in the output.
    """
    img = Image.open(io.BytesIO(data)).convert("RGBA")
    alpha = img.split()[3]
    pixels = alpha.load()
    width, height = img.size
    ring = [(x, 0) for x in range(width)] + [(x, height - 1) for x in range(width)]
    ring += [(0, y) for y in range(height)] + [(width - 1, y) for y in range(height)]
    if not ring:
        return 0.0
    return sum(1 for x, y in ring if pixels[x, y] > 128) / len(ring)


def inspect(data: bytes, min_edge: int = 700) -> str | None:
    """What is wrong with this packshot, in one sentence, or None if nothing is.

    Both of these are worth saying at upload time. A packshot cropped through the product
    keys perfectly well and still composites as a product cut off by a straight line; a
    small one is fine on its own and goes soft the moment it is scaled into a 2K frame.
    Neither is visible in a thumbnail and both are obvious in the finished artwork.
    """
    img = Image.open(io.BytesIO(data))
    notes = []

    if edge_contact(data) > 0.05:
        notes.append(
            "The product runs off the edge of this packshot, so it will composite as "
            "though cut off by a straight line."
        )
    if max(img.size) < min_edge:
        notes.append(
            f"At {img.width}×{img.height} it will go soft against the type once it is "
            "scaled into the visual."
        )
    return " ".join(notes) or None


def describe_for_staging(data: bytes) -> str:
    """Describe a packshot to the stage that has to make room for it.

    Stage 7 renders the layout before the product exists in it, so left to itself it lights
    the frame for nothing in particular. Then a dark tray lands on a dark ground and
    disappears, or a tall bottle is dropped into a letterbox slot and comes out small. Two
    measurements — proportion and tone — are enough for the layout to be built around the
    thing it is actually for.
    """
    img = Image.open(io.BytesIO(data)).convert("RGBA")
    alpha = img.split()[3]
    box = alpha.getbbox()
    if box:
        img, alpha = img.crop(box), alpha.crop(box)

    ratio = img.width / max(1, img.height)
    if ratio > 1.35:
        shape = f"wider than it is tall ({ratio:.1f}:1), so it needs width more than height"
    elif ratio < 0.75:
        shape = f"taller than it is wide (1:{1 / ratio:.1f}), so it needs height more than width"
    else:
        shape = "roughly square"

    flat = Image.new("RGB", img.size, (0, 0, 0))
    flat.paste(img.convert("RGB"), (0, 0), alpha)
    grey = flat.convert("L")
    histogram = grey.histogram()
    total = sum(count for value, count in enumerate(histogram) if value > 0)
    mean = (
        sum(value * count for value, count in enumerate(histogram) if value > 0) / total
        if total
        else 128
    )

    if mean < 95:
        tone = (
            f"predominantly dark (mean luminance {mean:.0f}/255). Against a dark ground it "
            "will disappear, so the area it occupies needs to be the brightest part of the "
            "background — lift the gradient into a clear pool of light there so a dark "
            "object reads against it"
        )
    elif mean > 185:
        tone = (
            f"predominantly light (mean luminance {mean:.0f}/255), so the area it occupies "
            "should stay in the deeper part of the gradient for the object to separate"
        )
    else:
        tone = f"mid-toned (mean luminance {mean:.0f}/255)"

    return (
        f"- A real photograph of the product is composited into the negative space after "
        f"this render. It is {shape}.\n"
        f"- The product is {tone}.\n"
        f"- Give it the presence of a hero: it is the thing being sold, not an inset."
    )


def drop_shadow(subject: Image.Image, blur: float, opacity: int, squash: float) -> Image.Image:
    """Build a soft contact shadow from the subject's own silhouette.

    An ellipse under the product is the usual shortcut and it looks like one. Blurring
    the actual alpha and squashing it into the ground plane gives a shadow whose shape
    belongs to the object standing in the scene.
    """
    alpha = subject.split()[3]
    shadow_h = max(2, int(subject.height * squash))
    silhouette = alpha.resize((subject.width, shadow_h), Image.LANCZOS)
    silhouette = ImageChops.multiply(silhouette, Image.new("L", silhouette.size, opacity))
    canvas = Image.new("L", (subject.width + int(blur * 4), shadow_h + int(blur * 4)), 0)
    canvas.paste(silhouette, (int(blur * 2), int(blur * 2)))
    canvas = canvas.filter(ImageFilter.GaussianBlur(blur))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    shadow.putalpha(canvas)
    return shadow
