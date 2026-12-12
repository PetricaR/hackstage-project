"""Choosing which reference a composition builds from, and what it inherits from it."""

import pytest

from services import matching


class FakeAsset:
    """A reference asset with only the technique fields the selection reads."""

    def __init__(self, id: str, **fields):
        self.id = id
        for element in matching.TECHNIQUE_ELEMENTS:
            setattr(self, element, fields.get(element))


@pytest.fixture
def ranked():
    """Two analysed references and the provenance matching would have assigned."""
    top = FakeAsset(
        "top",
        layout_archetype="top: frame",
        background_treatment="top: ground",
        price_lockup="top: prices",
        footer_treatment="top: footer",
    )
    other = FakeAsset(
        "other",
        layout_archetype="other: frame",
        background_treatment="other: ground",
        price_lockup="other: prices",
    )
    provenance = {
        "layout_archetype": {"reference_id": "top", "value": "top: frame"},
        "background_treatment": {"reference_id": "top", "value": "top: ground"},
        "price_lockup": {"reference_id": "top", "value": "top: prices"},
        "footer_treatment": {"reference_id": "top", "value": "top: footer"},
    }
    return provenance, {"top": top, "other": other}


def test_the_default_selection_leaves_the_creative_work_to_this_campaign(ranked):
    provenance, assets = ranked

    selected = matching.select_provenance(provenance, None, None, assets)

    assert "price_lockup" in selected, "the offer furniture is always inherited"
    assert "layout_archetype" in selected
    assert "background_treatment" not in selected, (
        "the ground must be composed for this campaign, not copied"
    )


def test_an_element_left_out_is_not_described_at_all(ranked):
    provenance, assets = ranked

    selected = matching.select_provenance(provenance, ["price_lockup"], None, assets)

    assert set(selected) == {"price_lockup"}


def test_an_element_turned_on_by_hand_is_inherited(ranked):
    provenance, assets = ranked

    selected = matching.select_provenance(
        provenance, ["price_lockup", "background_treatment"], None, assets
    )

    assert selected["background_treatment"]["value"] == "top: ground"


def test_choosing_a_reference_repoints_the_elements_it_can_supply(ranked):
    provenance, assets = ranked

    selected = matching.select_provenance(provenance, None, "other", assets)

    assert selected["price_lockup"] == {"reference_id": "other", "value": "other: prices"}
    assert selected["layout_archetype"]["reference_id"] == "other"


def test_a_chosen_reference_that_lacks_an_element_falls_back_to_the_ranking(ranked):
    """Picking a reference that never described its footer must not cost the layout a footer."""
    provenance, assets = ranked

    selected = matching.select_provenance(provenance, None, "other", assets)

    assert selected["footer_treatment"] == {"reference_id": "top", "value": "top: footer"}


def test_the_stored_provenance_is_never_mutated(ranked):
    provenance, assets = ranked
    before = {k: dict(v) for k, v in provenance.items()}

    matching.select_provenance(provenance, ["price_lockup"], "other", assets)

    assert provenance == before, "re-composing must not rewrite what matching decided"


def test_an_empty_selection_inherits_nothing(ranked):
    """Distinct from None, which means 'the standard set'."""
    provenance, assets = ranked

    assert matching.select_provenance(provenance, [], None, assets) == {}


async def test_inheriting_nothing_attaches_no_reference_to_the_render(
    client, brand, png_bytes, monkeypatch
):
    """An attached reference image is a strong pull towards copying it, so declining the
    whole ranking has to mean the render never sees one — otherwise "no reference" is a
    label on a composition that still had last month's campaign in front of it."""
    from services import gemini_image

    attached: list[int] = []
    original = gemini_image.generate_scene

    async def spy(*, prompt, reference_images, logo_image=None, format_hint=None, **kwargs):
        attached.append(len(reference_images))
        return await original(
            prompt=prompt,
            reference_images=reference_images,
            logo_image=logo_image,
            format_hint=format_hint,
            **kwargs,
        )

    monkeypatch.setattr(gemini_image, "generate_scene", spy)

    await client.post(
        f"/api/brands/{brand['id']}/references",
        files=[("files", ("ref.png", png_bytes((512, 512)), "image/png"))],
    )
    created = await client.post(
        "/api/briefs",
        json={
            "brand_id": brand["id"],
            "raw_text": "social post for the Nutella promo, 30% off, families, fun tone",
        },
    )
    brief_id = created.json()["id"]
    await client.post(f"/api/briefs/{brief_id}/refine")
    await client.post(f"/api/briefs/{brief_id}/extract")
    assert (await client.post(f"/api/briefs/{brief_id}/match")).json(), "one reference ranked"

    composed = await client.post(f"/api/briefs/{brief_id}/compose", json={"elements": []})
    assert composed.status_code == 202

    assert attached and all(count == 0 for count in attached), (
        "taking nothing from the references must attach none of them"
    )
    visual = (await client.get(f"/api/briefs/{brief_id}/visual")).json()
    assert visual["status"] == "composed", visual.get("error")
    assert visual["quality_report"]["technique"]["elements"] == []


def test_only_a_matte_defect_earns_the_packshot_a_second_key():
    """The composite check finds plenty the pipeline cannot act on. Re-keying addresses
    exactly one thing, so only that one may trigger a re-key."""
    from services.pipeline import _is_matte_defect

    assert _is_matte_defect(["There is a prominent white matte halo along the bottom edge."])
    assert _is_matte_defect(["An unblended cut-out border creates a composite seam."])
    assert _is_matte_defect(["Unmasked background remnant visible under the product."])

    assert not _is_matte_defect(["The product is too small and reads as an afterthought."])
    assert not _is_matte_defect(["The shadow direction contradicts the lighting."])
    assert not _is_matte_defect([])

