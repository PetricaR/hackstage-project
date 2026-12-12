"""Seed the app with real Carrefour Romania reference creative and its Brand DNA.

    uv run python seed_carrefour.py [--base http://localhost:8000]

The two source visuals are Carrefour Romania "Act for Good" promo ads. The technique and
Brand DNA values below were read off the artwork itself — palette hexes sampled from the
pixels, geometry measured as a share of frame — rather than generated, so the app has an
accurate baseline to match and compose against even with no Gemini key present.

Re-runnable: it reuses the brand if it already exists.
"""

import argparse
import logging
import sys
from pathlib import Path

import httpx

BRAND_NAME = "Carrefour Romania"
ASSETS = Path(__file__).parent / "seed_assets"

# --- The two reference visuals, with technique read off the artwork -------------------

REFERENCES = [
    {
        "file": "carrefour-ro-coacaze-1x1.png",
        "technique": {
            "layout_archetype": (
                "Square stack: symbol logo top-left; 2-line rotated headline across the "
                "upper third; product cut-out centred at mid-frame; full-width rounded "
                "crimson offer panel across the lower 35% (x 16%-92%, y 58%-92%); single "
                "footer line centred at the base"
            ),
            "visual_hierarchy": (
                "Discount figure first (largest element on the panel), then the product "
                "(isolated against plain ground), then the rotated headline, then the "
                "two-price lockup, then the yellow loyalty badge, then the footer line"
            ),
            "background_treatment": (
                "Radial blue gradient; lightest point upper-centre at ~49% across and ~19% "
                "down (#5785C0), falling to near-black navy at the corners (#061E5A). "
                "Frame has a large corner radius"
            ),
            "colour_role_distribution": (
                "~62% navy gradient ground, ~24% crimson offer panel (#881427 left to "
                "#A11227 right), ~9% white type, ~3% yellow loyalty badge (#FDDE00), "
                "~2% product red"
            ),
            "typographic_treatment": (
                "Heavy condensed grotesque throughout; ~5x scale contrast between the '-44%' "
                "figure and the product descriptor; headline and discount in italic caps; "
                "labels in small upright caps"
            ),
            "headline_treatment": (
                "White heavy condensed italic caps on two lines, rotated ~5° "
                "counter-clockwise (rising left to right); first line mixes two sizes so the "
                "provocation dominates and the qualifier recedes; second line set larger and "
                "full width"
            ),
            "product_placement": (
                "Photographic cut-out on plain ground, centred horizontally, occupying "
                "~30% of frame height between the headline and the offer panel; punnet "
                "shown three-quarter from slightly above; no hard shadow"
            ),
            "discount_badge_handling": (
                "'-44%' in oversized white italic condensed caps with a superscript percent "
                "sign, at the left end of the offer panel, ~18% of frame width. Separate "
                "yellow (#FDDE00) rounded-square loyalty badge at the right end, navy caps "
                "wording over a circular programme roundel"
            ),
            "price_lockup": (
                "Two prices stacked at the panel's centre-right, separated from the discount "
                "figure by a thin vertical white rule: full price labelled 'PREȚ ÎNTREG' "
                "above, members' price labelled 'PREȚ CU AFG' below. Each price is a large "
                "integer with the currency and decimals set as a small stacked pair to its "
                "right ('8' + LEI/99)"
            ),
            "date_and_legal": (
                "Validity range '08 iulie – 14 iulie' in small white text at the top-right "
                "of the offer panel; origin and quality line 'țară de origine România, "
                "calitatea I' as a second line under the product name, in a lighter weight"
            ),
            "footer_treatment": (
                "Single small white app-promotion line centred on the base of the frame, "
                "outside the offer panel, on the navy ground"
            ),
            "copy_density": (
                "Medium — 2 headline lines, product name with quantity, origin/quality line, "
                "discount figure, two labelled prices, badge wording, date range, footer line"
            ),
            "format": "1:1",
            "channel": "Social",
        },
    },
    {
        "file": "carrefour-ro-cartofi-16x9.png",
        "technique": {
            "layout_archetype": (
                "Wide split: full horizontal wordmark top-centre-left; 3-line rotated "
                "headline filling the left half; rounded crimson offer panel lower-left "
                "(x 3%-51%, y 55%-93%); product cut-out occupying the right third and "
                "running nearly full height; footer line bottom-right under the product"
            ),
            "visual_hierarchy": (
                "Product first (largest single object, right third), then the discount "
                "figure, then the rotated headline, then the two-price lockup, then the "
                "yellow loyalty badge, then the footer line"
            ),
            "background_treatment": (
                "Radial blue gradient; lightest point upper-centre at ~48% across and ~26% "
                "down (#5A87C1), falling to near-black navy bottom-right (#01143F). Large "
                "corner radius on the frame"
            ),
            "colour_role_distribution": (
                "~66% navy gradient ground, ~17% crimson offer panel (#840D20 to #A00F26), "
                "~9% white type, ~3% yellow loyalty badge (#FDDE00), ~5% product neutrals"
            ),
            "typographic_treatment": (
                "Heavy condensed grotesque; ~4x scale contrast between the '-21%' figure and "
                "the product descriptor; headline in italic caps at three sizes; price "
                "labels in small upright caps"
            ),
            "headline_treatment": (
                "White heavy condensed italic caps on three lines, rotated ~4° "
                "counter-clockwise, each line a different size — largest on the first and "
                "third, smallest on the connecting middle line — left-aligned to a common "
                "rising baseline"
            ),
            "product_placement": (
                "Photographic cut-out on plain ground in the right third, ~85% of frame "
                "height, shot straight-on, bottom-weighted, no hard shadow"
            ),
            "discount_badge_handling": (
                "'-21%' in oversized white italic condensed caps with superscript percent, at "
                "the left end of the offer panel. Yellow (#FDDE00) rounded-square loyalty "
                "badge at the panel's right end with navy caps wording and programme roundel"
            ),
            "price_lockup": (
                "Two prices stacked right of centre in the panel, separated by a thin "
                "vertical white rule: 'PREȚ ÎNTREG' above, 'PREȚ CU AFG' below, each a large "
                "integer with currency and decimals as a small stacked pair to its right "
                "('18' + LEI/99)"
            ),
            "date_and_legal": (
                "Validity range '22 iulie – 28 iulie' in small white text at the top-right of "
                "the offer panel; quality and weight line 'calitatea I, 5 kg' as a second "
                "line under the product name"
            ),
            "footer_treatment": (
                "Single small white app-promotion line right-aligned at the base of the "
                "frame, beneath the product, on the navy ground"
            ),
            "copy_density": (
                "Medium — 3 headline lines, product name, quality/weight line, discount "
                "figure, two labelled prices, badge wording, date range, footer line"
            ),
            "format": "16:9",
            "channel": "Display",
        },
    },
]

