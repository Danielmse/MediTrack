# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select

from ..catalog.models import Medication, Package
from ..deps import SessionDep, get_or_404
from .models import Order, OrderLine, OrderStatus, StockCard, StockTransaction, Supplier, Ward
from .schemas import (
    DashboardStats,
    MonthlyAvgUnits,
    MonthlyOrderStat,
    OrderAnalytics,
    OrderByStatus,
    RegionOrderCount,
    SupplierStat,
    TopBelowParWard,
    TopWard,
    WardAnalytics,
    WardTypeStat,
    OrderDetail,
    OrderLineRead,
    OrderPage,
    OrderRead,
    StockByType,
    StockCardRead,
    StockOverviewItem,
    StockOverviewPage,
    StockTransactionRead,
    SupplierRead,
    WardPage,
    WardRead,
)

router = APIRouter(tags=["ordering"])


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

OPEN_STATUSES = ["creating", "ordered", "fulfilling", "shipped", "in_route"]


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard(session: SessionDep) -> DashboardStats:
    """Aggregate stats for the overview page."""
    # KPIs
    total_wards = (await session.scalar(select(func.count(Ward.id)))) or 0
    active_packages = (await session.scalar(
        select(func.count(Package.nplpackid))
        .where(or_(Package.withdrawal_date.is_(None), Package.withdrawal_date > func.current_date()))
    )) or 0
    below_par_items = (await session.scalar(
        select(func.count()).select_from(StockCard)
        .where(StockCard.par_level.isnot(None))
        .where(StockCard.quantity_on_hand < StockCard.par_level)
    )) or 0
    open_orders = (await session.scalar(
        select(func.count(Order.id)).where(Order.status.in_(OPEN_STATUSES))
    )) or 0

    # Orders by status
    status_rows = (await session.execute(
        select(Order.status, func.count(Order.id).label("count"))
        .group_by(Order.status)
        .order_by(Order.status)
    )).all()
    order_by_status = [OrderByStatus(status=r.status, count=r.count) for r in status_rows]

    # Ward stock health by type
    below_par_ward_ids = (
        select(StockCard.ward_id)
        .where(StockCard.par_level.isnot(None))
        .where(StockCard.quantity_on_hand < StockCard.par_level)
        .distinct()
        .subquery()
    )
    type_rows = (await session.execute(
        select(
            Ward.type,
            func.count(Ward.id).label("total"),
            func.count(below_par_ward_ids.c.ward_id).label("below_par"),
        )
        .outerjoin(below_par_ward_ids, below_par_ward_ids.c.ward_id == Ward.id)
        .group_by(Ward.type)
        .order_by(Ward.type)
    )).all()
    stock_by_type = [
        StockByType(type=r.type, total=r.total, below_par=r.below_par)
        for r in type_rows
    ]

    # Top wards by below-par item count
    top_rows = (await session.execute(
        select(
            Ward.id,
            Ward.name,
            Ward.code,
            Ward.type,
            func.count(StockCard.nplpackid).label("below_par_count"),
        )
        .join(StockCard, StockCard.ward_id == Ward.id)
        .where(StockCard.par_level.isnot(None))
        .where(StockCard.quantity_on_hand < StockCard.par_level)
        .group_by(Ward.id, Ward.name, Ward.code, Ward.type)
        .order_by(func.count(StockCard.nplpackid).desc())
        .limit(6)
    )).all()
    top_below_par_wards = [
        TopBelowParWard(
            ward_id=r.id,
            ward_name=r.name,
            ward_code=r.code,
            ward_type=r.type,
            below_par_count=r.below_par_count,
        )
        for r in top_rows
    ]

    return DashboardStats(
        total_wards=total_wards,
        active_packages=active_packages,
        below_par_items=below_par_items,
        open_orders=open_orders,
        order_by_status=order_by_status,
        stock_by_type=stock_by_type,
        top_below_par_wards=top_below_par_wards,
    )


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------


