from pathlib import Path

import pytest

from mediatrack_api.ingest import IngestError, load_lexicon, parse_product, parse_products

FORMS = {"TABLET": "Tablett"}
ROUTES = {"ORAL": "Oral användning"}


def _product_xml(
    nplid: str = "00000000000001",
    name: str | None = None,
    atc: str | None = None,
    form: str | None = None,
    route: str | None = None,
    strength: str | None = None,
) -> str:
    parts = [f"<mpa:nplid>{nplid}</mpa:nplid>"]
    if name:
        parts.append(f'<mpa:medprodname v="{name}"/>')
    if atc:
        parts.append(f'<mpa:atc-code-lx v="{atc}"/>')
    if form:
        parts.append(f'<mpa:pharmaceutical-form-lx v="{form}"/>')
    if route:
        parts.append(f'<mpa:route-of-administration-lx v="{route}"/>')
    if strength:
        parts.append(f"<mpa:strength-text><mpa:v>{strength}</mpa:v></mpa:strength-text>")
    return (
        '<npl:medicinalproduct xmlns:npl="urn:schemas-npl:instance:12"'
        f' xmlns:mpa="urn:schemas-npl:mpa:12">{"".join(parts)}</npl:medicinalproduct>'
    )


def _write(tmp_path: Path, xml: str) -> Path:
    path = tmp_path / "product.xml"
    path.write_text(xml, encoding="utf-8")
    return path


def test_parse_product_decodes_form_and_route(tmp_path: Path) -> None:
    xml = _product_xml(
        name="Alvedon", atc="N02BE01", form="TABLET", route="ORAL", strength="500 mg"
    )
    assert parse_product(_write(tmp_path, xml), FORMS, ROUTES) == {
        "nplid": "00000000000001",
        "name": "Alvedon",
        "atc": "N02BE01",
        "form": "TABLET",
        "form_name": "Tablett",
        "strength": "500 mg",
        "route": "Oral användning",
    }


def test_product_missing_required_field_is_skipped(tmp_path: Path) -> None:
    xml = _product_xml(name="Nameless")  # no atc, no form
    assert parse_product(_write(tmp_path, xml), FORMS, ROUTES) is None


def test_unknown_form_code_is_skipped(tmp_path: Path) -> None:
    xml = _product_xml(name="X", atc="N02BE01", form="NOPE")
    assert parse_product(_write(tmp_path, xml), FORMS, ROUTES) is None


def test_absent_route_decodes_to_none(tmp_path: Path) -> None:
    xml = _product_xml(name="X", atc="C03CA01", form="TABLET")  # no route
    row = parse_product(_write(tmp_path, xml), FORMS, ROUTES)
    assert row is not None
    assert row["route"] is None


def test_load_lexicon_keeps_only_swedish_terms(tmp_path: Path) -> None:
    path = tmp_path / "form.xml"
    path.write_text(
        '<lx:lexicon xmlns:lx="urn:schemas-npl:lexicon:5">'
        "<lx:commonTerm><lx:mpaId>TABLET</lx:mpaId>"
        '<lx:term-name xml:lang="sv" v="Tablett"/>'
        '<lx:term-name xml:lang="en" v="Tablet"/>'
        "</lx:commonTerm></lx:lexicon>",
        encoding="utf-8",
    )
    assert load_lexicon(path) == {"TABLET": "Tablett"}


def test_parse_products_missing_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(IngestError):
        parse_products(tmp_path / "does-not-exist")
