"""Load the Swedish NPL medication register into the medications table.

Parses the Nationell Produktlista product XML (one file per nplid), decodes the
pharmaceutical-form and route lexicons to their Swedish terms, and upserts one
Medication row per product. Idempotent: re-running refreshes names, strengths,
and updated_at without creating duplicates.

    python -m mediatrack_api.ingest <path-to-npl-dir>

where <path-to-npl-dir> holds Productdata/ and Lexicondata/ (see
notebooks/README.md for how to obtain the dataset — it is not redistributed).

The XPath queries mirror the profiling notebook, but use the stdlib XML parser
so the service stays dependency-light; the values are identical.

The load is atomic: every product is parsed first, then written in a single
transaction. A product missing a required field or carrying a form code that is
not in the lexicon is skipped; a malformed XML file is reported and aborts the
write — so the register is written whole or not at all.
"""

from __future__ import annotations

import asyncio
import sys
import xml.etree.ElementTree as ET
from itertools import batched
from pathlib import Path

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert

from .database import async_session_factory
from .models import Medication

# Product XML carries two namespaces; the lexicons use a third. A value lives
# either as element text (nplid, strength) or in a @v attribute (the rest).
NPL = {"npl": "urn:schemas-npl:instance:12", "mpa": "urn:schemas-npl:mpa:12"}
LEX = {"lx": "urn:schemas-npl:lexicon:5"}
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

# Columns refreshed on conflict; created_at keeps its original server default.
_REFRESHED = ("name", "atc", "form", "form_name", "strength", "route")


class IngestError(Exception):
    """The dataset is missing or unusable (wrong path, no files, bad lexicon)."""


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


def parse_product(
    path: Path, forms: dict[str, str], routes: dict[str, str]
) -> dict[str, str | None] | None:
    """One product XML -> a Medication row, or None if it is not a usable register
    entry: a required field (nplid, name, atc) is missing, or the form code is
    absent from the lexicon (form_name is required). An absent or unknown route
    decodes to NULL, as route is a secondary attribute missing for ~47% of products.
    """
    root = ET.parse(path).getroot()
    nplid = _text(root.find(".//mpa:nplid", NPL))
    name = _attr(root.find(".//mpa:medprodname", NPL), "v")
    atc = _attr(root.find(".//mpa:atc-code-lx", NPL), "v")
    form = _attr(root.find(".//mpa:pharmaceutical-form-lx", NPL), "v")
    form_name = forms.get(form) if form else None
    if not (nplid and name and atc and form and form_name):
        return None  # missing the required spine, or a form code we can't decode

    route = _attr(root.find(".//mpa:route-of-administration-lx", NPL), "v")
    return {
        "nplid": nplid,
        "name": name,
        "atc": atc,
        "form": form,
        "form_name": form_name,
        "strength": _text(root.find(".//mpa:strength-text/mpa:v", NPL)),
        "route": routes.get(route) if route else None,
    }


def parse_products(
    npl_dir: Path,
) -> tuple[list[dict[str, str | None]], list[tuple[str, str]], int]:
    """Parse every product file. Returns (rows, failures, skipped): failures is
    [(filename, reason)] for files that could not be parsed at all, and skipped
    counts products that parsed but were not usable (missing field or undecodable
    form). Missing directories or lexicons raise IngestError.
    """
    lex_dir = npl_dir / "Lexicondata"
    prod_dir = npl_dir / "Productdata"
    if not prod_dir.is_dir():
        raise IngestError(f"Productdata directory not found under {npl_dir}")

    forms = load_lexicon(lex_dir / "pharmaceutical-form-lx.xml")
    routes = load_lexicon(lex_dir / "route-of-administration-lx.xml")

    files = sorted(prod_dir.glob("*.xml"))
    if not files:
        raise IngestError(f"no product XML files in {prod_dir}")

    rows: list[dict[str, str | None]] = []
    failures: list[tuple[str, str]] = []
    skipped = 0
    for path in files:
        try:
            row = parse_product(path, forms, routes)
        except (ET.ParseError, OSError) as exc:
            failures.append((path.name, str(exc)))
            continue
        if row is None:
            skipped += 1
        else:
            rows.append(row)
    return rows, failures, skipped


async def ingest(
    npl_dir: Path, *, chunk_size: int = 1000
) -> tuple[int, list[tuple[str, str]], int]:
    """Parse all products and, only if every file parsed cleanly, upsert them in
    one transaction. Returns (rows_written, failures, skipped); writes nothing when
    there are failures, so the register is never left partially loaded.
    """
    rows, failures, skipped = parse_products(npl_dir)
    if failures:
        return 0, failures, skipped

    async with async_session_factory() as session:
        for chunk in batched(rows, chunk_size):
            stmt = pg_insert(Medication).values(list(chunk))
            stmt = stmt.on_conflict_do_update(
                index_elements=["nplid"],
                set_={col: stmt.excluded[col] for col in _REFRESHED} | {"updated_at": func.now()},
            )
            await session.execute(stmt)
        await session.commit()  # single commit — the whole load is one transaction
    return len(rows), failures, skipped


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python -m mediatrack_api.ingest <path-to-npl-dir>")
    try:
        written, failures, skipped = asyncio.run(ingest(Path(sys.argv[1])))
    except IngestError as exc:
        sys.exit(f"ingest failed: {exc}")

    for name, reason in failures:
        print(f"  {name}: {reason}", file=sys.stderr)
    if failures:
        sys.exit(f"aborted: {len(failures)} file(s) failed to parse; nothing was written")
    summary = f"ingested {written} medications"
    if skipped:
        summary += f"; skipped {skipped} (missing field or unknown form)"
    print(summary)


if __name__ == "__main__":
    main()
