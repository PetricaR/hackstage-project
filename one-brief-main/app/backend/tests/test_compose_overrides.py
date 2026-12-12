"""The overrides `POST /compose` accepts from the client.

All three name something on the server, and all three are checked before the background job
starts. A rejected override is an error the marketer sees; an ignored one is artwork that
came out wrong for a reason nothing on screen explains.
"""

BRIEF_TEXT = (
    "Coacăze roșii, caserolă 125 g, −44% cu Act For Good, valabil 22–28 iulie 2026. "
    "Post social 1:1 pentru familii, ton proaspăt de sezon."
)


async def _matched_brief(client, brand) -> str:
    created = await client.post(
        "/api/briefs", json={"brand_id": brand["id"], "raw_text": BRIEF_TEXT}
    )
    brief_id = created.json()["id"]
    await client.post(f"/api/briefs/{brief_id}/refine")
    await client.post(f"/api/briefs/{brief_id}/extract")
    assert (await client.post(f"/api/briefs/{brief_id}/match")).status_code == 200
    return brief_id


async def test_an_unknown_product_is_rejected_rather_than_composed_around(
    client, brand
):
    """It used to fall through to `_resolve_product` returning None, and the brief composed
    with the product area left empty — reported as a successful composition."""
    brief_id = await _matched_brief(client, brand)

    response = await client.post(
        f"/api/briefs/{brief_id}/compose", json={"product_id": "no-such-product"}
    )

    assert response.status_code == 422
    assert "product_id" in response.json()["detail"]


async def test_another_brands_packshot_cannot_be_composited_into_this_brief(
    client, brand, png_bytes
):
    """The picker only ever offers this brand's products, so an id from another brand is
    not a choice anyone made — and compositing it puts a different retailer's product into
    this one's artwork at full photographic fidelity, and calls it done."""
    other = (await client.post("/api/brands", json={"name": "Another Retailer"})).json()
    foreign = await client.post(
        "/api/products",
        data={"brand_id": other["id"], "name": "Someone Else's Widget"},
        files={"file": ("packshot.png", png_bytes((600, 600), (200, 30, 30)), "image/png")},
    )
    assert foreign.status_code == 201

    brief_id = await _matched_brief(client, brand)
    response = await client.post(
        f"/api/briefs/{brief_id}/compose", json={"product_id": foreign.json()["id"]}
    )

    assert response.status_code == 422


async def test_this_brands_packshot_is_accepted(client, brand, png_bytes):
    product = await client.post(
        "/api/products",
        data={"brand_id": brand["id"], "name": "Coacăze roșii 125g"},
        files={"file": ("packshot.png", png_bytes((600, 600), (150, 20, 40)), "image/png")},
    )
    brief_id = await _matched_brief(client, brand)

    response = await client.post(
        f"/api/briefs/{brief_id}/compose", json={"product_id": product.json()["id"]}
    )

    assert response.status_code == 202
    visual = (await client.get(f"/api/briefs/{brief_id}/visual")).json()
    assert visual["status"] == "composed", visual.get("error")
    assert visual["final_image_asset_id"] != visual["scene_image_asset_id"]


async def test_an_unknown_technique_element_is_rejected(client, brand):
    brief_id = await _matched_brief(client, brand)
    response = await client.post(
        f"/api/briefs/{brief_id}/compose", json={"elements": ["layout_archetype", "vibes"]}
    )
    assert response.status_code == 422
    assert "vibes" in response.json()["detail"]


async def test_a_reference_from_outside_this_briefs_matches_is_rejected(client, brand):
    brief_id = await _matched_brief(client, brand)
    response = await client.post(
        f"/api/briefs/{brief_id}/compose", json={"primary_reference_id": "not-a-match"}
    )
    assert response.status_code == 422


async def test_none_product_id_is_accepted_and_skips_compositing(client, brand):
    brief_id = await _matched_brief(client, brand)
    response = await client.post(
        f"/api/briefs/{brief_id}/compose", json={"product_id": "__none__"}
    )
    assert response.status_code == 202

