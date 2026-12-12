"""Where the product sits in the frame.

Stage 7 has to leave a hole and stage 8 has to find it. Letting the image model choose the
hole and then asking a vision call to go looking for it puts two independent guesses in
series, and the failure mode — a packshot pasted over the headline, or shrunk into a
corner — is the kind that only shows up in the finished artwork.

So the rectangle is decided here first, stated to the image model as a hard constraint, and
handed to the compositor directly. The vision call still runs, but as a correction: it can
nudge the box when the model placed its empty stage somewhere slightly different, and it is
ignored when it disagrees implausibly.

The defaults are measured off the Carrefour Romania references — on the 1:1 the punnet
spans 24-76% across and 37-59% down, on the 16:9 the potato bag holds the right third at
almost full height — so a generated layout lands where the brand actually puts product.
"""

from schemas.ai import AnchorSchema

# format -> (x, y, width, height) as fractions of the frame
#
# These are deliberately generous in height. A packshot is scaled to *fit* its slot, so a
# short wide slot silently starves anything that is not itself short and wide: a 1.3:1 tray
# dropped into a 60%×28% band on a square canvas comes out 34% of the frame wide, marooned
# in the middle of it. The product is the thing being sold and has to read as the hero, so
# the slot is sized for a roughly square object and wide ones simply use less of its height.
#
# What the product has to keep clear of is the offer block, printed onto the same frame from
# `services.offer_block`, which would otherwise land across the packshot. The block now runs
# the full width of every format, so there is no column of canvas beside it any more and the
# product is banded ABOVE it everywhere. That is a real cost and it should be stated rather
# than discovered: on 16:9 the product's rectangle was 787×907px when it stood beside a
# half-width block, and it is 844×507px now. A full-width band and a headline both have to
# come out of a 1080-tall frame, and no arrangement of the two avoids paying for it.
#
# Every slot's bottom edge sits at least 0.020 above its block's top edge. Not zero:
# `test_offer_block` asserts the two share no *area*, which permits their edges touching, and
# `services.compositing` scales the packshot with a soft alpha edge that laps a pixel or two
# past its box. 2% of frame height is 12–38px depending on format, and is the smallest gap
# that survives that at every size the studio ships.
_SLOTS: dict[str, tuple[float, float, float, float]] = {
    #        x     y     w     h          slot bottom / block top
    "1:1": (0.05, 0.38, 0.38, 0.280),  # 0.660 / 0.685
    "5:4": (0.05, 0.33, 0.38, 0.280),  # 0.610 / 0.640
    "4:5": (0.05, 0.41, 0.38, 0.280),  # 0.690 / 0.720
    "3:4": (0.05, 0.38, 0.38, 0.280),  # 0.660 / 0.685
    "2:3": (0.05, 0.36, 0.38, 0.280),  # 0.640 / 0.670
    "9:16": (0.05, 0.46, 0.38, 0.280),  # 0.740 / 0.770
    "4:3": (0.05, 0.33, 0.38, 0.280),  # 0.610 / 0.635
    # Short and wide, where canvas above block is under 520px:
    "16:9": (0.05, 0.25, 0.36, 0.310),  # 0.560 / 0.665
    "3:2": (0.05, 0.28, 0.36, 0.300),  # 0.580 / 0.610
    "21:9": (0.05, 0.28, 0.36, 0.300),  # 0.580 / 0.615
}

# How far the vision-located slot may differ from the planned one before we keep the plan.
# Generous on purpose: the point is to catch a box on the wrong side of the frame, not to
# second-guess a 5% shift.
MAX_CENTRE_DRIFT = 0.22
MIN_AREA_RATIO = 0.35
MAX_AREA_RATIO = 2.6

# How much of the located box may fall inside a rectangle it was told to keep clear of
# before the plan wins. Not zero: the box is a model's read of a rendered frame, and a
# percent of it lapping over an edge is measurement noise rather than a collision.
MAX_KEEP_CLEAR_OVERLAP = 0.02

# How much of the located box may fall OUTSIDE the planned slot before it is clamped back into
# it. Same reasoning as the line above and the same kind of number: a few percent lapping over
# an edge is the model's measurement being approximate, not the box being in the wrong place.
#
# Past this it is clamped rather than rejected, because the part inside the plan is still the
# better answer — see `reconcile`.
MAX_OUTSIDE_STAGED = 0.10

# How much of the planned slot the clamped box has to keep to be worth using. Below this the
# product would be pasted into a sliver of the region that was staged for it, and the plan —
# which is what the renderer was actually told to prepare — is the better answer.
MIN_STAGED_SHARE = 0.5


