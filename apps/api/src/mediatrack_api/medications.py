from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from .deps import SessionDep, get_or_404
from .models import Medication, Package
from .schemas import MedicationPage, MedicationRead, PackageRead

router = APIRouter(prefix="/medications", tags=["medications"])


@router.get("", response_model=MedicationPage)
async def list_medications(
    session: SessionDep,
    q: Annotated[str | None, Query(description="Case-insensitive substring match on name")] = None,
    atc: Annotated[str | None, Query(description="ATC code prefix, e.g. N02")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MedicationPage:
    """List medications, optionally filtered by name substring and/or ATC prefix."""
    stmt = select(Medication)
    count_stmt = select(func.count()).select_from(Medication)
    if q:
        # icontains/istartswith escape % and _ in the input, so they match literally
        # rather than acting as LIKE wildcards.
        cond = Medication.name.icontains(q, autoescape=True)
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    if atc:
        cond = Medication.atc.istartswith(atc, autoescape=True)
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)

    total = await session.scalar(count_stmt) or 0
    rows = (await session.scalars(stmt.order_by(Medication.name).limit(limit).offset(offset))).all()
    items = [MedicationRead.model_validate(row) for row in rows]
    return MedicationPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/{nplid}", response_model=MedicationRead)
async def get_medication(nplid: str, session: SessionDep) -> Medication:
    """Fetch a single medication by its NPL id."""
    return await get_or_404(session, Medication, nplid, "medication not found")


@router.get("/{nplid}/packages", response_model=list[PackageRead])
async def list_medication_packages(
    nplid: str,
    session: SessionDep,
    live: Annotated[bool | None, Query(description="true = orderable, false = withdrawn")] = None,
) -> Sequence[Package]:
    """List the packages under a medication. 404 if the medication does not exist."""
    await get_or_404(session, Medication, nplid, "medication not found")
    stmt = select(Package).where(Package.nplid == nplid)
    if live is not None:
        stmt = stmt.where(Package.orderable if live else ~Package.orderable)
    return (await session.scalars(stmt.order_by(Package.nplpackid))).all()
