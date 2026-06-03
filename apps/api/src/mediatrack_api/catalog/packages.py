# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from fastapi import APIRouter

from ..deps import SessionDep, get_or_404
from .models import Package
from .schemas import PackageRead

router = APIRouter(prefix="/packages", tags=["packages"])


@router.get("/{nplpackid}", response_model=PackageRead)
async def get_package(nplpackid: str, session: SessionDep) -> Package:
    """Fetch a single package by its NPL package id."""
    return await get_or_404(session, Package, nplpackid, "package not found")
