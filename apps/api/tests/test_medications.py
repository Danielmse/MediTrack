from httpx import AsyncClient

BASE = "/api/v1/medications"


async def test_list_returns_every_medication(client: AsyncClient) -> None:
    res = await client.get(BASE)
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 5
    assert {m["name"] for m in body["items"]} == {
        "Alvedon",
        "Aspirin",
        "Furix",
        "Glukos 5%",
        "Glukos 50 mg/ml",
    }


async def test_filter_by_atc_prefix(client: AsyncClient) -> None:
    res = await client.get(BASE, params={"atc": "N02"})
    assert res.status_code == 200
    assert {m["name"] for m in res.json()["items"]} == {"Alvedon", "Aspirin"}


async def test_atc_filter_is_a_prefix_not_a_substring(client: AsyncClient) -> None:
    # "05B" occurs inside "B05BA03" but not at the start, so a prefix filter excludes it.
    res = await client.get(BASE, params={"atc": "05B"})
    assert res.json()["total"] == 0


async def test_name_search_treats_percent_literally(client: AsyncClient) -> None:
    # "5%" as a LIKE wildcard would also match "Glukos 50 mg/ml"; escaped, only "Glukos 5%".
    res = await client.get(BASE, params={"q": "5%"})
    body = res.json()
    assert {m["name"] for m in body["items"]} == {"Glukos 5%"}


async def test_filter_by_name_is_case_insensitive(client: AsyncClient) -> None:
    res = await client.get(BASE, params={"q": "alve"})
    body = res.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Alvedon"


async def test_pagination_limits_items_but_reports_full_total(client: AsyncClient) -> None:
    res = await client.get(BASE, params={"limit": 1})
    body = res.json()
    assert len(body["items"]) == 1
    assert body["total"] == 5
    assert body["limit"] == 1


async def test_get_by_nplid(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/00000000000001")
    assert res.status_code == 200
    assert res.json()["name"] == "Alvedon"


async def test_get_missing_returns_404(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/99999999999999")
    assert res.status_code == 404


async def test_invalid_limit_is_rejected(client: AsyncClient) -> None:
    res = await client.get(BASE, params={"limit": 0})
    assert res.status_code == 422
