from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Medication(Base):
    """A medicinal product from the Swedish NPL register — one row per nplid.

    This is the clinical identity a care unit searches by (name, ATC, form).
    Orderable packages and stock attach later, at the package (nplpackid) level.
    Fields and nullability follow the profiling in notebooks/explore_npl.ipynb.
    """

    __tablename__ = "medications"

    # nplid is the stable national product identifier — used directly as the key.
    nplid: Mapped[str] = mapped_column(String(14), primary_key=True)

    name: Mapped[str] = mapped_column(String)
    atc: Mapped[str] = mapped_column(String(8), index=True)  # ATC code (≤8); the main search facet

    # form/route are NPL lexicon codes. We validate them against the lexicons at
    # ingest (see mediatrack_api.ingest) rather than as DB enums: the code sets are
    # large and governed upstream, so the lexicon — not the schema — is the authority.
    form: Mapped[str] = mapped_column(String(6))  # form code, e.g. TABLET
    form_name: Mapped[str] = mapped_column(String)  # decoded form, e.g. Tablett

    strength: Mapped[str | None] = mapped_column(String)  # ~6% missing (combination products)
    route: Mapped[str | None] = mapped_column(String)  # decoded route name; ~47% absent

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
