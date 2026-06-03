# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from .database import Base, get_db_session

SessionDep = Annotated[AsyncSession, Depends(get_db_session)]


async def get_or_404[M: Base](session: AsyncSession, model: type[M], pk: object, detail: str) -> M:
    """Fetch a row by primary key, or raise 404 with the given detail."""
    obj = await session.get(model, pk)
    if obj is None:
        raise HTTPException(status_code=404, detail=detail)
    return obj