def reserved_slot(format_hint: str | None) -> AnchorSchema:
    """The rectangle stage 7 must leave empty, for a given output format.

    Keyed on the RENDERED aspect (`aspect_for`), not on the delivered ratio, which is why there
    is no `1.91:1` row above and why adding one would be wrong. That format is not a ratio the
    image model accepts: it renders at 16:9 and `formats.deliver` crops ~3.5% off the top and
    bottom, so the fractions the prompt states are read in the 16:9 frame while the ones the
    compositor pastes at are read in the 1200x628 one. The two therefore do not mean the same
    band, and the difference is arranged to fall the safe way round — the composite box lands
    strictly inside the region the render was told about (0.25–0.56 delivered against 0.231–0.566
    staged), rather than a hair outside it. `test_offer_block` holds the direction.
    """
    from services.gemini_image import aspect_for

    x, y, w, h = _SLOTS.get(aspect_for(format_hint), _SLOTS["1:1"])
    return AnchorSchema(x=x, y=y, width=w, height=h)


def describe(slot: AnchorSchema) -> str:
    """The slot as percentages, for the image prompt."""
    return (
        f"x {slot.x:.0%}–{slot.x + slot.width:.0%} of frame width, "
        f"y {slot.y:.0%}–{slot.y + slot.height:.0%} of frame height "
        f"({slot.width:.0%} wide by {slot.height:.0%} tall)"
    )


def describe_free_space(slot: AnchorSchema, block: AnchorSchema | None = None) -> str:
    """The canvas the layout actually has, said as a place rather than as a leftover.

    Two failures pull against each other here, and both were read off finished artwork.
    Describing only "the empty area" gets the layout built across the whole frame and run
    through it: on the wide formats the slot is a tall column down one side, and an image
    model told the gap was "between the headline and the offer block" put the offer panel
    straight into it. But naming the gap as a rectangle of its own gets it *drawn* — a
    rounded panel behind the product on one render, a solid white band straight across the
    canvas on another.

    So the space the elements go in is what gets named, in the positive, and the rest is
    described only as background nothing happens to.

    `block` is the rectangle the studio prints its offer block into, when it is printing one.
    It has to be known here, and this is the subtle part. On the formats where the product is
    banded across the middle, the free space below the product IS the block's own band — so
    without this argument the sentence offers the model, as room for an offer block, the exact
    rectangle section 5b has just told it not to draw one in. That contradiction is what
    produced the double-panel Ariel visual, and a full-width block reintroduces it on seven of
    the eleven formats rather than none.
    """
    if slot.x > 0.5:
        return f"the left-hand {slot.x:.0%} of the canvas width"
    if slot.x + slot.width < 0.5:
        return f"the right-hand {1 - (slot.x + slot.width):.0%} of the canvas width"
    if block is not None:
        return f"the top {slot.y:.0%} of the canvas height, above the product"
    return (
        f"the top {slot.y:.0%} and the bottom {1 - (slot.y + slot.height):.0%} "
        "of the canvas height"
    )


def describe_product_room(block: AnchorSchema) -> str:
    """Where a product the model draws itself may stand, given the block printed below it.

    Not `reserved_slot`. That rectangle is sized for a packshot the compositor *scales to
    fit*, so it can afford to be short and wide — a photograph simply uses less of it. A
    product the model draws is composed, not scaled, and on the tall formats the slot asks
    for a box of aspect 1.79 that a group of three bottles cannot be without shrinking to
    half the width it was given. Handed it, four consecutive renders drew the product at the
    size the composition wanted and let its bases cross the block's top edge instead.

    So the room is described as what it actually is: everything above the block, at full
    width, plus the column of canvas beside it. That column is the part the renders were
    already using and the band never mentioned — measured off the fourth of them, 7,500
    pixels of product were standing in it correctly while the reviewer failed the frame for
    the 12,000 that had crossed the top edge.

    Said in the positive, like `describe_free_space`, and for the same reason: naming the
    block as a thing to avoid gets the product tucked against it, naming the canvas as a
    place to stand gets it placed there.
    """
    beside = 1 - (block.x + block.width)
    room = f"the full width of the canvas above y {block.y:.0%}"
    # The two branches below are for a block narrow enough to stand something beside. No
    # format ships one any more — `offer_block._BLOCKS` is full-width throughout — but this
    # takes an arbitrary rectangle and a narrow block is one edit away, so they stay.
    if beside >= 0.15:
        room += (
            f", and the right-hand {beside:.0%} of the width beside the block, down to "
            f"y {block.y + block.height:.0%}"
        )
    elif block.x >= 0.15:
        room += (
            f", and the left-hand {block.x:.0%} of the width beside the block, down to "
            f"y {block.y + block.height:.0%}"
        )
    else:
        # And with a full-width block, say so. Falling silent here is the tempting fix and
        # the wrong one: the sentence this replaces actively offered a side column, four
        # renders took it up, and a model that is told nothing about the column carries on
        # using the one it used last time. The denial has to be as explicit as the offer was.
        room += (
            ", and that is the whole of it — the offer block runs the full width of the "
            f"frame below y {block.y:.0%} and there is no column of canvas beside it. "
            "Anything standing further down than that is behind the block and covered by it."
        )
    return room