@router.get("/analytics/orders", response_model=OrderAnalytics)
async def get_order_analytics(
    session: SessionDep,
    year: Annotated[int | None, Query()] = None,
    supplier_id: Annotated[int | None, Query()] = None,
) -> OrderAnalytics:
    where = []
    if year:
        where.append(func.extract("year", Order.created_at) == year)
    if supplier_id:
        where.append(Order.supplier_id == supplier_id)

    month_expr = func.date_trunc("month", Order.created_at)
    monthly = (await session.execute(
        select(
            month_expr.label("month"),
            func.count(Order.id).label("count"),
            func.count(Order.id).filter(Order.on_time.is_(True)).label("on_time"),
            func.count(Order.id).filter(Order.on_time.isnot(None)).label("with_timing"),
        )
        .where(*where)
        .group_by(month_expr)
        .order_by(month_expr)
    )).all()

    supplier_rows = (await session.execute(
        select(Supplier.name.label("supplier_name"), func.count(Order.id).label("order_count"))
        .join(Order, Order.supplier_id == Supplier.id)
        .where(*where)
        .group_by(Supplier.name)
        .order_by(func.count(Order.id).desc())
    )).all()

    return OrderAnalytics(
        by_month=[
            MonthlyOrderStat(month=r.month.strftime("%Y-%m"), count=r.count, on_time=r.on_time, with_timing=r.with_timing)
            for r in monthly
        ],
        by_supplier=[SupplierStat(supplier_name=r.supplier_name, order_count=r.order_count) for r in supplier_rows],
    )


@router.get("/analytics/wards", response_model=WardAnalytics)
async def get_ward_analytics(
    session: SessionDep,
    type: Annotated[str | None, Query()] = None,
    region: Annotated[str | None, Query()] = None,
) -> WardAnalytics:
    ward_where = []
    if type:
        ward_where.append(Ward.type == type)
    if region:
        ward_where.append(Ward.region == region)

    month_expr = func.date_trunc("month", Order.created_at)
    monthly = (await session.execute(
        select(month_expr.label("month"), func.count(Order.id).label("count"))
        .join(Ward, Ward.id == Order.ward_id)
        .where(*ward_where)
        .group_by(month_expr)
        .order_by(month_expr)
    )).all()

    type_rows = (await session.execute(
        select(Ward.type.label("ward_type"), func.count(Order.id).label("order_count"))
        .join(Order, Order.ward_id == Ward.id)
        .where(*ward_where)
        .group_by(Ward.type)
        .order_by(func.count(Order.id).desc())
    )).all()

    top_rows = (await session.execute(
        select(Ward.id, Ward.name, Ward.code, Ward.type, func.count(Order.id).label("order_count"))
        .join(Order, Order.ward_id == Ward.id)
        .where(*ward_where)
        .group_by(Ward.id, Ward.name, Ward.code, Ward.type)
        .order_by(func.count(Order.id).desc())
        .limit(10)
    )).all()

    # Avg lines per order by month
    lines_per_order_sq = (
        select(OrderLine.order_id, func.count(OrderLine.id).label("line_count"))
        .group_by(OrderLine.order_id)
        .subquery()
    )
    month_expr2 = func.date_trunc("month", Order.created_at)
    avg_rows = (await session.execute(
        select(month_expr2.label("month"), func.avg(lines_per_order_sq.c.line_count).label("avg_lines"))
        .join(lines_per_order_sq, lines_per_order_sq.c.order_id == Order.id)
        .join(Ward, Ward.id == Order.ward_id)
        .where(*ward_where)
        .group_by(month_expr2)
        .order_by(month_expr2)
    )).all()

    # All regions by order count (chart slices to top 5; length used for KPI)
    region_rows = (await session.execute(
        select(Ward.region.label("region"), func.count(Order.id).label("order_count"))
        .join(Order, Order.ward_id == Ward.id)
        .where(*ward_where)
        .group_by(Ward.region)
        .order_by(func.count(Order.id).desc())
    )).all()

    return WardAnalytics(
        by_month=[MonthlyOrderStat(month=r.month.strftime("%Y-%m"), count=r.count, on_time=0, with_timing=0) for r in monthly],
        by_type=[WardTypeStat(ward_type=r.ward_type, order_count=r.order_count) for r in type_rows],
        top_wards=[TopWard(ward_id=r.id, ward_name=r.name, ward_code=r.code, ward_type=r.type, order_count=r.order_count) for r in top_rows],
        avg_units_by_month=[MonthlyAvgUnits(month=r.month.strftime("%Y-%m"), avg_lines=round(float(r.avg_lines), 1)) for r in avg_rows],
        by_region_orders=[RegionOrderCount(region=r.region, order_count=r.order_count) for r in region_rows],
    )


