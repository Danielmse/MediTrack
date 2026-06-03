"""Tests for the ordering domain — wards, suppliers, orders, stock cards, transactions."""
from httpx import AsyncClient

BASE = "/api/v1"


# ---------------------------------------------------------------------------
# Wards
# ---------------------------------------------------------------------------


async def test_list_wards_returns_all_seeded_wards(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/wards")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 3
    names = {w["name"] for w in body["items"]}
    assert "Kardiologavdelning 1" in names
    assert "Akutmottagning" in names
    assert "Onkologimottagning" in names


async def test_list_wards_filter_by_region(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/wards", params={"region": "Stockholm"})
    assert res.status_code == 200
    assert res.json()["total"] == 2


async def test_list_wards_filter_by_type(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/wards", params={"type": "akuten"})
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 1
    assert items[0]["name"] == "Akutmottagning"


async def test_get_ward_returns_detail(client: AsyncClient) -> None:
    # get id of first ward
    ward_id = (await client.get(f"{BASE}/wards")).json()["items"][0]["id"]
    res = await client.get(f"{BASE}/wards/{ward_id}")
    assert res.status_code == 200
    w = res.json()
    assert "code" in w
    assert "bed_count" in w
    assert "preferred_supplier_id" in w


async def test_get_ward_404_for_missing(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/wards/99999")
    assert res.status_code == 404


# ---------------------------------------------------------------------------
# Stock cards
# ---------------------------------------------------------------------------


async def test_ward_stock_returns_cards(client: AsyncClient) -> None:
    # ward 1 (Kardiologavdelning 1) was seeded with 2 stock cards
    wards = (await client.get(f"{BASE}/wards", params={"type": "avdelning"})).json()["items"]
    ward_id = wards[0]["id"]
    res = await client.get(f"{BASE}/wards/{ward_id}/stock")
    assert res.status_code == 200
    cards = res.json()
    assert len(cards) == 2
    card = cards[0]
    assert card["ward_id"] == ward_id
    assert card["quantity_on_hand"] >= 0
    assert "par_level" in card
    assert "max_level" in card


async def test_ward_stock_empty_for_no_stock_ward(client: AsyncClient) -> None:
    # Akutmottagning has no stock cards in the seed
    wards = (await client.get(f"{BASE}/wards", params={"type": "akuten"})).json()["items"]
    ward_id = wards[0]["id"]
    res = await client.get(f"{BASE}/wards/{ward_id}/stock")
    assert res.status_code == 200
    assert res.json() == []


# ---------------------------------------------------------------------------
# Suppliers
# ---------------------------------------------------------------------------


async def test_list_suppliers(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/suppliers")
    assert res.status_code == 200
    suppliers = res.json()
    assert len(suppliers) == 2
    codes = {s["code"] for s in suppliers}
    assert "TAM" in codes
    assert "ORI" in codes
    assert suppliers[0]["avg_transit_days"] >= 1


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------


async def test_list_orders_returns_all(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/orders")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 2
    # newest first
    statuses = [o["status"] for o in body["items"]]
    assert "in_route" in statuses
    assert "received" in statuses


async def test_list_orders_filter_by_status(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/orders", params={"status": "received"})
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 1
    assert body["items"][0]["status"] == "received"


async def test_list_orders_filter_by_ward(client: AsyncClient) -> None:
    # Akutmottagning has one order (in_route)
    wards = (await client.get(f"{BASE}/wards", params={"type": "akuten"})).json()["items"]
    ward_id = wards[0]["id"]
    res = await client.get(f"{BASE}/orders", params={"ward_id": ward_id})
    assert res.status_code == 200
    assert res.json()["total"] == 1


async def test_get_order_includes_lines(client: AsyncClient) -> None:
    # find the received order
    orders = (await client.get(f"{BASE}/orders", params={"status": "received"})).json()["items"]
    order_id = orders[0]["id"]
    res = await client.get(f"{BASE}/orders/{order_id}")
    assert res.status_code == 200
    o = res.json()
    assert o["status"] == "received"
    assert o["on_time"] is True
    assert o["shipment_mode"] == "Road"
    assert len(o["lines"]) == 2
    # one line is a backorder
    backorders = [ln for ln in o["lines"] if ln["backorder"]]
    assert len(backorders) == 1


async def test_order_line_quantities_and_price(client: AsyncClient) -> None:
    orders = (await client.get(f"{BASE}/orders", params={"status": "received"})).json()["items"]
    order_id = orders[0]["id"]
    lines = (await client.get(f"{BASE}/orders/{order_id}")).json()["lines"]
    # first line: 10 ordered, 10 shipped, 10 delivered at 450 SEK
    full = next(ln for ln in lines if not ln["backorder"])
    assert full["quantity_ordered"] == 10
    assert full["quantity_delivered"] == 10
    assert float(full["unit_price_sek"]) == 450.0
    assert float(full["total_price_sek"]) == 4500.0


async def test_get_order_404_for_missing(client: AsyncClient) -> None:
    res = await client.get(f"{BASE}/orders/99999")
    assert res.status_code == 404


async def test_ward_orders_endpoint(client: AsyncClient) -> None:
    wards = (await client.get(f"{BASE}/wards", params={"type": "avdelning"})).json()["items"]
    ward_id = wards[0]["id"]
    res = await client.get(f"{BASE}/wards/{ward_id}/orders")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 1
    assert body["items"][0]["status"] == "received"


# ---------------------------------------------------------------------------
# Stock transactions
# ---------------------------------------------------------------------------


async def test_ward_transactions_returns_movements(client: AsyncClient) -> None:
    wards = (await client.get(f"{BASE}/wards", params={"type": "avdelning"})).json()["items"]
    ward_id = wards[0]["id"]
    res = await client.get(f"{BASE}/wards/{ward_id}/transactions")
    assert res.status_code == 200
    txns = res.json()
    assert len(txns) == 2
    assert all(t["type"] == "receive" for t in txns)
    assert all(t["quantity"] > 0 for t in txns)


async def test_ward_transactions_filter_by_package(client: AsyncClient) -> None:
    wards = (await client.get(f"{BASE}/wards", params={"type": "avdelning"})).json()["items"]
    ward_id = wards[0]["id"]
    res = await client.get(
        f"{BASE}/wards/{ward_id}/transactions",
        params={"nplpackid": "00000000000011"},
    )
    assert res.status_code == 200
    txns = res.json()
    assert len(txns) == 1
    assert txns[0]["quantity"] == 10
    assert txns[0]["order_id"] is not None


async def test_ward_transactions_empty_for_no_stock_ward(client: AsyncClient) -> None:
    wards = (await client.get(f"{BASE}/wards", params={"type": "akuten"})).json()["items"]
    ward_id = wards[0]["id"]
    res = await client.get(f"{BASE}/wards/{ward_id}/transactions")
    assert res.status_code == 200
    assert res.json() == []
