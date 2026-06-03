# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""Seed 282 Swedish care units with 3 years of synthetic pharmaceutical orders.

Data model follows OpenLMIS conventions; distributions calibrated from CAPO
California health-department procurement data and USAID SCMS shipment records.

Run:
    uv run python -m mediatrack_api.seed_ordering

Idempotent — truncates ordering tables before re-seeding.
"""

from __future__ import annotations

import asyncio
import json
import math
import random
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from itertools import batched
from pathlib import Path

from sqlalchemy import delete, insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from ..catalog.models import Medication, Package
from ..database import async_session_factory
from .models import (
    Order,
    OrderLine,
    OrderStatus,
    StockCard,
    StockTransaction,
    StockTransactionType,
    Supplier,
    SupplierPrice,
    Ward,
    WardType,
)

RNG = random.Random(42)
ROOT = Path(__file__).resolve().parents[4]
WARD_FILE = Path(__file__).parent / "ward_names.json"
START = date(2022, 1, 1)
END   = date(2024, 12, 31)
BATCH = 500

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

SUPPLIERS_DATA = [
    {"name": "NordPharma Distribution AB", "code": "NPD", "org_nr": "556701-3421",
     "city": "Solna",          "region": "Stockholm",       "avg_transit_days": 1},
    {"name": "MedLogistik Norden AB",       "code": "MLN", "org_nr": "556489-2178",
     "city": "Göteborg",       "region": "Västra Götaland", "avg_transit_days": 1},
    {"name": "SkandinaviskFarmaci AB",      "code": "SKF", "org_nr": "556623-8890",
     "city": "Malmö",          "region": "Skåne",           "avg_transit_days": 2},
    {"name": "SverigesLäkemedel AB",        "code": "SLA", "org_nr": "556312-5677",
     "city": "Uppsala",        "region": "Uppsala",         "avg_transit_days": 2},
    {"name": "PharmaNord Service AB",       "code": "PNS", "org_nr": "556745-9012",
     "city": "Linköping",      "region": "Östergötland",    "avg_transit_days": 2},
    {"name": "NordMed Partihandel AB",      "code": "NMP", "org_nr": "556801-4533",
     "city": "Sundsvall",      "region": "Västernorrland",  "avg_transit_days": 3},
    {"name": "HälsoLogistik Sverige AB",    "code": "HLS", "org_nr": "556534-7689",
     "city": "Örebro",         "region": "Örebro",          "avg_transit_days": 2},
    {"name": "FarmaciService Norden AB",    "code": "FSN", "org_nr": "556678-1234",
     "city": "Västerås",       "region": "Västmanland",     "avg_transit_days": 2},
    {"name": "BalticPharma Sverige AB",     "code": "BPS", "org_nr": "556902-3345",
     "city": "Luleå",          "region": "Norrbotten",      "avg_transit_days": 3},
    {"name": "Skandimedic Grossist AB",     "code": "SMG", "org_nr": "556456-8901",
     "city": "Jönköping",      "region": "Jönköping",       "avg_transit_days": 2},
    {"name": "SjukhusLäkemedel AB",         "code": "SJL", "org_nr": "556789-4523",
     "city": "Umeå",           "region": "Västerbotten",    "avg_transit_days": 3},
    {"name": "MedNord Distributions AB",    "code": "MND", "org_nr": "556601-2378",
     "city": "Gävle",          "region": "Gävleborg",       "avg_transit_days": 2},
]

# ATC prefixes relevant per ward type (base profile, layered with specialty below)
WARD_TYPE_ATC: dict[WardType, list[str]] = {
    WardType.IVA:          ["N01", "N02", "J01", "C01", "B05", "H02", "A12", "V06"],
    WardType.AVDELNING:    ["N02", "J01", "C07", "C09", "A02", "B03", "M01", "H02"],
    WardType.AKUTEN:       ["N01", "N02", "B05", "J01", "C01", "A12", "V03"],
    WardType.MOTTAGNING:   ["N02", "R03", "A02", "C07", "L01", "L04", "A10", "M01"],
    WardType.VARDCENTRAL:  ["N02BE", "R03", "A02", "C07", "J01", "C10", "N06", "A10"],
    WardType.ALDREBOENDE:  ["N06", "C09", "A02", "N05", "C10", "B01", "A10", "M01"],
}

SPECIALTY_ATC: dict[str, list[str]] = {
    "Kardiologi":       ["C01", "C02", "C03", "C07", "C09", "C10"],
    "Neurologi":        ["N02", "N03", "N06", "N07", "B01"],
    "Onkologi":         ["L01", "L02", "L03", "L04", "N02"],
    "Ortopedi":         ["M01", "M03", "N02", "J01", "H02"],
    "Kirurgi":          ["J01", "N01", "N02", "H02", "A02", "B05"],
    "Barnmedicin":      ["N02BE", "J01", "R03", "A02", "B03"],
    "Geriatrik":        ["N06", "C09", "A02", "N05", "B03", "A10"],
    "Infektionsklinik": ["J01", "J02", "J05", "J06"],
    "Urologi":          ["J01", "G04", "C02"],
    "Gynekologi":       ["G03", "J01", "N01", "N02"],
    "Psykiatri":        ["N05", "N06", "N07"],
    "Lungmedicin":      ["R03", "J01", "R05"],
    "Reumatologi":      ["L04", "M01", "H02"],
    "Endokrinologi":    ["A10", "H01", "H02", "H03", "H04"],
    "Hematologi":       ["B01", "B02", "B03", "L01", "L04"],
    "Gastroenterologi": ["A02", "A03", "A07", "L04"],
    "Nefrologi":        ["C03", "B03", "H02", "A12"],
    "Palliativ vård":   ["N02", "N05", "A04", "V06"],
    "Demensvård":       ["N06", "N05", "A02"],
    "Somatisk vård":    ["N02", "A02", "B03", "C09"],
    "Smärt":            ["N02", "M01", "N03"],
    "Allergi":          ["R01", "R03", "R06"],
    "Hudmottagning":    ["D01", "D05", "D06", "D07"],
}

# Poisson lambda for orders/month, calibrated from CAPO health-dept data
ORDERS_PER_MONTH: dict[WardType, float] = {
    WardType.IVA:         5.0,
    WardType.AVDELNING:   2.5,
    WardType.AKUTEN:      4.0,
    WardType.MOTTAGNING:  1.5,
    WardType.VARDCENTRAL: 1.0,
    WardType.ALDREBOENDE: 2.0,
}

LINES_RANGE: dict[WardType, tuple[int, int]] = {
    WardType.IVA:         (8, 16),
    WardType.AVDELNING:   (6, 14),
    WardType.AKUTEN:      (5, 12),
    WardType.MOTTAGNING:  (4, 10),
    WardType.VARDCENTRAL: (3,  8),
    WardType.ALDREBOENDE: (5, 12),
}

# Swedish seasonal weights: Jan budget spike; Jul summer low
SEASONAL = {1: 1.30, 2: 1.05, 3: 1.00, 4: 1.00, 5: 1.05, 6: 0.85,
            7: 0.70, 8: 0.90, 9: 1.00, 10: 1.05, 11: 1.10, 12: 1.20}

# Volume discount tiers applied to base price
VOLUME_TIERS = [(1, Decimal("1.000")), (10, Decimal("0.950")),
                (50, Decimal("0.900")), (100, Decimal("0.850"))]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _price() -> Decimal:
    """Log-normal unit price in SEK (median ~900, p90 ~9 000)."""
    raw = max(50.0, min(math.exp(RNG.gauss(6.8, 1.3)), 75_000.0))
    return Decimal(str(round(raw / 5) * 5)).quantize(Decimal("0.01"))


def _ts(d: date, hour_low: int = 7, hour_high: int = 16) -> datetime:
    """Random business-hour timestamp on a given date."""
    return datetime(d.year, d.month, d.day,
                    RNG.randint(hour_low, hour_high), RNG.randint(0, 59), tzinfo=UTC)


def _workday(d: date) -> date:
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def _rand_date(year: int, month: int) -> date:
    last = (date(year, month % 12 + 1, 1) - timedelta(days=1)).day \
        if month < 12 else 31
    return _workday(date(year, month, RNG.randint(1, last)))


# ---------------------------------------------------------------------------
# Pipeline steps
# ---------------------------------------------------------------------------


async def _clear(session: AsyncSession) -> None:
    for model in (StockTransaction, StockCard, OrderLine, Order,
                  SupplierPrice, Ward, Supplier):
        await session.execute(delete(model))
    await session.flush()


async def _create_suppliers(session: AsyncSession) -> list[Supplier]:
    objs = [Supplier(**s) for s in SUPPLIERS_DATA]
    session.add_all(objs)
    await session.flush()
    return objs


async def _create_wards(session: AsyncSession, suppliers: list[Supplier]) -> list[Ward]:
    raw = json.loads(WARD_FILE.read_text())
    wards_data = raw if isinstance(raw, list) else raw["wards"]
    objs = []
    for w in wards_data:
        pref = suppliers[hash(w["code"]) % len(suppliers)]
        objs.append(Ward(
            name=w["name"], code=w["code"], type=WardType(w["type"]),
            specialty=w.get("specialty"), region=w["region"],
            bed_count=w.get("bed_count"), preferred_supplier_id=pref.id,
        ))
    session.add_all(objs)
    await session.flush()
    return objs


async def _build_catalog(
    session: AsyncSession, wards: list[Ward]
) -> dict[int, list[str]]:
    """Assign 20-60 orderable nplpackids to each ward based on ATC profile."""
    from collections import defaultdict
    rows = (await session.execute(
        select(Package.nplpackid, Medication.atc)
        .join(Medication, Medication.nplid == Package.nplid)
        .where(Package.withdrawal_date.is_(None))
    )).all()

    atc_idx: dict[str, list[str]] = defaultdict(list)
    for nplpackid, atc in rows:
        for length in (3, 5, 7):
            atc_idx[atc[:length]].append(nplpackid)

    catalog: dict[int, list[str]] = {}
    for ward in wards:
        prefixes = set(WARD_TYPE_ATC[ward.type])
        if ward.specialty and ward.specialty in SPECIALTY_ATC:
            prefixes.update(SPECIALTY_ATC[ward.specialty])
        packs: set[str] = set()
        for prefix in prefixes:
            packs.update(atc_idx.get(prefix, [])[:60])
        n = min(len(packs), RNG.randint(20, 60))
        catalog[ward.id] = RNG.sample(sorted(packs), n) if n else []
    return catalog


async def _create_prices(
    session: AsyncSession,
    suppliers: list[Supplier],
    catalog: dict[int, list[str]],
) -> None:
    all_packs = sorted({p for packs in catalog.values() for p in packs})
    rows: list[dict] = []
    for sup in suppliers:
        # Every package gets at least a base-tier price from every supplier so that
        # order lines never reference a package with no price row.
        covered = all_packs
        sup_factor = Decimal(str(round(RNG.uniform(0.92, 1.08), 3)))
        for pack in covered:
            base = (_price() * sup_factor).quantize(Decimal("0.01"))
            for min_qty, disc in VOLUME_TIERS:
                rows.append({
                    "supplier_id": sup.id, "nplpackid": pack,
                    "tier_min_qty": min_qty,
                    "unit_price_sek": (base * disc).quantize(Decimal("0.01")),
                    "valid_from": START, "valid_to": None,
                })
    for batch in batched(rows, BATCH):
        await session.execute(insert(SupplierPrice), list(batch))
    await session.flush()
    print(f"  {len(rows):,} supplier price rows")


async def _generate_orders(
    session: AsyncSession,
    wards: list[Ward],
    suppliers: list[Supplier],
    catalog: dict[int, list[str]],
) -> dict[int, dict[str, int]]:
    """Generate orders + lines; return received quantities per ward x package."""
    sup_map = {s.id: s for s in suppliers}
    received: dict[int, dict[str, int]] = {w.id: {} for w in wards}
    order_count = line_count = 0

    for year in range(START.year, END.year + 1):
        for month in range(1, 13):
            if date(year, month, 1) > END:
                break
            seasonal = SEASONAL[month]
            order_rows: list[dict] = []
            # (reference_no, nplpackid, qty, qty_ship, qty_del, price, backorder)
            line_staging: list[tuple[str, str, int, int, int, Decimal, bool]] = []

            for ward in wards:
                packs = catalog.get(ward.id, [])
                if not packs:
                    continue
                lam = ORDERS_PER_MONTH[ward.type] * seasonal
                n = max(0, round(RNG.gauss(lam, lam * 0.3)))
                for _ in range(n):
                    order_count += 1
                    ref = f"ORD-{year}-{order_count:06d}"
                    created_d = _rand_date(year, month)
                    created = _ts(created_d)
                    sup = sup_map[ward.preferred_supplier_id] \
                        if RNG.random() < 0.80 and ward.preferred_supplier_id \
                        else RNG.choice(suppliers)
                    transit = max(1, sup.avg_transit_days + RNG.randint(-1, 1))
                    submitted  = created + timedelta(minutes=RNG.randint(5, 90))
                    confirmed  = submitted + timedelta(hours=RNG.randint(1, 8))
                    shipped    = confirmed + timedelta(hours=RNG.randint(4, 24))
                    expected   = _workday(shipped.date() + timedelta(days=transit))
                    on_time    = RNG.random() < 0.92
                    delivered  = shipped + timedelta(days=transit) + \
                                 timedelta(hours=0 if on_time else RNG.randint(24, 72))
                    cancelled  = RNG.random() < 0.02
                    mode       = RNG.choices(
                        ["Road", "Air", "Cold-chain"], weights=[80, 10, 10])[0]
                    order_rows.append({
                        "reference_no": ref,
                        "ward_id": ward.id, "supplier_id": sup.id,
                        "status": OrderStatus.CANCELLED if cancelled
                                  else OrderStatus.RECEIVED,
                        "created_at":    created,
                        "submitted_at":  None if cancelled else submitted,
                        "confirmed_at":  None if cancelled else confirmed,
                        "shipped_at":    None if cancelled else shipped,
                        "expected_delivery_date": None if cancelled else expected,
                        "delivered_at":  None if cancelled else delivered,
                        "on_time":       None if cancelled else on_time,
                        "shipment_mode": None if cancelled else mode,
                        "freight_cost_sek": None if cancelled
                                            else Decimal(str(round(RNG.uniform(50, 250), 2))),
                        "notes": None,
                    })
                    if not cancelled:
                        n_lines = RNG.randint(*LINES_RANGE[ward.type])
                        chosen = RNG.sample(packs, min(n_lines, len(packs)))
                        for pack in chosen:
                            line_count += 1
                            qty = RNG.choices(
                                [1, 2, 3, 5, 10, 20], weights=[30, 25, 20, 12, 8, 5])[0]
                            backorder  = RNG.random() < 0.06
                            qty_ship   = max(1, qty - RNG.randint(0, 2)) if backorder else qty
                            price      = _price()
                            line_staging.append((ref, pack, qty, qty_ship, qty_ship,
                                                 price, backorder))
                            received[ward.id][pack] = \
                                received[ward.id].get(pack, 0) + qty_ship

            if not order_rows:
                continue

            # bulk-insert orders, get IDs back
            result = await session.execute(
                insert(Order).returning(Order.id, Order.reference_no),
                order_rows,
            )
            ref_to_id = {r: oid for oid, r in result}

            # build and insert lines
            line_rows = [
                {
                    "order_id":           ref_to_id[ref],
                    "nplpackid":          pack,
                    "quantity_ordered":   qty_ord,
                    "quantity_shipped":   qty_ship,
                    "quantity_delivered": qty_del,
                    "unit_price_sek":     price,
                    "total_price_sek":    (price * qty_del).quantize(Decimal("0.01")),
                    "backorder":          backorder,
                }
                for ref, pack, qty_ord, qty_ship, qty_del, price, backorder
                in line_staging
                if ref in ref_to_id
            ]
            for batch in batched(line_rows, BATCH):
                await session.execute(insert(OrderLine), list(batch))

            await session.flush()

        print(f"  {year}: {order_count:,} orders  {line_count:,} lines")

    return received


async def _create_stock(
    session: AsyncSession,
    wards: list[Ward],
    catalog: dict[int, list[str]],
    received: dict[int, dict[str, int]],
) -> None:
    sc_rows: list[dict] = []
    tx_rows: list[dict] = []
    counted_at = datetime(2025, 1, 2, 8, 0, tzinfo=UTC)
    seed_ref_ts = datetime(2025, 1, 2, 8, 0, tzinfo=UTC)

    for ward in wards:
        ward_rcv = received.get(ward.id, {})
        for pack in catalog.get(ward.id, []):
            total_in = ward_rcv.get(pack, 0)
            par    = RNG.randint(2, 8)
            maxl   = par * RNG.randint(3, 6)
            on_hand = RNG.randint(0, par - 1) if RNG.random() < 0.25 else RNG.randint(par, maxl)
            sc_rows.append({
                "ward_id": ward.id, "nplpackid": pack,
                "quantity_on_hand": on_hand,
                "par_level": par, "max_level": maxl,
                "last_counted_at": counted_at,
            })
            if total_in > 0:
                tx_rows.append({
                    "ward_id": ward.id, "nplpackid": pack,
                    "type": StockTransactionType.RECEIVE,
                    "quantity": total_in,
                    "order_id": None,
                    "reference": f"SEED-3YR-{ward.code}",
                    "created_at": seed_ref_ts,
                })

    for batch in batched(sc_rows, BATCH):
        await session.execute(insert(StockCard), list(batch))
    for batch in batched(tx_rows, BATCH):
        await session.execute(insert(StockTransaction), list(batch))

    await session.flush()
    print(f"  {len(sc_rows):,} stock cards  {len(tx_rows):,} transactions")


async def _reset_sequences(session: AsyncSession) -> None:
    for table, col in [("orders", "id"), ("order_lines", "id"),
                       ("stock_transactions", "id"), ("supplier_prices", "id"),
                       ("wards", "id"), ("suppliers", "id")]:
        await session.execute(text(
            f"SELECT setval(pg_get_serial_sequence('{table}', '{col}'),"
            f"  COALESCE((SELECT MAX({col}) FROM {table}), 1))"
        ))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


async def main() -> None:
    print("=== MediTrack ordering seed ===")
    async with async_session_factory() as session:
        print("Clearing existing ordering data…")
        await _clear(session)

        print("Creating 12 suppliers…")
        suppliers = await _create_suppliers(session)

        print("Creating 282 wards…")
        wards = await _create_wards(session, suppliers)

        print("Building package catalog per ward…")
        catalog = await _build_catalog(session, wards)
        total_packs = sum(len(v) for v in catalog.values())
        print(f"  {len(catalog)} wards  {total_packs:,} catalog slots "
              f"({total_packs // len(catalog)} avg/ward)")

        print("Creating supplier price catalog…")
        await _create_prices(session, suppliers, catalog)

        print("Generating orders 2022-2024…")
        received = await _generate_orders(session, wards, suppliers, catalog)

        print("Creating stock cards and transactions…")
        await _create_stock(session, wards, catalog, received)

        print("Resetting sequences…")
        await _reset_sequences(session)

        await session.commit()

    print("=== Done ===")


if __name__ == "__main__":
    asyncio.run(main())
