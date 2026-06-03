# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""Load the product-document index into Postgres and push blobs to the object store.

Parses ``produktdokument.xml``, keeps the SmPC documents whose ``nplid`` is a real
medication, and upserts one :class:`Document` per *unique* PDF plus the many-to-many
:class:`MedicationDocument` links. For each document whose PDF was fetched (see
``scripts/fetch_documents.py``), the blob is stored in the object store (``object_key``)
and its text extracted for search.

    python -m mediatrack_api.ingest_documents <documents-dir>

where ``<documents-dir>`` holds ``produktdokument.xml`` and ``pdfs/`` (see
notebooks/README.md for how to obtain them — they are not redistributed).

Idempotent: re-running refreshes rows without creating duplicates. The relationship is
many-to-many — one SmPC serves many product variants — so a document (and its blob) is
stored exactly once. See notebooks/explore_documents.ipynb.
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import sys
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from datetime import date
from itertools import batched
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple, TypedDict

from pypdf import PdfReader
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import async_session_factory
from . import storage
from .models import Document, Medication, MedicationDocument

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client

INDEX_FILE = "produktdokument.xml"
PDF_SUBDIR = "pdfs"
DOC_TYPE = "SmPC"  # the clinical produktresumé; other document types can be added later

# Columns refreshed on conflict; created_at keeps its server default.
_DOC_REFRESHED = (
    "typ",
    "language",
    "version_date",
    "name",
    "source_url",
    "sha256",
    "object_key",
    "text",
)


class IngestError(Exception):
    """The document index or directory is missing or unusable."""


class DocRow(TypedDict):
    id: str
    typ: str
    language: str
    version_date: date | None
    name: str
    source_url: str
    sha256: str | None
    object_key: str | None
    text: str | None


class Link(TypedDict):
    nplid: str
    document_id: str


class ParsedDocuments(NamedTuple):
    documents: list[DocRow]
    links: list[Link]


def document_id(url: str) -> str:
    """A document's stable id, derived from its link — the same key the fetcher uses to
    name the file, so a document maps to ``pdfs/<id>.pdf``."""
    return hashlib.sha256(url.encode()).hexdigest()[:32]


def _version_date(value: str) -> date | None:
    # Approval date; the 0001-.. placeholder (only on EMA/EPAR rows) becomes NULL.
    value = value.strip()
    return date.fromisoformat(value) if value and not value.startswith("0001") else None


def parse_index(path: Path, known_nplids: set[str]) -> ParsedDocuments:
    """``produktdokument.xml`` -> (documents, links). Keeps SmPC rows whose ``nplid`` is a
    real medication (orphans are skipped), deduplicates documents by id, and emits one link
    per (nplid, document). ``sha256`` / ``object_key`` / ``text`` are filled later, from the PDF.
    """
    root = ET.parse(path).getroot()
    documents: dict[str, DocRow] = {}
    links: list[Link] = []
    seen: set[tuple[str, str]] = set()
    for row in root.findall("DocumentList"):
        if (row.findtext("Typ") or "") != DOC_TYPE:
            continue
        nplid = (row.findtext("NplId") or "").strip()
        url = (row.findtext("DokumentLänk") or "").strip()
        if not (nplid and url) or nplid not in known_nplids:
            continue
        did = document_id(url)
        if did not in documents:
            documents[did] = DocRow(
                id=did,
                typ=DOC_TYPE,
                language=(row.findtext("Språk") or "").strip(),
                version_date=_version_date(row.findtext("DennaVersionGodkänd") or ""),
                name=(row.findtext("DokumentNamn") or "").strip(),
                source_url=url,
                sha256=None,
                object_key=None,
                text=None,
            )
        if (nplid, did) not in seen:
            seen.add((nplid, did))
            links.append(Link(nplid=nplid, document_id=did))
    return ParsedDocuments(list(documents.values()), links)


def extract_text(pdf_bytes: bytes) -> str | None:
    """Best-effort plain text from a PDF, or None if there is none. Real-world PDFs vary,
    so any read failure simply yields no text — the document is still stored."""
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:  # extraction is best-effort over messy third-party PDFs
        return None
    return text.strip() or None


async def _known_nplids() -> set[str]:
    async with async_session_factory() as session:
        return set((await session.scalars(select(Medication.nplid))).all())


def _store_blob_and_text(client: S3Client, doc: DocRow, pdf_dir: Path) -> bool:
    """If the document's PDF was fetched, store the blob and fill sha256/object_key/text.
    Returns True if a blob was stored."""
    pdf_path = pdf_dir / f"{doc['id']}.pdf"
    if not pdf_path.is_file():
        return False
    body = pdf_path.read_bytes()
    doc["sha256"] = hashlib.sha256(body).hexdigest()
    doc["object_key"] = storage.put_pdf(client, f"{DOC_TYPE.lower()}/{doc['id']}.pdf", body)
    doc["text"] = extract_text(body)
    return True


async def _upsert_documents(session: AsyncSession, rows: Sequence[DocRow], chunk_size: int) -> None:
    for chunk in batched(rows, chunk_size):
        stmt = pg_insert(Document).values(list(chunk))
        stmt = stmt.on_conflict_do_update(
            index_elements=["id"],
            set_={col: stmt.excluded[col] for col in _DOC_REFRESHED} | {"updated_at": func.now()},
        )
        await session.execute(stmt)


async def _upsert_links(session: AsyncSession, rows: Sequence[Link], chunk_size: int) -> None:
    for chunk in batched(rows, chunk_size):
        stmt = pg_insert(MedicationDocument).values(list(chunk))
        await session.execute(stmt.on_conflict_do_nothing(index_elements=["nplid", "document_id"]))


async def ingest_documents(docs_dir: Path, *, chunk_size: int = 500) -> tuple[int, int, int]:
    """Parse the index, store the fetched blobs + text, and upsert documents and links.
    Returns (documents, links, stored_blobs). Medications must already be loaded.
    """
    index = docs_dir / INDEX_FILE
    pdf_dir = docs_dir / PDF_SUBDIR
    if not index.is_file():
        raise IngestError(f"document index not found: {index}")

    known = await _known_nplids()
    if not known:
        raise IngestError("no medications loaded — load the register before documents")

    parsed = parse_index(index, known)

    client = storage.s3_client()
    storage.ensure_bucket(client)
    stored = sum(_store_blob_and_text(client, doc, pdf_dir) for doc in parsed.documents)

    async with async_session_factory() as session:
        # Documents first (the links reference them), then the links.
        await _upsert_documents(session, parsed.documents, chunk_size)
        await _upsert_links(session, parsed.links, chunk_size)
        await session.commit()
    return len(parsed.documents), len(parsed.links), stored


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python -m mediatrack_api.ingest_documents <documents-dir>")
    try:
        documents, links, stored = asyncio.run(ingest_documents(Path(sys.argv[1])))
    except IngestError as exc:
        sys.exit(f"ingest failed: {exc}")
    print(f"ingested {documents} documents and {links} medication links; stored {stored} blobs")


if __name__ == "__main__":
    main()
