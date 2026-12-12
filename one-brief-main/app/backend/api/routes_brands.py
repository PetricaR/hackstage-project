"""Brands, plus stages 4 and 5 — the reference library and Brand DNA."""

from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from sqlmodel import select

from api.deps import SessionDep
from core import storage
from models.core import Brand, BrandDNA, ReferenceAsset
from schemas.api import (
    BrandCreate,
    BrandDNARead,
    BrandDNAWrite,
    BrandRead,
    ReferenceAssetRead,
    ReferenceTechniqueWrite,
)
from services import compositing, pipeline

router = APIRouter(prefix="/brands", tags=["brands"])

ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024


async def _read_image(upload: UploadFile) -> bytes:
    if upload.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            415, f"unsupported image type {upload.content_type!r}; use PNG, JPEG or WebP"
        )
    data = await upload.read()
    if not data:
        raise HTTPException(400, "empty upload")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "image larger than 20MB")
    try:
        return compositing.to_png(data)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(400, f"could not read image: {exc}") from exc


@router.post("", response_model=BrandRead, status_code=201)
async def create_brand(payload: BrandCreate, session: SessionDep) -> BrandRead:
    brand = Brand(name=payload.name)
    session.add(brand)
    await session.commit()
    await session.refresh(brand)
    return BrandRead(id=brand.id, name=brand.name)


@router.get("", response_model=list[BrandRead])
async def list_brands(session: SessionDep) -> list[BrandRead]:
    brands = (await session.execute(select(Brand).order_by(Brand.name))).scalars().all()
    return [BrandRead(id=b.id, name=b.name) for b in brands]


@router.post("/{brand_id}/references", response_model=list[ReferenceAssetRead], status_code=202)
async def upload_references(
    brand_id: str,
    background: BackgroundTasks,
    session: SessionDep,
    files: list[UploadFile] = File(...),
) -> list[ReferenceAssetRead]:
    """Stage 4 — upload past visuals. Analysis (and the stage-5 Brand DNA refresh) runs in
    the background; poll the reference list for `analyzed`."""
    if await session.get(Brand, brand_id) is None:
        raise HTTPException(404, "brand not found")

    created: list[ReferenceAsset] = []
    for upload in files:
        data = await _read_image(upload)
        asset = ReferenceAsset(
            brand_id=brand_id,
            image_asset_id=storage.put(data, "image/png"),
            filename=upload.filename,
        )
        session.add(asset)
        created.append(asset)

    await session.commit()
    for asset in created:
        await session.refresh(asset)
    # One task for the whole batch: FastAPI runs background tasks one after another, so a
    # task per file made an upload take as long as its files' analyses added together. The
    # batch analyses them together and then runs stage 5 once at the end, which is what it
    # wants anyway — refreshing per asset would repeat the same multi-image extraction once
    # per file and inflate the DNA version by the size of the upload.
    background.add_task(
        pipeline.analyze_reference_assets, [asset.id for asset in created], brand_id
    )

    return [ReferenceAssetRead(**a.model_dump()) for a in created]


@router.get("/{brand_id}/references", response_model=list[ReferenceAssetRead])
async def list_references(brand_id: str, session: SessionDep) -> list[ReferenceAssetRead]:
    assets = (
        await session.execute(
            select(ReferenceAsset)
            .where(ReferenceAsset.brand_id == brand_id)
            .order_by(ReferenceAsset.created_at.desc())
        )
    ).scalars().all()
    return [ReferenceAssetRead(**a.model_dump()) for a in assets]


@router.delete("/{brand_id}/references/{reference_id}", status_code=204)
async def delete_reference(brand_id: str, reference_id: str, session: SessionDep) -> None:
    asset = await session.get(ReferenceAsset, reference_id)
    if asset is None or asset.brand_id != brand_id:
        raise HTTPException(404, "reference asset not found")
    await session.delete(asset)
    await session.commit()


@router.get("/{brand_id}/dna", response_model=BrandDNARead)
async def get_brand_dna(brand_id: str, session: SessionDep) -> BrandDNARead:
    """Stage 5 — the brand constants extracted from the reference uploads."""
    dna = await session.get(BrandDNA, brand_id)
    if dna is None:
        raise HTTPException(404, "no brand DNA yet — upload reference visuals first")
    return BrandDNARead(**dna.model_dump())


@router.put("/{brand_id}/dna", response_model=BrandDNARead)
async def set_brand_dna(
    brand_id: str, payload: BrandDNAWrite, session: SessionDep
) -> BrandDNARead:
    """Set Brand DNA by hand, and optionally lock it.

    Extraction is a starting point, not an authority — a wrong palette or logo rule is
    reproduced into every visual the brand ever generates. Set `locked: true` to stop
    background re-extraction from overwriting reviewed values.
    """
    if await session.get(Brand, brand_id) is None:
        raise HTTPException(404, "brand not found")

    dna = await session.get(BrandDNA, brand_id) or BrandDNA(brand_id=brand_id)
    updates = payload.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in updates.items():
        setattr(dna, field, value)
    if updates:
        dna.version += 1
        dna.updated_at = datetime.now(timezone.utc)

    session.add(dna)
    await session.commit()
    await session.refresh(dna)
    return BrandDNARead(**dna.model_dump())


@router.patch("/{brand_id}/references/{reference_id}", response_model=ReferenceAssetRead)
async def update_reference(
    brand_id: str,
    reference_id: str,
    payload: ReferenceTechniqueWrite,
    background: BackgroundTasks,
    session: SessionDep,
) -> ReferenceAssetRead:
    """Correct a reference asset's extracted technique.

    Re-embeds afterwards, so the matching engine ranks on the corrected values rather than
    the ones being replaced.
    """
    asset = await session.get(ReferenceAsset, reference_id)
    if asset is None or asset.brand_id != brand_id:
        raise HTTPException(404, "reference asset not found")

    for field, value in payload.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(asset, field, value)
    asset.analyzed = True
    asset.error = None
    session.add(asset)
    await session.commit()
    await session.refresh(asset)

    background.add_task(pipeline.reembed_reference_asset, reference_id)
    return ReferenceAssetRead(**asset.model_dump())


@router.post("/{brand_id}/dna/refresh", status_code=202)
async def refresh_brand_dna(
    brand_id: str, background: BackgroundTasks, session: SessionDep
) -> dict:
    """Re-derive Brand DNA from the brand's most recent reference uploads."""
    if await session.get(Brand, brand_id) is None:
        raise HTTPException(404, "brand not found")
    background.add_task(pipeline.refresh_brand_dna, brand_id)
    return {"status": "refreshing"}


@router.put("/{brand_id}/dna/logo", response_model=BrandDNARead)
async def upload_logo(
    brand_id: str,
    session: SessionDep,
    file: UploadFile = File(...),
) -> BrandDNARead:
    """The logo is passed to the composition model as a reference so it renders correctly
    rather than being approximated."""
    if await session.get(Brand, brand_id) is None:
        raise HTTPException(404, "brand not found")

    data = await _read_image(file)
    dna = await session.get(BrandDNA, brand_id) or BrandDNA(brand_id=brand_id)
    dna.logo_asset_id = storage.put(data, "image/png")
    session.add(dna)
    await session.commit()
    await session.refresh(dna)
    return BrandDNARead(**dna.model_dump())
