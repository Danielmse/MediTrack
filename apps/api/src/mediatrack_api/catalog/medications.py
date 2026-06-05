# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from ..deps import SessionDep, get_or_404
from . import embeddings
from .models import Document, Medication, MedicationDocument, Package, Substance
from .schemas import (
    DocumentReadWithText,
    MedicationDetails,
    MedicationHit,
    MedicationPage,
    MedicationRead,
    PackageRead,
)

router = APIRouter(prefix="/medications", tags=["medications"])


async def _with_substance_names(
    session: SessionDep, meds: Sequence[Medication]
) -> list[MedicationRead]:
    """Bulk-load substance names for a batch of medications (one extra query)."""
    ids = {m.substance_mpa_id for m in meds if m.substance_mpa_id}
    names: dict[str, str] = {}
    if ids:
        rows = (await session.execute(
            select(Substance.mpa_id, Substance.name_sv).where(Substance.mpa_id.in_(ids))
        )).all()
        names = {mpa_id: name for mpa_id, name in rows}
    result = []
    for m in meds:
        r = MedicationRead.model_validate(m)
        r.substance_name = names.get(m.substance_mpa_id) if m.substance_mpa_id else None
        result.append(r)
    return result


@router.get("", response_model=MedicationPage)
async def list_medications(
    session: SessionDep,
    q: Annotated[str | None, Query(description="Case-insensitive substring match on name")] = None,
    atc: Annotated[str | None, Query(description="ATC code prefix, e.g. N02")] = None,
    form: Annotated[str | None, Query(description="Exact form code, e.g. TABLET")] = None,
    route: Annotated[str | None, Query(description="Exact route name")] = None,
    has_substance: Annotated[bool | None, Query(description="true = only with a substance")] = None,
    has_docs: Annotated[bool | None, Query(description="true = only with a linked SmPC")] = None,
    has_packages: Annotated[bool | None, Query(description="true = with orderable package")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MedicationPage:
    """List medications with optional filters: name, ATC, form, route, substance, docs, packages."""
    stmt = select(Medication)
    count_stmt = select(func.count()).select_from(Medication)
    if q:
        cond = Medication.name.icontains(q, autoescape=True)
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    if atc:
        cond = Medication.atc.istartswith(atc, autoescape=True)
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    if form:
        cond = Medication.form == form
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    if route:
        cond = Medication.route == route
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    if has_substance is True:
        cond = Medication.substance_mpa_id.is_not(None)
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    if has_docs is True:
        from sqlalchemy import exists
        sub = exists().where(MedicationDocument.nplid == Medication.nplid)
        stmt, count_stmt = stmt.where(sub), count_stmt.where(sub)
    if has_packages is True:
        from sqlalchemy import exists, or_
        sub = exists().where(
            (Package.nplid == Medication.nplid)
            & or_(Package.withdrawal_date.is_(None), Package.withdrawal_date > func.current_date())
        )
        stmt, count_stmt = stmt.where(sub), count_stmt.where(sub)

    total = await session.scalar(count_stmt) or 0
    rows = (await session.scalars(stmt.order_by(Medication.name).limit(limit).offset(offset))).all()
    items = await _with_substance_names(session, rows)
    return MedicationPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/search", response_model=list[MedicationHit])
async def search_medications(
    session: SessionDep,
    q: Annotated[str, Query(min_length=1, description="Natural-language query, e.g. 'mot feber'")],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    form: Annotated[str | None, Query()] = None,
    route: Annotated[str | None, Query()] = None,
    has_substance: Annotated[bool | None, Query()] = None,
    has_docs: Annotated[bool | None, Query()] = None,
    has_packages: Annotated[bool | None, Query()] = None,
) -> list[MedicationHit]:
    """Semantically search medications, respecting the same filters as the list endpoint."""
    from sqlalchemy import exists, or_, text
    try:
        [vector] = await embeddings.embed([q], is_query=True)
    except Exception:
        return []
    distance = Medication.embedding.cosine_distance(vector)

    stmt = (
        select(Medication, distance.label("distance"))
        .where(Medication.embedding.is_not(None))
    )
    if form:
        stmt = stmt.where(Medication.form == form)
    if route:
        stmt = stmt.where(Medication.route == route)
    if has_substance is True:
        stmt = stmt.where(Medication.substance_mpa_id.is_not(None))
    if has_docs is True:
        stmt = stmt.where(exists().where(MedicationDocument.nplid == Medication.nplid))
    if has_packages is True:
        stmt = stmt.where(exists().where(
            (Package.nplid == Medication.nplid)
            & or_(Package.withdrawal_date.is_(None), Package.withdrawal_date > func.current_date())
        ))

    # Disable index scans so pgvector uses a sequential scan and correctly
    # applies the WHERE conditions instead of returning HNSW-only candidates.
    has_filters = any([form, route, has_substance, has_docs, has_packages])
    if has_filters:
        await session.execute(text("SET LOCAL enable_indexscan = off"))

    rows = (await session.execute(stmt.order_by(distance).limit(limit))).all()
    meds = [m for m, _ in rows]
    reads = await _with_substance_names(session, meds)
    return [
        MedicationHit(**r.model_dump(), score=round(1.0 - float(dist), 4))
        for r, (_, dist) in zip(reads, rows, strict=True)
    ]


@router.get("/{nplid}/details", response_model=MedicationDetails)
async def get_medication_details(nplid: str, session: SessionDep) -> MedicationDetails:
    """Substance and linked clinical documents for a single medication."""
    med = await get_or_404(session, Medication, nplid, "medication not found")
    substance = (
        await session.get(Substance, med.substance_mpa_id)
        if med.substance_mpa_id else None
    )
    docs = (
        await session.scalars(
            select(Document)
            .join(MedicationDocument, MedicationDocument.document_id == Document.id)
            .where(MedicationDocument.nplid == nplid)
            .order_by(Document.language, Document.id)
        )
    ).all()
    return MedicationDetails(
        substance=substance,
        documents=[DocumentReadWithText.model_validate(d) for d in docs],
    )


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
