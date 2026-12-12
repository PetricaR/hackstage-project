"""Deleting a campaign.

A studio accumulates rejected campaigns faster than approved ones, and every one of them
is holding two 2K PNGs. So the delete has to take the images with it — a button that only
removes the row leaves the disk filling up with artwork nobody can see or reach.

What it must NOT take is anything the campaign merely used. The brand, its reference
library, its Brand DNA and its products are the studio's standing setup; a campaign that
happened to source a packshot is not the reason that packshot exists.
"""

from core import storage
from models.core import Brief, BriefExtraction, GeneratedVisual

BRIEF_TEXT = """
Campanie pentru coacăze românești, caserolă 125g, la 7,99 lei.
Format 1:1 pentru social. Perioada 22 iulie - 4 august.
"""


async def _composed_campaign(client, brand, png_bytes):
    """A campaign taken all the way through to a rendered visual."""
    await client.post(
        "/api/products",
        data={"brand_id": brand["id"], "name": "Coacăze românești 125g"},
        files={"file": ("packshot.png", png_bytes((300, 300)), "image/png")},
    )
    await client.post(
        f"/api/brands/{brand['id']}/references",
        files=[("files", ("ref.png", png_bytes((512, 512)), "image/png"))],
    )
    brief_id = (
        await client.post("/api/briefs", json={"brand_id": brand["id"], "raw_text": BRIEF_TEXT})
    ).json()["id"]
    await client.post(f"/api/briefs/{brief_id}/extract")
    await client.post(f"/api/briefs/{brief_id}/match")
    await client.post(f"/api/briefs/{brief_id}/compose", json={})

    visual = (await client.get(f"/api/briefs/{brief_id}/visual")).json()
    assert visual["status"] == "composed", visual.get("error")
    return brief_id, visual


async def test_deleting_a_campaign_takes_its_images_with_it(client, brand, png_bytes):
    brief_id, visual = await _composed_campaign(client, brand, png_bytes)
    assets = {visual["scene_image_asset_id"], visual["final_image_asset_id"]}
    assert all(storage.exists(a) for a in assets)

    response = await client.delete(f"/api/briefs/{brief_id}")

    assert response.status_code == 204
    assert not any(storage.exists(a) for a in assets), "the artwork must not outlive the row"


async def test_the_campaign_is_gone_from_the_list_and_the_api(client, brand, png_bytes):
    brief_id, _ = await _composed_campaign(client, brand, png_bytes)

    await client.delete(f"/api/briefs/{brief_id}")

    assert (await client.get(f"/api/briefs/{brief_id}")).status_code == 404
    listed = (await client.get("/api/briefs")).json()
    assert brief_id not in [b["id"] for b in listed]


async def test_the_rows_that_hang_off_the_brief_go_too(client, brand, png_bytes):
    """A left-behind extraction or visual is a foreign key pointing at nothing."""
    from sqlmodel import select

    from core.db import async_session_maker

    brief_id, _ = await _composed_campaign(client, brand, png_bytes)

    await client.delete(f"/api/briefs/{brief_id}")

    async with async_session_maker() as session:
        assert await session.get(Brief, brief_id) is None
        assert await session.get(BriefExtraction, brief_id) is None
        visuals = (
            await session.execute(
                select(GeneratedVisual).where(GeneratedVisual.brief_id == brief_id)
            )
        ).scalars().all()
        assert visuals == []


async def test_the_brands_standing_setup_survives(client, brand, png_bytes):
    """The library and the products outlive any one campaign, and are what the next one is
    built from."""
    brief_id, _ = await _composed_campaign(client, brand, png_bytes)
    references = (await client.get(f"/api/brands/{brand['id']}/references")).json()
    products = (await client.get(f"/api/products?brand_id={brand['id']}")).json()
    assert references and products

    await client.delete(f"/api/briefs/{brief_id}")

    brands = (await client.get("/api/brands")).json()
    assert brand["id"] in [b["id"] for b in brands]
    assert (await client.get(f"/api/brands/{brand['id']}/references")).json() == references
    assert (await client.get(f"/api/products?brand_id={brand['id']}")).json() == products
    for reference in references:
        assert storage.exists(reference["image_asset_id"]), "a reference image was deleted"
    for product in products:
        assert storage.exists(product["packshot_asset_id"]), "a packshot was deleted"


async def test_deleting_a_campaign_that_never_rendered_anything(client, brand):
    """A draft has no visual and no images. It still deletes."""
    brief_id = (
        await client.post("/api/briefs", json={"brand_id": brand["id"], "raw_text": "ceva"})
    ).json()["id"]

    assert (await client.delete(f"/api/briefs/{brief_id}")).status_code == 204
    assert (await client.get(f"/api/briefs/{brief_id}")).status_code == 404


async def test_deleting_a_campaign_twice_is_a_404_not_a_crash(client, brand):
    """Two tabs open on the same list, both with a delete button."""
    brief_id = (
        await client.post("/api/briefs", json={"brand_id": brand["id"], "raw_text": "ceva"})
    ).json()["id"]

    assert (await client.delete(f"/api/briefs/{brief_id}")).status_code == 204
    assert (await client.delete(f"/api/briefs/{brief_id}")).status_code == 404


async def test_deleting_an_unknown_campaign_is_a_404(client):
    assert (await client.delete("/api/briefs/nu-exista")).status_code == 404


# --- the storage primitive underneath -------------------------------------------------


def test_storage_delete_reports_whether_there_was_anything_to_delete():
    asset_id = storage.put(b"\x89PNG\r\n\x1a\n", "image/png")
    assert storage.exists(asset_id)

    assert storage.delete(asset_id) is True
    assert storage.delete(asset_id) is False, "already gone is not an error"
    assert not storage.exists(asset_id)


def test_storage_delete_shrugs_off_ids_that_cannot_name_anything():
    """Every one of these is a way of already being finished, not a way of failing."""
    assert storage.delete(None) is False
    assert storage.delete("") is False
    assert storage.delete("never-existed.png") is False
    assert storage.delete("../../etc/passwd") is False


async def test_an_uncomposited_visual_stores_one_image_under_two_ids(client, brand):
    """Scene and final are the same asset when nothing was composited. Deleting must not
    count on them being two files, nor trip over the same one twice."""
    from core.db import async_session_maker

    brief_id = (
        await client.post("/api/briefs", json={"brand_id": brand["id"], "raw_text": "ceva"})
    ).json()["id"]
    shared = storage.put(b"\x89PNG\r\n\x1a\n", "image/png")
    async with async_session_maker() as session:
        session.add(
            GeneratedVisual(
                brief_id=brief_id,
                scene_image_asset_id=shared,
                final_image_asset_id=shared,
                status="composed",
            )
        )
        await session.commit()

    assert (await client.delete(f"/api/briefs/{brief_id}")).status_code == 204
    assert not storage.exists(shared)
