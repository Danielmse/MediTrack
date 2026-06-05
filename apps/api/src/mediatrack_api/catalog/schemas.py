# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from datetime import date

from pydantic import BaseModel, ConfigDict

from .models import PackageStatus


class SubstanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    mpa_id: str
    name_sv: str
    name_en: str | None


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    language: str
    version_date: date | None


class DocumentReadWithText(DocumentRead):
    text: str | None


class MedicationDetails(BaseModel):
    """Substance and linked clinical documents for a single medication."""
    substance: SubstanceRead | None
    documents: list[DocumentReadWithText]


class MedicationRead(BaseModel):
    """A medication as returned by the API — the clinical identity from NPL."""

    model_config = ConfigDict(from_attributes=True)

    nplid: str
    name: str
    atc: str
    form: str
    form_name: str
    strength: str | None
    route: str | None
    substance_name: str | None = None


class MedicationHit(MedicationRead):
    """A semantic-search result: a medication with its relevance score (1 = identical,
    0 = unrelated), derived from the cosine similarity of the query and product vectors."""

    score: float


class MedicationPage(BaseModel):
    """A page of medications together with the total matching the filters."""

    items: list[MedicationRead]
    total: int
    limit: int
    offset: int


class PackageRead(BaseModel):
    """A package (orderable SKU) under a medication, as returned by the API.

    `status` and `orderable` are derived from `withdrawal_date` (a future date means
    the pack is scheduled for withdrawal but still orderable today).
    """

    model_config = ConfigDict(from_attributes=True)

    nplpackid: str
    nplid: str
    pack_text: str
    withdrawal_date: date | None
    status: PackageStatus
    orderable: bool
