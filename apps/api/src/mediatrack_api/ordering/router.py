from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from ..deps import SessionDep, get_or_404
from .models import Order, OrderLine, OrderStatus, StockCard, StockTransaction, Supplier, Ward
from .schemas import (
    OrderDetail,
    OrderLineRead,
    OrderPage,
    OrderRead,
    StockCardRead,
    StockTransactionRead,
    SupplierRead,
    WardPage,
    WardRead,
)

router = APIRouter(tags=["ordering"])


# ---------------------------------------------------------------------------
# Wards
# ---------------------------------------------------------------------------


@router.get("/wards", response_model=WardPage)
async def list_wards(
    session: SessionDep,
    region: Annotated[str | None, Query(description="Filter by region name")] = None,
    type: Annotated[str | None, Query(description="Filter by ward type")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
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
async def get_ward_stock(ward_id: int, session: SessionDep) -> Sequence[StockCard]:
    """List all stock cards for a care unit, ordered by package id."""
    await get_or_404(session, Ward, ward_id, "ward not found")
    return (
        await session.scalars(
            select(StockCard)
            .where(StockCard.ward_id == ward_id)
            .order_by(StockCard.nplpackid)
        )
    ).all()


@router.get("/wards/{ward_id}/orders", response_model=OrderPage)
async def get_ward_orders(
    ward_id: int,
    session: SessionDep,
    status: Annotated[str | None, Query(description="Filter by order status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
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
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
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
    """Fetch an order with all its line items."""
    order = await get_or_404(session, Order, order_id, "order not found")
    lines = (
        await session.scalars(
            select(OrderLine).where(OrderLine.order_id == order_id).order_by(OrderLine.id)
        )
    ).all()
    detail = OrderDetail.model_validate(order)
    detail.lines = [OrderLineRead.model_validate(ln) for ln in lines]  # type: ignore[attr-defined]
    return detail


# ---------------------------------------------------------------------------
# Stock transactions
# ---------------------------------------------------------------------------


@router.get("/wards/{ward_id}/transactions", response_model=list[StockTransactionRead])
async def get_ward_transactions(
    ward_id: int,
    session: SessionDep,
    nplpackid: Annotated[str | None, Query(description="Filter by package")] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> Sequence[StockTransaction]:
    """Recent stock transactions for a ward, newest first."""
    await get_or_404(session, Ward, ward_id, "ward not found")
    stmt = (
        select(StockTransaction)
        .where(StockTransaction.ward_id == ward_id)
        .order_by(StockTransaction.created_at.desc())
        .limit(limit)
    )
    if nplpackid:
        stmt = stmt.where(StockTransaction.nplpackid == nplpackid)
    return (await session.scalars(stmt)).all()
