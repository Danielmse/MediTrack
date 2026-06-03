# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""Load the Swedish NPL medication register into the database.

Parses the Nationell Produktlista product XML (one file per nplid), decodes the
pharmaceutical-form and route lexicons to their Swedish terms, loads the substance
lexicon as a reference table, and upserts one Medication row per product (linked to
its substance) plus one Package row per orderable nplpackid beneath it. Idempotent:
re-running refreshes the data and updated_at without creating duplicates.

    python -m mediatrack_api.ingest <path-to-npl-dir>

where <path-to-npl-dir> holds Productdata/ and Lexicondata/ (see
notebooks/README.md for how to obtain the dataset — it is not redistributed).

The XPath queries mirror the profiling notebook, but use the stdlib XML parser
so the service stays dependency-light; the values are identical.

The load is atomic: everything is parsed first, then written in a single
transaction (substances, then medications, then packages, so every foreign key
holds). A product missing a required field or carrying a form code not in the
lexicon is skipped;
a malformed XML file is reported and aborts the write — so the register is
written whole or not at all.
"""

from __future__ import annotations

import asyncio
import sys
import xml.etree.ElementTree as ET
from collections.abc import Mapping, Sequence
from datetime import date
from itertools import batched
from pathlib import Path
from typing import NamedTuple

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import async_session_factory
from .models import Medication, Package, Substance

# Product XML carries two namespaces; the lexicons use a third. A value lives
# either as element text (nplid, strength) or in a @v attribute (the rest).
NPL = {"npl": "urn:schemas-npl:instance:12", "mpa": "urn:schemas-npl:mpa:12"}
LEX = {"lx": "urn:schemas-npl:lexicon:5"}
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

# Columns refreshed on conflict; created_at keeps its original server default.
_SUBST_REFRESHED = ("name_sv", "name_en")
_MED_REFRESHED = ("name", "atc", "form", "form_name", "strength", "route", "substance_mpa_id")
_PKG_REFRESHED = ("nplid", "pack_text", "withdrawal_date")


class IngestError(Exception):
    """The dataset is missing or unusable (wrong path, no files, bad lexicon)."""


class ParsedRegister(NamedTuple):
    substances: list[dict[str, str | None]]
    medications: list[dict[str, str | None]]
    packages: list[dict[str, str | date | None]]
    failures: list[tuple[str, str]]
    skipped: int


def _text(el: ET.Element | None) -> str | None:
    return el.text if el is not None else None


def _attr(el: ET.Element | None, name: str) -> str | None:
    return el.get(name) if el is not None else None


def load_lexicon(path: Path) -> dict[str, str]:
    """An NPL lexicon file -> {code: Swedish term}."""
    if not path.is_file():
        raise IngestError(f"lexicon not found: {path}")
    root = ET.parse(path).getroot()
    terms: dict[str, str] = {}
    for term in root.findall(".//lx:commonTerm", LEX):
        code = _text(term.find("lx:mpaId", LEX))
        name = next(
            (tn.get("v") for tn in term.findall("lx:term-name", LEX) if tn.get(XML_LANG) == "sv"),
            None,
        )
        if code and name:
            terms[code] = name
    return terms


def load_substances(path: Path) -> list[dict[str, str | None]]:
    """The substance lexicon -> one row per substance: {mpa_id, name_sv, name_en}.

    Both languages are kept (the source carries an English term too, usually equal
    to the Swedish). A substance without a Swedish name is skipped — name_sv is the
    one required field.
    """
    if not path.is_file():
        raise IngestError(f"substance lexicon not found: {path}")
    root = ET.parse(path).getroot()
    substances: list[dict[str, str | None]] = []
    for term in root.findall(".//lx:commonTerm", LEX):
        mpa_id = _text(term.find("lx:mpaId", LEX))
        names = {tn.get(XML_LANG): tn.get("v") for tn in term.findall("lx:term-name", LEX)}
        if mpa_id and names.get("sv"):
            substances.append(
                {"mpa_id": mpa_id, "name_sv": names["sv"], "name_en": names.get("en")}
            )
    return substances


def parse_product(
    root: ET.Element, forms: dict[str, str], routes: dict[str, str], substances: set[str]
) -> dict[str, str | None] | None:
    """A product XML root -> a Medication row, or None if it is not a usable
    register entry: a required field (nplid, name, atc) is missing, or the form
    code is absent from the lexicon (form_name is required). An absent or unknown
    route decodes to NULL, as route is missing for ~47% of products. The product's
    substance descriptor links the row to a Substance; an absent or unknown code
    links to NULL, so the foreign key always holds.
    """
    nplid = _text(root.find(".//mpa:nplid", NPL))
    name = _attr(root.find(".//mpa:medprodname", NPL), "v")
    atc = _attr(root.find(".//mpa:atc-code-lx", NPL), "v")
    form = _attr(root.find(".//mpa:pharmaceutical-form-lx", NPL), "v")
    form_name = forms.get(form) if form else None
    if not (nplid and name and atc and form and form_name):
        return None  # missing the required spine, or a form code we can't decode

    route = _attr(root.find(".//mpa:route-of-administration-lx", NPL), "v")
    substance = _attr(root.find(".//mpa:substance-description-lx", NPL), "v")
    return {
        "nplid": nplid,
        "name": name,
        "atc": atc,
        "form": form,
        "form_name": form_name,
        "strength": _text(root.find(".//mpa:strength-text/mpa:v", NPL)),
        "route": routes.get(route) if route else None,
        "substance_mpa_id": substance if substance in substances else None,
    }


def parse_packages(root: ET.Element) -> list[dict[str, str | date | None]]:
    """A product XML root -> one row per package beneath it. A package without an
    id or description is skipped. The withdrawal date (a clean ISO date when present)
    is kept verbatim; the model derives status/orderability from it.
    """
    nplid = _text(root.find(".//mpa:nplid", NPL))
    if nplid is None:
        return []
    packages: list[dict[str, str | date | None]] = []
    for pkg in root.findall(".//npl:package", NPL):
        nplpackid = _text(pkg.find("mpa:nplpackid", NPL))
        pack_text = _text(pkg.find("mpa:pack-text/mpa:v", NPL))
        if not (nplpackid and pack_text):
            continue
        withdrawal = _text(pkg.find("mpa:pack-withdrawaldate", NPL))
        packages.append(
            {
                "nplpackid": nplpackid,
                "nplid": nplid,
                "pack_text": pack_text,
                "withdrawal_date": date.fromisoformat(withdrawal) if withdrawal else None,
            }
        )
    return packages


def parse_register(npl_dir: Path) -> ParsedRegister:
    """Parse every product file once, collecting medications and their packages.

    Packages are kept only for products that are themselves usable, so the
    foreign key to medications always holds. failures are files that could not be
    parsed at all; skipped counts products that parsed but were not usable.
    Missing directories or lexicons raise IngestError.
    """
    lex_dir = npl_dir / "Lexicondata"
    prod_dir = npl_dir / "Productdata"
    if not prod_dir.is_dir():
        raise IngestError(f"Productdata directory not found under {npl_dir}")

    forms = load_lexicon(lex_dir / "pharmaceutical-form-lx.xml")
    routes = load_lexicon(lex_dir / "route-of-administration-lx.xml")
    substances = load_substances(lex_dir / "substance-description-lx.xml")
    substance_ids = {mpa_id for s in substances if (mpa_id := s["mpa_id"])}

    files = sorted(prod_dir.glob("*.xml"))
    if not files:
        raise IngestError(f"no product XML files in {prod_dir}")

    medications: list[dict[str, str | None]] = []
    packages: list[dict[str, str | date | None]] = []
    failures: list[tuple[str, str]] = []
    skipped = 0
    for path in files:
        try:
            root = ET.parse(path).getroot()
        except (ET.ParseError, OSError) as exc:
            failures.append((path.name, str(exc)))
            continue
        medication = parse_product(root, forms, routes, substance_ids)
        if medication is None:
            skipped += 1
            continue
        medications.append(medication)
        packages.extend(parse_packages(root))
    return ParsedRegister(substances, medications, packages, failures, skipped)


async def _upsert(
    session: AsyncSession,
    table: type[Medication] | type[Package] | type[Substance],
    rows: Sequence[Mapping[str, str | date | None]],
    key: str,
    refreshed: tuple[str, ...],
    chunk_size: int,
) -> None:
    """Insert rows in chunks, refreshing the given columns on primary-key conflict."""
    for chunk in batched(rows, chunk_size):
        stmt = pg_insert(table).values(list(chunk))
        stmt = stmt.on_conflict_do_update(
            index_elements=[key],
            set_={col: stmt.excluded[col] for col in refreshed} | {"updated_at": func.now()},
        )
        await session.execute(stmt)


async def ingest(
    npl_dir: Path, *, chunk_size: int = 1000
) -> tuple[int, int, int, list[tuple[str, str]], int]:
    """Parse the register and, only if every file parsed cleanly, upsert it in one
    transaction. Returns (substances, medications, packages, failures, skipped);
    writes nothing when there are failures, so the database is never left partially
    loaded.
    """
    parsed = parse_register(npl_dir)
    if parsed.failures:
        return 0, 0, 0, parsed.failures, parsed.skipped

    async with async_session_factory() as session:
        # Substances first (medications reference them), then medications, then packages,
        # so every foreign key holds.
        await _upsert(session, Substance, parsed.substances, "mpa_id", _SUBST_REFRESHED, chunk_size)
        await _upsert(session, Medication, parsed.medications, "nplid", _MED_REFRESHED, chunk_size)
        await _upsert(session, Package, parsed.packages, "nplpackid", _PKG_REFRESHED, chunk_size)
        await session.commit()  # single commit — the whole load is one transaction
    return (
        len(parsed.substances),
        len(parsed.medications),
        len(parsed.packages),
        parsed.failures,
        parsed.skipped,
    )


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python -m mediatrack_api.ingest <path-to-npl-dir>")
    try:
        substances, medications, packages, failures, skipped = asyncio.run(
            ingest(Path(sys.argv[1]))
        )
    except IngestError as exc:
        sys.exit(f"ingest failed: {exc}")

    for name, reason in failures:
        print(f"  {name}: {reason}", file=sys.stderr)
    if failures:
        sys.exit(f"aborted: {len(failures)} file(s) failed to parse; nothing was written")
    summary = f"ingested {substances} substances, {medications} medications and {packages} packages"
    if skipped:
        summary += f"; skipped {skipped} products (missing field or unknown form)"
    print(summary)


if __name__ == "__main__":
    main()
