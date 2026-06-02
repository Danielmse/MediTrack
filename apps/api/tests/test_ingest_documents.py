from datetime import date
from pathlib import Path

from mediatrack_api.catalog.ingest_documents import document_id, extract_text, parse_index

URL_A = "https://docetp.mpa.se/LMF/A_SmPC.pdf"
URL_B = "https://docetp.mpa.se/LMF/B_SmPC.pdf"


def _index_xml(*rows: dict[str, str]) -> str:
    lists = "".join(
        "<DocumentList>" + "".join(f"<{k}>{v}</{k}>" for k, v in r.items()) + "</DocumentList>"
        for r in rows
    )
    return f"<ArrayOfDocumentList>{lists}</ArrayOfDocumentList>"


def _row(
    nplid: str,
    url: str,
    typ: str = "SmPC",
    lang: str = "Svensk",
    version: str = "2025-10-20",
    name: str = "Doc",
) -> dict[str, str]:
    return {
        "Typ": typ,
        "NplId": nplid,
        "DokumentLänk": url,
        "Språk": lang,
        "DennaVersionGodkänd": version,
        "DokumentNamn": name,
    }


def test_document_id_is_stable_and_distinct() -> None:
    assert document_id(URL_A) == document_id(URL_A)
    assert len(document_id(URL_A)) == 32
    assert document_id(URL_A) != document_id(URL_B)


def test_parse_index_dedupes_documents_and_skips_orphans(tmp_path: Path) -> None:
    xml = _index_xml(
        _row("00000000000001", URL_A),  # med 1 → doc A
        _row("00000000000002", URL_A),  # med 2 → same doc A (shared)
        _row("00000000000001", URL_B, lang="Engelsk"),  # med 1 → doc B
        _row("00000000000001", "https://x/pl.pdf", typ="PL"),  # not SmPC → ignored
        _row("99999999999999", "https://x/orphan.pdf"),  # unknown nplid → skipped
    )
    path = tmp_path / "produktdokument.xml"
    path.write_text(xml, encoding="utf-8")

    parsed = parse_index(path, known_nplids={"00000000000001", "00000000000002"})

    # one Document per unique PDF; A is shared, B is not
    assert {d["id"] for d in parsed.documents} == {document_id(URL_A), document_id(URL_B)}
    # the many-to-many links: (med1,A), (med2,A), (med1,B)
    assert sorted((link["nplid"], link["document_id"]) for link in parsed.links) == sorted(
        [
            ("00000000000001", document_id(URL_A)),
            ("00000000000002", document_id(URL_A)),
            ("00000000000001", document_id(URL_B)),
        ]
    )
    doc_a = next(d for d in parsed.documents if d["id"] == document_id(URL_A))
    assert doc_a["language"] == "Svensk"
    assert doc_a["version_date"] == date(2025, 10, 20)
    # blob fields are filled later, from the PDF
    assert doc_a["sha256"] is None and doc_a["object_key"] is None and doc_a["text"] is None


def test_parse_index_maps_placeholder_version_to_none(tmp_path: Path) -> None:
    path = tmp_path / "produktdokument.xml"
    path.write_text(
        _index_xml(_row("00000000000001", URL_A, version="0001-01-01")), encoding="utf-8"
    )
    parsed = parse_index(path, known_nplids={"00000000000001"})
    assert parsed.documents[0]["version_date"] is None


def test_extract_text_returns_none_on_non_pdf() -> None:
    assert extract_text(b"this is not a pdf") is None
