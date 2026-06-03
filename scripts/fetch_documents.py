"""Fetch Läkemedelsverket product-document PDFs listed in the open-data index.

Reads the product-document index (``raw_data/documents/produktdokument.xml``), selects
the document types of interest (default: SmPC — the clinical produktresumé), and downloads
each *unique* PDF into ``raw_data/documents/pdfs/``.

Built to be safe and resumable:
  * host allowlist — only fetch from known Läkemedelsverket/EMA hosts, https only;
  * validates every download is a real PDF (``%PDF`` magic) so HTML error pages are
    never silently stored as ``.pdf``;
  * deduplicates by URL and names files by a URL hash (no filenames from data on disk);
  * caps file size, sets timeouts, retries transient failures with backoff;
  * idempotent — re-running skips files already fetched, so an interrupted run resumes;
  * writes a JSONL manifest mapping nplid -> local file for the ingest step.

Usage:
    python scripts/fetch_documents.py                 # all SmPC PDFs
    python scripts/fetch_documents.py --limit 20      # smoke test
    python scripts/fetch_documents.py --types SmPC PL # add package leaflets
"""

from __future__ import annotations

import argparse
import hashlib
import json
import ssl
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "raw_data" / "documents" / "produktdokument.xml"
OUT_DIR = ROOT / "raw_data" / "documents" / "pdfs"
MANIFEST = ROOT / "raw_data" / "documents" / "smpc_manifest.jsonl"

# Only these hosts are ever contacted; anything else in the index is skipped.
ALLOWED_HOSTS = {"docetp.mpa.se", "www.ema.europa.eu", "medicines.health.europa.eu"}

PDF_MAGIC = b"%PDF"
TIMEOUT = 60          # seconds per request
RETRIES = 3
BACKOFF = 2.0         # seconds, multiplied per attempt
MIN_BYTES = 200       # smaller than this is an error page, not a document
MAX_BYTES = 80 * 1024 * 1024
_SSL = ssl.create_default_context()  # verifies certificates


def url_to_filename(url: str) -> str:
    """A safe, collision-free local name derived from the URL (never from index text)."""
    return hashlib.sha256(url.encode()).hexdigest()[:32] + ".pdf"


def select_documents(types: set[str]) -> dict[str, list[str]]:
    """Map each unique document URL -> the nplids that reference it (deduplicated)."""
    root = ET.parse(INDEX).getroot()
    by_url: dict[str, list[str]] = {}
    skipped_host = 0
    for row in root.findall("DocumentList"):
        if (row.findtext("Typ") or "") not in types:
            continue
        url = (row.findtext("DokumentLänk") or "").strip()
        nplid = (row.findtext("NplId") or "").strip()
        if not url or not nplid:
            continue
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.netloc not in ALLOWED_HOSTS:
            skipped_host += 1
            continue
        by_url.setdefault(url, [])
        if nplid not in by_url[url]:
            by_url[url].append(nplid)
    if skipped_host:
        print(f"  note: skipped {skipped_host} rows with a non-allowed host/scheme")
    return by_url


def fetch_one(url: str, dest: Path) -> tuple[str, str, int]:
    """Download one PDF to ``dest``. Returns (status, sha256, bytes).

    status is one of: 'skip' (already present), 'ok', 'fail'. Raises nothing — failures
    are returned, not thrown, so one bad document never aborts the run.
    """
    if dest.exists() and dest.stat().st_size >= MIN_BYTES:
        data = dest.read_bytes()
        return "skip", hashlib.sha256(data).hexdigest(), len(data)

    last = ""
    for attempt in range(1, RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MediTrack/0.1 (data prep)"})
            with urllib.request.urlopen(req, timeout=TIMEOUT, context=_SSL) as resp:
                data = resp.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                return "fail", f"oversize >{MAX_BYTES}", 0
            if len(data) < MIN_BYTES or not data.startswith(PDF_MAGIC):
                last = f"not a pdf ({len(data)} bytes)"
                break  # a valid 200 that isn't a PDF won't fix itself on retry
            tmp = dest.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(dest)
            return "ok", hashlib.sha256(data).hexdigest(), len(data)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = str(getattr(exc, "reason", exc))
            if attempt < RETRIES:
                time.sleep(BACKOFF * attempt)
    return "fail", last, 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--types", nargs="+", default=["SmPC"], help="document types to fetch")
    ap.add_argument("--workers", type=int, default=6, help="concurrent downloads")
    ap.add_argument("--limit", type=int, default=0, help="cap downloads (0 = all)")
    args = ap.parse_args()

    if not INDEX.exists():
        sys.exit(f"index not found: {INDEX} — download it first")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    by_url = select_documents(set(args.types))
    urls = list(by_url)
    if args.limit:
        urls = urls[: args.limit]
    print(f"types={args.types}  unique PDFs={len(by_url)}  to fetch this run={len(urls)}")

    ok = skip = fail = total_bytes = 0
    failures: list[tuple[str, str]] = []
    rows: list[dict] = []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(fetch_one, u, OUT_DIR / url_to_filename(u)): u for u in urls}
        for i, fut in enumerate(as_completed(futs), 1):
            url = futs[fut]
            status, info, nbytes = fut.result()
            if status == "ok":
                ok += 1
                total_bytes += nbytes
            elif status == "skip":
                skip += 1
                total_bytes += nbytes
            else:
                fail += 1
                failures.append((url, info))
            if status != "fail":
                rows.append({
                    "file": url_to_filename(url), "url": url,
                    "sha256": info, "bytes": nbytes, "nplids": by_url[url],
                })
            if i % 250 == 0 or i == len(urls):
                rate = i / max(time.time() - t0, 1)
                print(f"  {i}/{len(urls)}  ok={ok} skip={skip} fail={fail}  "
                      f"{total_bytes/1e9:.2f}GB  {rate:.1f}/s", flush=True)

    MANIFEST.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    print(f"\ndone: ok={ok} skip={skip} fail={fail}  {total_bytes/1e9:.2f}GB  "
          f"manifest={MANIFEST.relative_to(ROOT)} ({len(rows)} docs)")
    if failures:
        print(f"first failures ({min(len(failures),10)} of {len(failures)}):")
        for url, why in failures[:10]:
            print(f"  {why}: {url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