def overlap(a: AnchorSchema, b: AnchorSchema) -> float:
    """The area two rectangles share, in the same fractions-of-the-frame units they use."""
    wide = max(0.0, min(a.x + a.width, b.x + b.width) - max(a.x, b.x))
    tall = max(0.0, min(a.y + a.height, b.y + b.height) - max(a.y, b.y))
    return wide * tall


def intersect(a: AnchorSchema, b: AnchorSchema) -> AnchorSchema | None:
    """The rectangle both cover, or None when that is nothing worth pasting into."""
    x0, y0 = max(a.x, b.x), max(a.y, b.y)
    x1 = min(a.x + a.width, b.x + b.width)
    y1 = min(a.y + a.height, b.y + b.height)
    if x1 - x0 <= 0.01 or y1 - y0 <= 0.01:
        return None
    return AnchorSchema(x=x0, y=y0, width=x1 - x0, height=y1 - y0)


def reconcile(
    planned: AnchorSchema,
    located: AnchorSchema | None,
    keep_clear: AnchorSchema | None = None,
) -> tuple[AnchorSchema, str]:
    """Choose between the slot we asked for and the one vision found.

    Returns the slot to composite into and a short reason, which is worth logging: when a
    visual comes out with the product in an odd place, this is the first thing to check.

    `keep_clear` is a rectangle the product may not be pasted into — in practice the offer
    block, which `services.offer_block` has already printed onto the frame by the time the
    anchor is looked for. The planned slot is guaranteed not to touch it (`_SLOTS` and
    `_BLOCKS` are built to avoid each other, and `test_offer_block` holds them to it), but
    the located one is a fresh answer from a model looking at the artwork and carries no such
    guarantee. Nothing in the anchor call's own tolerances catches it: a box that has slid
    down over the block on a 3:4 frame is the same size as the plan and its centre has moved
    less than `MAX_CENTRE_DRIFT`, so it passes both checks and the packshot goes out through
    the price. The rule is separate from the drift check because it is not about degree —
    a product over the price lockup is wrong by however little it overlaps.

    Whatever comes back is finally clamped into the planned slot, and that is the rule the
    others cannot express. The planned slot is not merely where the product was *expected* — it
    is the rectangle section 6 of the composition prompt named, by percentage, as the region to
    stage: the board, the garnish, the pool of light. Ground outside it was prepared for
    something else.

    So a located box that reaches outside it is not a correction, it is a relocation, and the
    drift and area gates above both permit one. A 9:16 story came back with the box at
    x 0.0-0.678, y 0.318-0.713 against a plan of x 0.05-0.43, y 0.46-0.74: area ratio 2.52
    under a 2.6 ceiling, centre drift 0.099 under a 0.22 ceiling, no overlap with the offer
    block. Both gates passed, and 64% of the box — and so of the packshot scaled to fill it —
    landed outside the staged region, across the grilled meat the render had staged beside it,
    starting flush at x 0.0 where every other element in this system keeps a 3.5-5% margin.

    Clamped rather than rejected, because the part inside the plan is still the better answer:
    it is where the model actually saw the staging, only bounded by where the staging was asked
    for. The frame margin comes back for free, since every planned slot has one.
    """
    if located is None:
        return planned, "planned (no anchor returned)"

    if located.width <= 0.01 or located.height <= 0.01:
        return planned, "planned (located box degenerate)"

    located_area = max(1e-6, located.width * located.height)
    if keep_clear is not None:
        shared = overlap(located, keep_clear) / located_area
        if shared > MAX_KEEP_CLEAR_OVERLAP:
            return planned, f"planned (located box is {shared:.0%} inside the offer block)"

    area_ratio = located_area / max(1e-6, planned.width * planned.height)
    drift = max(
        abs((located.x + located.width / 2) - (planned.x + planned.width / 2)),
        abs((located.y + located.height / 2) - (planned.y + planned.height / 2)),
    )
    if not (MIN_AREA_RATIO <= area_ratio <= MAX_AREA_RATIO):
        return planned, f"planned (located area ratio {area_ratio:.2f} out of range)"
    if drift > MAX_CENTRE_DRIFT:
        return planned, f"planned (located centre drifted {drift:.2f})"

    # And finally: inside the region the render was told to stage. See the docstring.
    outside = 1 - overlap(located, planned) / located_area
    if outside <= MAX_OUTSIDE_STAGED:
        return located, "located"

    clamped = intersect(located, planned)
    if clamped is None:
        return planned, "planned (located box falls outside the staged region entirely)"

    kept = (clamped.width * clamped.height) / max(1e-6, planned.width * planned.height)
    if kept < MIN_STAGED_SHARE:
        return planned, (
            f"planned (located box was {outside:.0%} outside the staged region and keeps only "
            f"{kept:.0%} of it)"
        )
    return clamped, f"located, clamped into the staged region ({outside:.0%} was outside it)"
