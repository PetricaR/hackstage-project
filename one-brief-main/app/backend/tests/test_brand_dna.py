"""Brand DNA authoring: manual overrides, locking, and technique corrections."""


async def _analyzed_brand(client, brand, png_bytes):
    """A brand with one analyzed reference, so Brand DNA exists."""
    await client.post(
        f"/api/brands/{brand['id']}/references",
        files=[("files", ("ref.png", png_bytes((320, 320)), "image/png"))],
    )
    return brand["id"]


async def test_manual_dna_overrides_extraction(client, brand, png_bytes):
    brand_id = await _analyzed_brand(client, brand, png_bytes)

    response = await client.put(
        f"/api/brands/{brand_id}/dna",
        json={"palette": "Navy #061E5A ground, crimson #A11227 panel", "language": "RO"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["palette"].startswith("Navy #061E5A")
    assert body["language"] == "RO"

    # Fields not supplied are left alone rather than blanked.
    assert body["type_system"]


async def test_locked_dna_survives_re_extraction(client, brand, png_bytes):
    """A reviewed palette must not be silently replaced by the next upload's extraction."""
    brand_id = await _analyzed_brand(client, brand, png_bytes)

    await client.put(
        f"/api/brands/{brand_id}/dna",
        json={"palette": "REVIEWED BY BRAND TEAM", "locked": True},
    )

    # Uploading another reference triggers a stage-5 refresh in the background.
    await client.post(
        f"/api/brands/{brand_id}/references",
        files=[("files", ("ref2.png", png_bytes((300, 400), (9, 40, 120)), "image/png"))],
    )

    dna = (await client.get(f"/api/brands/{brand_id}/dna")).json()
    assert dna["palette"] == "REVIEWED BY BRAND TEAM"
    assert dna["locked"] is True


async def test_unlocked_dna_is_refreshed_by_extraction(client, brand, png_bytes):
    """The lock is what protects values — without it, extraction is still free to update."""
    brand_id = await _analyzed_brand(client, brand, png_bytes)

    await client.put(
        f"/api/brands/{brand_id}/dna", json={"palette": "placeholder", "locked": False}
    )
    await client.post(
        f"/api/brands/{brand_id}/references",
        files=[("files", ("ref3.png", png_bytes((300, 300), (5, 30, 90)), "image/png"))],
    )

    dna = (await client.get(f"/api/brands/{brand_id}/dna")).json()
    assert dna["palette"] != "placeholder"


async def test_technique_correction_changes_match_ranking(client, brand, png_bytes):
    """Correcting a reference's format must move it up the ranking for a matching brief.

    This is the point of the PATCH endpoint: the correction has to reach the embedding, not
    just the display fields.
    """
    brand_id = brand["id"]
    upload = await client.post(
        f"/api/brands/{brand_id}/references",
        files=[
            ("files", ("wide.png", png_bytes((640, 360)), "image/png")),
            ("files", ("square.png", png_bytes((400, 400), (9, 40, 120)), "image/png")),
        ],
    )
    wide_id, square_id = (r["id"] for r in upload.json())

    # The stub reports every asset as 1:1/Social, so correct one to 16:9/Display.
    patched = await client.patch(
        f"/api/brands/{brand_id}/references/{wide_id}",
        json={"format": "16:9", "channel": "Display", "layout_archetype": "wide split"},
    )
    assert patched.status_code == 200
    assert patched.json()["format"] == "16:9"

    brief = await client.post(
        "/api/briefs",
        json={"brand_id": brand_id, "raw_text": "banner for social, square 1:1, shop now"},
    )
    brief_id = brief.json()["id"]
    await client.post(f"/api/briefs/{brief_id}/refine")
    await client.post(f"/api/briefs/{brief_id}/extract")

    matches = (await client.post(f"/api/briefs/{brief_id}/match")).json()
    by_id = {m["reference_id"]: m for m in matches}
    # The square asset still matches the brief's 1:1 format, so it must outrank the wide one.
    assert by_id[square_id]["score"] > by_id[wide_id]["score"]


async def test_dna_for_unknown_brand_is_rejected(client):
    response = await client.put("/api/brands/nope/dna", json={"palette": "x"})
    assert response.status_code == 404


async def test_patch_reference_of_other_brand_is_rejected(client, brand, png_bytes):
    brand_id = await _analyzed_brand(client, brand, png_bytes)
    refs = (await client.get(f"/api/brands/{brand_id}/references")).json()

    other = (await client.post("/api/brands", json={"name": "Other brand"})).json()
    response = await client.patch(
        f"/api/brands/{other['id']}/references/{refs[0]['id']}", json={"format": "1:1"}
    )
    assert response.status_code == 404


async def test_batch_upload_refreshes_dna_once(client, brand, png_bytes):
    """Stage 5 samples the brand's recent uploads, not the asset in hand, so a batch needs
    one refresh at the end — not one per file, which repeats the same extraction and walks
    the version number up by the size of the upload."""
    response = await client.post(
        f"/api/brands/{brand['id']}/references",
        files=[
            ("files", ("b1.png", png_bytes((320, 320)), "image/png")),
            ("files", ("b2.png", png_bytes((320, 320), (10, 80, 160)), "image/png")),
            ("files", ("b3.png", png_bytes((320, 320), (200, 40, 40)), "image/png")),
        ],
    )
    assert response.status_code == 202

    dna = (await client.get(f"/api/brands/{brand['id']}/dna")).json()
    assert dna["version"] == 1, "three files should not mean three DNA extractions"
    assert dna["source_asset_count"] == 3, "the one refresh should see the whole batch"


async def test_seeding_does_not_mark_a_reference_analyzed_without_an_embedding(
    client, brand, png_bytes, tmp_path, monkeypatch
):
    """An asset marked analysed but holding no embedding is skipped by stage 6 and drops its
    technique from the composition prompt, with nothing surfaced anywhere. When the embed
    fails, seeding has to leave the asset unanalysed rather than produce that combination."""
    from sqlmodel import select

    import seed_carrefour
    from core.db import async_session_maker
    from models.core import ReferenceAsset
    from services import gemini_embed

    # Under filenames of their own, because the app seeds itself at startup and the `client`
    # fixture has already booted it. Seeding skips a reference it can see is present, so
    # re-running it under the real filenames does not seed anything at all — it finds the
    # rows the startup pass wrote, with the embeddings it got from the stub, and this test
    # then asserts against those. It passed for exactly as long as `seed_assets/` was empty.
    references = [dict(ref, file=f"probe-{ref['file']}") for ref in seed_carrefour.REFERENCES]
    for ref in references:
        (tmp_path / ref["file"]).write_bytes(png_bytes((320, 320)))
    monkeypatch.setattr(seed_carrefour, "REFERENCES", references)
    monkeypatch.setattr(seed_carrefour, "ASSETS", tmp_path)

    async def _boom(_text):
        raise RuntimeError("embedding backend down")

    monkeypatch.setattr(gemini_embed, "embed_document", _boom)

    async with async_session_maker() as session:
        await seed_carrefour.auto_seed_carrefour(session)
        await session.commit()

        seeded = (
            await session.execute(
                select(ReferenceAsset).where(
                    ReferenceAsset.filename == references[0]["file"]
                )
            )
        ).scalars().all()

    assert seeded, "the reference should still be seeded so the failure is inspectable"
    for asset in seeded:
        assert not asset.analyzed, "unrankable by stage 6, so it must not look analysed"
        assert asset.error, "the reason has to reach the UI"