# ---------------------------------------------------------------------------
# Wards
# ---------------------------------------------------------------------------


@router.get("/wards", response_model=WardPage)
async def list_wards(
    session: SessionDep,
    region: Annotated[str | None, Query(description="Filter by region name")] = None,
    type: Annotated[str | None, Query(description="Filter by ward type")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> WardPage:
    """List care units, optionally filtered by region and/or ward type."""
    stmt = select(Ward)
    count_stmt = select(func.count()).select_from(Ward)
    if region:
        cond = Ward.region == region
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    if type:
        cond = Ward.type == type
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    total = await session.scalar(count_stmt) or 0
    rows = (await session.scalars(stmt.order_by(Ward.name).limit(limit).offset(offset))).all()
    return WardPage(
        items=[WardRead.model_validate(r) for r in rows],
        total=total, limit=limit, offset=offset,
    )


@router.get("/wards/{ward_id}", response_model=WardRead)
async def get_ward(ward_id: int, session: SessionDep) -> Ward:
    """Fetch a single care unit by id."""
    return await get_or_404(session, Ward, ward_id, "ward not found")


@router.get("/wards/{ward_id}/stock", response_model=list[StockCardRead])
async def get_ward_stock(
    ward_id: int,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[StockCardRead]:
    """List stock cards for a care unit, ordered by package id."""
    await get_or_404(session, Ward, ward_id, "ward not found")
    rows = (
        await session.execute(
            select(StockCard, Package.pack_text, Medication.name)
            .join(Package, Package.nplpackid == StockCard.nplpackid, isouter=True)
            .join(Medication, Medication.nplid == Package.nplid, isouter=True)
            .where(StockCard.ward_id == ward_id)
            .order_by(StockCard.nplpackid)
            .limit(limit)
            .offset(offset)
        )
    ).all()
    result = []
    for sc, pack_text, med_name in rows:
        read = StockCardRead.model_validate(sc)
        read.medication_name = med_name
        read.pack_text = pack_text
        result.append(read)
    return result


@router.get("/wards/{ward_id}/orders", response_model=OrderPage)
async def get_ward_orders(
    ward_id: int,
    session: SessionDep,
    status: Annotated[str | None, Query(description="Filter by order status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> OrderPage:
    """List orders for a care unit, newest first."""
    await get_or_404(session, Ward, ward_id, "ward not found")
    stmt = select(Order).where(Order.ward_id == ward_id)
    count_stmt = select(func.count()).select_from(Order).where(Order.ward_id == ward_id)
    if status:
        cond = Order.status == status
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    total = await session.scalar(count_stmt) or 0
    rows = (
        await session.scalars(stmt.order_by(Order.created_at.desc()).limit(limit).offset(offset))
    ).all()
    return OrderPage(
        items=[OrderRead.model_validate(r) for r in rows],
        total=total, limit=limit, offset=offset,
    )


# ---------------------------------------------------------------------------
# Suppliers
# ---------------------------------------------------------------------------


@router.get("/suppliers", response_model=list[SupplierRead])
async def list_suppliers(session: SessionDep) -> Sequence[Supplier]:
    """List all pharmaceutical distributors."""
    return (await session.scalars(select(Supplier).order_by(Supplier.name))).all()


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------


@router.get("/orders", response_model=OrderPage)
async def list_orders(
    session: SessionDep,
    ward_id: Annotated[int | None, Query(description="Filter by ward")] = None,
    supplier_id: Annotated[int | None, Query(description="Filter by supplier")] = None,
    status: Annotated[OrderStatus | None, Query(description="Filter by status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> OrderPage:
    """List orders with optional filters, newest first."""
    stmt = select(Order)
    count_stmt = select(func.count()).select_from(Order)
    if ward_id is not None:
        cond = Order.ward_id == ward_id
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    if supplier_id is not None:
        cond = Order.supplier_id == supplier_id
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    if status is not None:
        cond = Order.status == status
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    total = await session.scalar(count_stmt) or 0
    rows = (
        await session.scalars(stmt.order_by(Order.created_at.desc()).limit(limit).offset(offset))
    ).all()
    return OrderPage(
        items=[OrderRead.model_validate(r) for r in rows],
        total=total, limit=limit, offset=offset,
    )


@router.get("/orders/{order_id}", response_model=OrderDetail)
async def get_order(order_id: int, session: SessionDep) -> OrderDetail:
    """Fetch an order with all its line items, including product names."""
    order = await get_or_404(session, Order, order_id, "order not found")
    rows = (
        await session.execute(
            select(OrderLine, Package.pack_text, Medication.name)
            .join(Package, Package.nplpackid == OrderLine.nplpackid, isouter=True)
            .join(Medication, Medication.nplid == Package.nplid, isouter=True)
            .where(OrderLine.order_id == order_id)
            .order_by(OrderLine.id)
        )
    ).all()
    detail = OrderDetail.model_validate(order)
    line_reads = []
    for ln, pack_text, med_name in rows:
        read = OrderLineRead.model_validate(ln)
        read.medication_name = med_name
        read.pack_text = pack_text
        line_reads.append(read)
    detail.lines = line_reads  # type: ignore[attr-defined]
    return detail


# ---------------------------------------------------------------------------
# Global stock overview
# ---------------------------------------------------------------------------


@router.get("/stock", response_model=StockOverviewPage)
async def list_stock(
    session: SessionDep,
    ward_id: Annotated[int | None, Query()] = None,
    below_par: Annotated[bool | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> StockOverviewPage:
    """Global stock overview — active medicines only, optionally filtered."""
    # Always restrict to active (non-withdrawn) packages.
    active_pkg = or_(Package.withdrawal_date.is_(None), Package.withdrawal_date > func.current_date())

    where = [active_pkg]
    if ward_id is not None:
        where.append(StockCard.ward_id == ward_id)
    if below_par:
        where.append(StockCard.par_level.isnot(None))
        where.append(StockCard.quantity_on_hand < StockCard.par_level)

    base = (
        select(StockCard)
        .join(Package, Package.nplpackid == StockCard.nplpackid)
        .where(*where)
    )
    total = (await session.scalar(select(func.count()).select_from(base.subquery()))) or 0

    rows = (
        await session.execute(
            select(StockCard, Ward.name, Ward.code, Package.pack_text, Medication.name)
            .join(Ward, Ward.id == StockCard.ward_id)
            .join(Package, Package.nplpackid == StockCard.nplpackid)
            .join(Medication, Medication.nplid == Package.nplid, isouter=True)
            .where(*where)
            .order_by(StockCard.ward_id, StockCard.nplpackid)
            .limit(limit)
            .offset(offset)
        )
    ).all()

    items = []
    for sc, ward_name, ward_code, pack_text, med_name in rows:
        units_needed = (
            sc.par_level - sc.quantity_on_hand
            if sc.par_level is not None and sc.quantity_on_hand < sc.par_level
            else None
        )
        items.append(StockOverviewItem(
            ward_id=sc.ward_id,
            ward_name=ward_name,
            ward_code=ward_code,
            nplpackid=sc.nplpackid,
            medication_name=med_name,
            pack_text=pack_text,
            quantity_on_hand=sc.quantity_on_hand,
            par_level=sc.par_level,
            max_level=sc.max_level,
            units_needed=units_needed,
        ))

    return StockOverviewPage(items=items, total=total, limit=limit, offset=offset)


# ---------------------------------------------------------------------------
# Stock transactions
# ---------------------------------------------------------------------------


@router.get("/wards/{ward_id}/transactions", response_model=list[StockTransactionRead])
async def get_ward_transactions(
    ward_id: int,
    session: SessionDep,
    nplpackid: Annotated[str | None, Query(description="Filter by package")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> Sequence[StockTransaction]:
    """Recent stock transactions for a ward, newest first."""
    await get_or_404(session, Ward, ward_id, "ward not found")
    stmt = select(StockTransaction).where(StockTransaction.ward_id == ward_id)
    if nplpackid:
        stmt = stmt.where(StockTransaction.nplpackid == nplpackid)
    stmt = stmt.order_by(StockTransaction.created_at.desc()).limit(limit)
    return (await session.scalars(stmt)).all()