# --- Brand DNA: the constants that hold across both -----------------------------------

BRAND_DNA = {
    "palette": (
        "Ground: navy radial gradient, highlight #5785C0 falling to #061E5A / #01143F at the "
        "corners. Offer panel: crimson gradient #881427 (left) to #A11227 (right). Loyalty "
        "badge: yellow #FDDE00 with navy wording. Type: white #FFFFFF throughout"
    ),
    "background_system": (
        "Radial blue gradient on every asset, highlight upper-centre at ~48% across and "
        "~20-26% down, falling to near-black navy at the far corners. Frame carries a large "
        "corner radius. Products always sit on plain gradient, never on a photographic scene"
    ),
    "logo_lockups": (
        "Two lockups, both reversed in white: symbol-only mark used top-left on square "
        "formats; full horizontal wordmark 'Carrefour' plus symbol used top-centre-left on "
        "wide formats. Never placed on the offer panel, never in brand blue on the navy ground"
    ),
    "logo_usage": (
        "Reversed white, top of frame, ~15-20% of frame width, clear of the headline and "
        "always on the gradient ground"
    ),
    "clear_space": (
        "Minimum one logo-height of clear space around the mark; frame margin ~4% of the "
        "shorter edge; the offer panel is inset ~3-4% from the frame edges"
    ),
    "type_system": (
        "Heavy condensed grotesque italic caps for headlines and discount figures; medium "
        "sans for product names; regular sans for origin/quality lines, dates and the footer; "
        "small upright caps for price labels"
    ),
    "headline_system": (
        "All caps, italic, rotated 4-5° counter-clockwise on a rising baseline, 2-3 lines "
        "with deliberately mixed sizes so one phrase dominates. Opens with the fixed "
        "provocation 'ASTA NU-I O RECLAMĂ.' and resolves into a campaign-specific second "
        "clause ('ESTE OFERTA TA DE SEZON', 'E BAZA PENTRU CINA TA DE AZI.')"
    ),
    "price_lockup_rules": (
        "Always show both prices, never one: full price labelled 'PREȚ ÎNTREG' above the "
        "members' price labelled 'PREȚ CU AFG', separated from the discount figure by a thin "
        "vertical white rule. Each price is a large integer with 'LEI' and the decimals set "
        "as a small two-line stack immediately to its right. Discount figure always carries a "
        "superscript percent sign"
    ),
    "loyalty_badge": (
        "Yellow #FDDE00 rounded square reading 'PREȚ REDUS CU' in navy caps above the "
        "circular Act For Good roundel; always at the right-hand end of the offer panel"
    ),
    "mandatory_footer": "Descoperă toate ofertele din aplicația Carrefour",
    "recurring_visual_devices": (
        "Large-radius rounded crimson offer panel; thin vertical white rules separating price "
        "blocks; superscript percent sign on the discount figure; photographic cut-out "
        "products with no background; validity date range at the panel's top-right"
    ),
    "tone_of_voice": (
        "Direct second person, short declarative sentences in caps, value-led. Recurring "
        "formula: deny that it is an ad, then assert what it actually is for the reader "
        "('ASTA NU-I O RECLAMĂ. E ...')"
    ),
    "language": "RO",
    # Reviewed against the source artwork, so extraction must not overwrite it.
    "locked": True,
}



