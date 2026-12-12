"""Stage 8 supply side — real product packshots at full quality."""

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from sqlmodel import select
from starlette.concurrency import run_in_threadpool

from api.deps import SessionDep
from api.routes_brands import _read_image
from core import storage
from models.core import Brand, Product
from schemas.api import ProductRead, ProductSourceRequest
from services import cutout, packshot_sourcing

router = APIRouter(prefix="/products", tags=["products"])


@router.post("", response_model=ProductRead, status_code=201)
async def create_product(
    session: SessionDep,
    brand_id: str = Form(...),
    name: str = Form(...),
    file: UploadFile = File(...),
    keep_background: bool = Form(False),
) -> ProductRead:
    """Upload a packshot.

    Stored at full resolution — this is the image that gets composited into the final
    visual, so it must not be downsampled — but with its background keyed out first. A
    packshot that carries its own backdrop composites as a rectangle of someone else's
    background sitting on the brand gradient, which no amount of prompting downstream can
    repair. Send `keep_background=true` to store the file untouched.
    """
    if await session.get(Brand, brand_id) is None:
        raise HTTPException(404, "brand not found")

    data = await _read_image(file)
    if not keep_background:
        # Keying is CPU-bound and takes seconds on a large upload, so it goes to a thread
        # rather than stalling the event loop for every other request in flight.
        data = await run_in_threadpool(cutout.cut_out, data)

    product = Product(
        brand_id=brand_id,
        name=name,
        packshot_asset_id=storage.put(data, "image/png"),
        packshot_note=cutout.inspect(data),
    )
    session.add(product)
    await session.commit()
    await session.refresh(product)
    return ProductRead(**product.model_dump(exclude={"created_at"}))


@router.post("/source", response_model=ProductRead, status_code=201)
async def source_product(
    session: SessionDep,
    payload: ProductSourceRequest,
) -> ProductRead:
    """Create a product by name, finding its packshot rather than being handed one.

    Tries the Carrefour promotions feed, then the open web, then generation — see
    `services/packshot_sourcing`. The provenance of whatever it finds is written onto the
    product, because the three are not interchangeable: only the first is the retailer's
    own published photograph of the thing being advertised.

    A hit on the feed also brings back the offer itself — price, previous price, discount,
    validity window — stored on the product for the copy deck to typeset instead of the
    marketer retyping figures the retailer has already published.
    """
    if await session.get(Brand, payload.brand_id) is None:
        raise HTTPException(404, "brand not found")

    sourced = await packshot_sourcing.source_packshot(payload.name, payload.promo_date)
    if sourced is None:
        raise HTTPException(
            404,
            f"no packshot could be found for {payload.name!r} in the Carrefour promotions "
            "feed, on the web, or by generation — upload one with POST /api/products",
        )

    note = sourced.note
    quality = cutout.inspect(sourced.image_bytes)
    if quality:
        note = f"{note} {quality}"

    product = Product(
        brand_id=payload.brand_id,
        name=payload.name,
        packshot_asset_id=storage.put(sourced.image_bytes, "image/png"),
        packshot_note=note,
        packshot_source=sourced.source,
        packshot_origin=sourced.origin_url,
        packshot_is_photograph=sourced.is_photograph,
        promotion=sourced.promotion or {},
    )
    session.add(product)
    await session.commit()
    await session.refresh(product)
    return ProductRead(**product.model_dump(exclude={"created_at"}))


@router.get("", response_model=list[ProductRead])
async def list_products(session: SessionDep, brand_id: str | None = None) -> list[ProductRead]:
    statement = select(Product).order_by(Product.name)
    if brand_id:
        statement = statement.where(Product.brand_id == brand_id)
    products = (await session.execute(statement)).scalars().all()
    return [ProductRead(**p.model_dump(exclude={"created_at"})) for p in products]


@router.get("/promotions")
async def get_promotions() -> dict:
    """Fetch active Carrefour weekly promotions feed for frontend catalog browsing."""
    feed = await packshot_sourcing.fetch_feed()
    if not feed:
        return {"products": []}

    products = packshot_sourcing._promotion_products(feed)
    items = []
    for p in products:
        name = p.get("Name")
        if not name:
            continue
        pricing = p.get("Pricing", {})
        items.append({
            "id": str(p.get("ProductId") or p.get("SKU") or name),
            "name": name,
            "sku": p.get("SKU", ""),
            "img_url": p.get("ImgUrl", ""),
            "price": pricing.get("Price"),
            "old_price": pricing.get("OldPrice"),
            "discount_percent": pricing.get("Discount", ""),
            "is_food": p.get("IsFood", True),
            "is_bio": p.get("IsBio", False),
            "made_in_romania": p.get("MadeInRomania", False),
        })
    return {"products": items}


@router.delete("/{product_id}", status_code=204)
async def delete_product(product_id: str, session: SessionDep) -> None:
    product = await session.get(Product, product_id)
    if product is None:
        raise HTTPException(404, "product not found")
    await session.delete(product)
    await session.commit()

