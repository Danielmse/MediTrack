# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from datetime import date, datetime
from enum import StrEnum

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    ColumnElement,
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
    case,
    func,
    or_,
)
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base

# One embedding per medication (the purchasable product), produced by Qwen3-Embedding-0.6B.
EMBEDDING_DIM = 1024


class Medication(Base):
    """A medicinal product from the Swedish NPL register -- one row per nplid.

    This is the clinical identity a care unit searches by (name, ATC, form).
    Orderable packages and stock attach later, at the package (nplpackid) level.
    Fields and nullability follow the profiling in notebooks/explore_npl.ipynb.
    """

    __tablename__ = "medications"

    # nplid is the stable national product identifier -- used directly as the key.
    nplid: Mapped[str] = mapped_column(String(14), primary_key=True)

    name: Mapped[str] = mapped_column(String)
    atc: Mapped[str] = mapped_column(String(8), index=True)  # ATC code (≤8); the main search facet

    # form/route are NPL lexicon codes. We validate them against the lexicons at
    # ingest (see mediatrack_api.ingest) rather than as DB enums: the code sets are
    # large and governed upstream, so the lexicon -- not the schema -- is the authority.
    form: Mapped[str] = mapped_column(String(6))  # form code, e.g. TABLET
    form_name: Mapped[str] = mapped_column(String)  # decoded form, e.g. Tablett

    strength: Mapped[str | None] = mapped_column(String)  # ~6% missing (combination products)
    route: Mapped[str | None] = mapped_column(String)  # decoded route name; ~47% absent

    # The product-level substance descriptor -- what the medicine contains, named as a
    # whole (combinations are a single entry). ~52% of products carry one, so it is a
    # nullable FK; the substance set is loaded first. See explore_substances.ipynb.
    substance_mpa_id: Mapped[str | None] = mapped_column(
        String(16), ForeignKey("substances.mpa_id"), index=True
    )

    # One vector per product, composed from its identity, substance, and clinical document
    # text (Qwen3-Embedding-0.6B, 1024-dim) -- for semantic search. Populated after ingest.
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Substance(Base):
    """An active substance (or named combination) from the NPL substance lexicon.

    What a medicine contains, named as a whole -- a combination such as
    "Adapalen + bensoylperoxid" is a single entry, not split into parts. A flat
    reference table that medications link to (at most one each); the per-ingredient
    composition is deliberately not modelled because its codes resolve to no name.
    See notebooks/explore_substances.ipynb.
    """

    __tablename__ = "substances"

    mpa_id: Mapped[str] = mapped_column(String(16), primary_key=True)  # e.g. MPA1000000000000
    name_sv: Mapped[str] = mapped_column(String)
    name_en: Mapped[str | None] = mapped_column(String)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class PackageStatus(StrEnum):
    """Where a package sits in its lifecycle, derived from its withdrawal date."""

    ACTIVE = "active"  # no withdrawal date
    SCHEDULED = "scheduled"  # withdrawal date in the future -- still orderable until then
    WITHDRAWN = "withdrawn"  # withdrawal date today or in the past


class Package(Base):
    """An orderable package (SKU) under a medicinal product -- one row per nplpackid.

    The package is what a ward actually stocks and orders. Each medication (nplid)
    owns many. Orderability is *time-dependent*: a package carries an optional
    withdrawal date, and whether it is orderable depends on that date relative to
    today -- so we store the date (the fact) and derive status/orderable from it,
    never a stored flag that goes stale. See notebooks/explore_packages.ipynb.
    """

    __tablename__ = "packages"

    nplpackid: Mapped[str] = mapped_column(String(14), primary_key=True)
    nplid: Mapped[str] = mapped_column(String(14), ForeignKey("medications.nplid"), index=True)
    pack_text: Mapped[str] = mapped_column(String)  # human pack description, e.g. blister of 20

    # The single stored fact (~52% of packages carry one); status/orderable derive from it.
    withdrawal_date: Mapped[date | None] = mapped_column(Date, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    @hybrid_property
    def status(self) -> PackageStatus:
        if self.withdrawal_date is None:
            return PackageStatus.ACTIVE
        return (
            PackageStatus.WITHDRAWN
            if self.withdrawal_date <= date.today()
            else PackageStatus.SCHEDULED
        )

    @status.inplace.expression
    @classmethod
    def _status_expression(cls) -> ColumnElement[PackageStatus]:
        return case(
            (cls.withdrawal_date.is_(None), PackageStatus.ACTIVE),
            (cls.withdrawal_date <= func.current_date(), PackageStatus.WITHDRAWN),
            else_=PackageStatus.SCHEDULED,
        )

    @hybrid_property
    def orderable(self) -> bool:
        return self.withdrawal_date is None or self.withdrawal_date > date.today()

    @orderable.inplace.expression
    @classmethod
    def _orderable_expression(cls) -> ColumnElement[bool]:
        return or_(cls.withdrawal_date.is_(None), cls.withdrawal_date > func.current_date())


class Document(Base):
    """A clinical product document -- currently the SmPC (produktresumé), the source of
    indications, dosing, and side effects. One row per *unique* PDF: the same SmPC is
    reused across product variants, so documents are deduplicated and linked to
    medications many-to-many through `medication_documents`.

    The PDF itself lives in object storage (`object_key` → SeaweedFS); the row keeps
    the searchable `text` and metadata. `sha256`, `object_key`, and `text` are filled
    when the blob is stored, so they are nullable until then. See explore_documents.ipynb.
    """

    __tablename__ = "documents"

    # A stable id derived from the source link (the fetcher names the file the same way).
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    typ: Mapped[str] = mapped_column(String(8))  # SmPC, PL, EPAR, … (SmPC for now)
    language: Mapped[str] = mapped_column(String)  # Svensk / Engelsk
    version_date: Mapped[date | None] = mapped_column(Date)  # approval date; absent for some
    name: Mapped[str] = mapped_column(String)  # the document's name
    source_url: Mapped[str] = mapped_column(String)  # the open-data PDF link

    sha256: Mapped[str | None] = mapped_column(String(64))  # content hash, set when stored
    object_key: Mapped[str | None] = mapped_column(String)  # key into the object store
    text: Mapped[str | None] = mapped_column(Text)  # extracted clinical text, for search/embedding

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class MedicationDocument(Base):
    """The many-to-many link between a medication and a document: one SmPC can serve
    many product variants, and a medication can carry several (versions/forms)."""

    __tablename__ = "medication_documents"

    nplid: Mapped[str] = mapped_column(
        String(14), ForeignKey("medications.nplid"), primary_key=True
    )
    document_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("documents.id"), primary_key=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
