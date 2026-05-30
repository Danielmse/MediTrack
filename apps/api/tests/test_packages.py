from httpx import AsyncClient

MEDS = "/api/v1/medications"
PACKAGES = "/api/v1/packages"


async def test_list_packages_for_a_medication(client: AsyncClient) -> None:
    res = await client.get(f"{MEDS}/00000000000001/packages")
    assert res.status_code == 200
    assert {p["nplpackid"] for p in res.json()} == {
        "00000000000011",
        "00000000000012",
        "00000000000013",
    }


async def test_live_filter_keeps_scheduled_packages_orderable(client: AsyncClient) -> None:
    # The fix: a scheduled (future-dated) package is still orderable, so live=true
    # returns both the active and the scheduled pack — not just the active one.
    res = await client.get(f"{MEDS}/00000000000001/packages", params={"live": "true"})
    body = res.json()
    assert [p["nplpackid"] for p in body] == ["00000000000011", "00000000000013"]
    assert all(p["orderable"] is True for p in body)
    assert {p["status"] for p in body} == {"active", "scheduled"}


async def test_live_false_returns_only_withdrawn(client: AsyncClient) -> None:
    res = await client.get(f"{MEDS}/00000000000001/packages", params={"live": "false"})
    body = res.json()
    assert [p["nplpackid"] for p in body] == ["00000000000012"]
    assert body[0]["status"] == "withdrawn"


async def test_medication_with_no_packages_returns_empty(client: AsyncClient) -> None:
    res = await client.get(f"{MEDS}/00000000000003/packages")
    assert res.status_code == 200
    assert res.json() == []


async def test_packages_for_unknown_medication_returns_404(client: AsyncClient) -> None:
    res = await client.get(f"{MEDS}/99999999999999/packages")
    assert res.status_code == 404


async def test_get_package_by_id(client: AsyncClient) -> None:
    res = await client.get(f"{PACKAGES}/00000000000021")
    assert res.status_code == 200
    body = res.json()
    assert body["nplid"] == "00000000000002"
    assert body["pack_text"] == "Blister, 10 tabletter"


async def test_get_missing_package_returns_404(client: AsyncClient) -> None:
    res = await client.get(f"{PACKAGES}/00000000000000")
    assert res.status_code == 404