async def auto_seed_carrefour(session) -> None:
    """Async direct DB seed for Carrefour Romania brand, reference assets & Brand DNA."""
    from sqlmodel import select

    from core import storage
    from models.core import Brand, BrandDNA, ReferenceAsset

    # 1. Create or reuse Brand
    result = await session.execute(select(Brand).where(Brand.name == BRAND_NAME))
    brand = result.scalar_one_or_none()
    if brand is None:
        brand = Brand(name=BRAND_NAME)
        session.add(brand)
        await session.commit()
        await session.refresh(brand)

    # 2. Seed References if missing
    existing_refs = (
        await session.execute(
            select(ReferenceAsset).where(ReferenceAsset.brand_id == brand.id)
        )
    ).scalars().all()
    existing_filenames = {r.filename for r in existing_refs if r.filename}

    for ref in REFERENCES:
        fname = ref["file"]
        if fname in existing_filenames:
            continue
        asset_file = ASSETS / fname
        if not asset_file.is_file():
            # Skipping in silence leaves the app looking seeded — the brand is there and its
            # DNA is there, because neither needs a file — with an empty reference library
            # and no explanation anywhere for why matching never returns anything.
            logging.getLogger(__name__).warning(
                "seed reference %s is missing from %s — the brand will start with an empty "
                "reference library and matching will have nothing to rank",
                fname, ASSETS,
            )
            continue
        data = asset_file.read_bytes()
        image_asset_id = storage.put(data, "image/png")
        tech = ref["technique"]
        ref_asset = ReferenceAsset(
            brand_id=brand.id,
            image_asset_id=image_asset_id,
            filename=fname,
            analyzed=False,
            **tech,
        )
        # Stage 6 skips any asset without an embedding, so a seeded reference that never
        # got one is invisible to matching and the composition prompt loses its structural
        # technique entirely — silently, since the pipeline still produces a visual.
        # `analyzed` is therefore set from the embed, not before it: a reference the UI
        # shows as analysed is one stage 6 can actually rank.
        try:
            from services import gemini_embed

            ref_asset.embedding = await gemini_embed.embed_document(
                gemini_embed.reference_to_text(ref_asset)
            )
            ref_asset.analyzed = True
        except Exception as exc:  # noqa: BLE001 — seeding must not block startup
            logging.getLogger(__name__).exception("could not embed seed reference %s", fname)
            ref_asset.error = f"seeded but not embedded: {exc}"
        session.add(ref_asset)

    # 3. Seed or lock Brand DNA
    dna = await session.get(BrandDNA, brand.id)
    if dna is None:
        dna = BrandDNA(brand_id=brand.id, source_asset_count=len(REFERENCES), **BRAND_DNA)
        session.add(dna)
    else:
        for k, v in BRAND_DNA.items():
            setattr(dna, k, v)
        dna.source_asset_count = len(REFERENCES)
        session.add(dna)

    # 4. Seed sample product packshots
    from models.core import Product

    products_to_seed = [
        ("Coacăze românești 125g", "packshot-coacaze.png"),
        ("Cartofi noi românești 5kg", "packshot-cartofi.png"),
    ]
    existing_products = (
        await session.execute(select(Product).where(Product.brand_id == brand.id))
    ).scalars().all()
    existing_product_names = {p.name for p in existing_products}

    from services import cutout

    for pname, pfname in products_to_seed:
        if pname not in existing_product_names:
            pfile = ASSETS / pfname
            if not pfile.is_file():
                logging.getLogger(__name__).warning(
                    "seed packshot %s is missing from %s — %r will have no packshot on file, "
                    "so a brief naming it falls through to packshot sourcing",
                    pfname, ASSETS, pname,
                )
            else:
                # Same treatment an uploaded packshot gets: key the backdrop out, so the
                # seeded products composite as products rather than as photo crops.
                pdata = cutout.cut_out(pfile.read_bytes())
                pass_id = storage.put(pdata, "image/png")
                product = Product(
                    brand_id=brand.id,
                    name=pname,
                    packshot_asset_id=pass_id,
                    packshot_note=cutout.inspect(pdata),
                )
                session.add(product)

    await session.commit()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8000")
    args = parser.parse_args()
    api = f"{args.base.rstrip('/')}/api"

    missing = [r["file"] for r in REFERENCES if not (ASSETS / r["file"]).is_file()]
    if missing:
        print(f"missing seed assets in {ASSETS}: {', '.join(missing)}", file=sys.stderr)
        return 1

    with httpx.Client(timeout=120) as client:
        try:
            client.get(f"{api}/health").raise_for_status()
        except Exception as exc:  # noqa: BLE001
            print(f"cannot reach the API at {args.base}: {exc}", file=sys.stderr)
            print("start it with ./start.sh serve", file=sys.stderr)
            return 1

        # --- brand (reuse if present, so the script is re-runnable) ---
        brands = client.get(f"{api}/brands").json()
        brand = next((b for b in brands if b["name"] == BRAND_NAME), None)
        if brand is None:
            brand = client.post(f"{api}/brands", json={"name": BRAND_NAME}).json()
            print(f"created brand {BRAND_NAME} ({brand['id'][:8]})")
        else:
            print(f"reusing brand {BRAND_NAME} ({brand['id'][:8]})")
        bid = brand["id"]

        existing = {r["filename"] for r in client.get(f"{api}/brands/{bid}/references").json()}

        # --- stage 4: upload each reference, then write the measured technique ---
        for ref in REFERENCES:
            name = ref["file"]
            if name in existing:
                print(f"  {name}: already uploaded, skipping")
                continue

            data = (ASSETS / name).read_bytes()
            response = client.post(
                f"{api}/brands/{bid}/references",
                files=[("files", (name, data, "image/png"))],
            )
            response.raise_for_status()
            asset_id = response.json()[0]["id"]

            # Overwrite whatever the analysis pass produced with the values measured off
            # the artwork. PATCH re-embeds, so matching ranks on these.
            patched = client.patch(
                f"{api}/brands/{bid}/references/{asset_id}", json=ref["technique"]
            )
            patched.raise_for_status()
            print(f"  {name}: uploaded + technique set ({ref['technique']['format']})")

        # --- stage 5: set and lock Brand DNA ---
        dna = client.put(f"{api}/brands/{bid}/dna", json=BRAND_DNA)
        dna.raise_for_status()
        body = dna.json()
        print(
            f"brand DNA set: v{body['version']}, locked={body['locked']}, "
            f"lang={body['language']}"
        )

    print("\nseeded. open the app and pick 'Carrefour Romania' in the brand selector.")
    return 0



if __name__ == "__main__":
    raise SystemExit(main())
