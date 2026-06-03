# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""Compose each medication's text and store its embedding for semantic search.

One embedding per medication (the purchasable product). For every medication we build a
compact text from its identity (name, ATC, form, strength, route), its substance, and an
indication-anchored excerpt of each linked SmPC; embed it via the embedding service; and
store the 1024-dim vector. Run after the register and the documents are loaded.

    python -m mediatrack_api.embed_medications

Idempotent: re-running recomputes and overwrites the vectors.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from itertools import batched

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import async_session_factory
from . import embeddings
from .models import Document, Medication, MedicationDocument, Substance

# An SmPC is long and shares its structure with every other SmPC (name, composition, form,
# pharmacology, excipients…). Embedding the whole thing into one small vector drowns the one
# discriminative part — the indication, "what it treats" — so we anchor on it and take a short
# excerpt. ~2000 chars covers indications and the start of dosing.
MAX_CLINICAL_CHARS = 2000

# Seek the indication section, most specific first: the human SmPC §4.1 header (sv/en), the
# veterinary header, then the bare word as a last resort (in a normal SmPC the first hit precedes
# "kontraindikationer"). ~90% of docs carry the strong header — see explore_embeddings.ipynb.
_CLINICAL_ANCHORS = (
    "terapeutiska indikationer",
    "therapeutic indications",
    "indikationer för användning",
    "indications for use",
    "indikationer",
    "indications",
)


def clinical_excerpt(text: str, max_chars: int = MAX_CLINICAL_CHARS) -> str:
    """The indication-anchored slice of one SmPC. Empty if no indication anchor is found —
    the caller then falls back to identity + substance rather than embedding boilerplate."""
    low = text.lower()
    for anchor in _CLINICAL_ANCHORS:
        i = low.find(anchor)
        if i != -1:
            return text[i : i + max_chars].strip()
    return ""


def compose_text(
    name: str,
    atc: str,
    form_name: str,
    strength: str | None,
    route: str | None,
    substance: str | None,
    clinical: Sequence[str] | None,
    *,
    max_chars: int = MAX_CLINICAL_CHARS,
) -> str:
    """The text embedded for a medication: identity + substance + an indication excerpt of each
    linked SmPC. A product can link several documents (many-to-many), so each contributes its own
    ≤max_chars excerpt; docs with no indication anchor contribute nothing."""
    parts = [name]
    if substance:
        parts.append(f"substans: {substance}")
    parts.append(f"ATC: {atc}")
    parts.append(form_name)
    if strength:
        parts.append(strength)
    if route:
        parts.append(route)
    text = " · ".join(parts)
    excerpts = [clinical_excerpt(doc, max_chars) for doc in (clinical or [])]
    excerpts = [e for e in excerpts if e]
    if excerpts:
        text += "\n" + "\n".join(excerpts)
    return text


async def _substance_names(session: AsyncSession) -> dict[str, str]:
    rows = (await session.execute(select(Substance.mpa_id, Substance.name_sv))).all()
    return {mpa_id: name for mpa_id, name in rows}


async def _clinical_by_nplid(session: AsyncSession) -> dict[str, list[str]]:
    """Per nplid, the text of each linked SmPC document, kept separate so each gets its own
    indication excerpt — a product can link several (versions, languages, forms). Ordered by
    language then id so the excerpt order is deterministic across runs."""
    rows = (
        await session.execute(
            select(MedicationDocument.nplid, Document.text)
            .join(Document, Document.id == MedicationDocument.document_id)
            .where(Document.text.is_not(None))
            .order_by(MedicationDocument.nplid, Document.language, Document.id)
        )
    ).all()
    clinical: dict[str, list[str]] = {}
    for nplid, text in rows:
        clinical.setdefault(nplid, []).append(text)
    return clinical


async def embed_medications(*, batch_size: int = 64) -> int:
    """Compose and store an embedding for every medication. Returns the count embedded."""
    async with async_session_factory() as session:
        substances = await _substance_names(session)
        clinical = await _clinical_by_nplid(session)
        meds: Sequence[Medication] = (await session.scalars(select(Medication))).all()

        for batch in batched(meds, batch_size):
            texts = [
                compose_text(
                    m.name,
                    m.atc,
                    m.form_name,
                    m.strength,
                    m.route,
                    substances.get(m.substance_mpa_id) if m.substance_mpa_id else None,
                    clinical.get(m.nplid),
                )
                for m in batch
            ]
            vectors = await embeddings.embed(texts)
            for m, vector in zip(batch, vectors, strict=True):
                m.embedding = vector
            await session.flush()
        await session.commit()
        return len(meds)


def main() -> None:
    count = asyncio.run(embed_medications())
    print(f"embedded {count} medications")


if __name__ == "__main__":
    main()
