import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import pytest

from mediatrack_api.ingest import (
    IngestError,
    load_lexicon,
    parse_packages,
    parse_product,
    parse_register,
)

FORMS = {"TABLET": "Tablett"}
ROUTES = {"ORAL": "Oral användning"}


def _product_xml(
    nplid: str = "00000000000001",
    name: str | None = None,
    atc: str | None = None,
    form: str | None = None,
    route: str | None = None,
    strength: str | None = None,
    packages: tuple[tuple[str, str, str | None], ...] = (),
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
    for nplpackid, pack_text, withdrawal_date in packages:
        drawn = (
            f"<mpa:pack-withdrawaldate>{withdrawal_date}</mpa:pack-withdrawaldate>"
            if withdrawal_date
            else ""
        )
        parts.append(
            f"<npl:package><mpa:nplpackid>{nplpackid}</mpa:nplpackid>"
            f"<mpa:pack-text><mpa:v>{pack_text}</mpa:v></mpa:pack-text>{drawn}</npl:package>"
        )
    return (
        '<npl:medicinalproduct xmlns:npl="urn:schemas-npl:instance:12"'
        f' xmlns:mpa="urn:schemas-npl:mpa:12">{"".join(parts)}</npl:medicinalproduct>'
    )


def test_parse_product_decodes_form_and_route() -> None:
    root = ET.fromstring(
        _product_xml(name="Alvedon", atc="N02BE01", form="TABLET", route="ORAL", strength="500 mg")
    )
    assert parse_product(root, FORMS, ROUTES) == {
        "nplid": "00000000000001",
        "name": "Alvedon",
        "atc": "N02BE01",
        "form": "TABLET",
        "form_name": "Tablett",
        "strength": "500 mg",
        "route": "Oral användning",
    }


def test_product_missing_required_field_is_skipped() -> None:
    root = ET.fromstring(_product_xml(name="Nameless"))  # no atc, no form
    assert parse_product(root, FORMS, ROUTES) is None


def test_unknown_form_code_is_skipped() -> None:
    root = ET.fromstring(_product_xml(name="X", atc="N02BE01", form="NOPE"))
    assert parse_product(root, FORMS, ROUTES) is None


def test_absent_route_decodes_to_none() -> None:
    root = ET.fromstring(_product_xml(name="X", atc="C03CA01", form="TABLET"))  # no route
    row = parse_product(root, FORMS, ROUTES)
    assert row is not None
    assert row["route"] is None


def test_parse_packages_extracts_rows_and_withdrawal_date() -> None:
    root = ET.fromstring(
        _product_xml(
            packages=(
                ("00000000000010", "Blister, 20 tabletter", None),
                ("00000000000020", "Burk, 100 tabletter", "2025-12-02"),
            )
        )
    )
    assert parse_packages(root) == [
        {
            "nplpackid": "00000000000010",
            "nplid": "00000000000001",
            "pack_text": "Blister, 20 tabletter",
            "withdrawal_date": None,
        },
        {
            "nplpackid": "00000000000020",
            "nplid": "00000000000001",
            "pack_text": "Burk, 100 tabletter",
            "withdrawal_date": date(2025, 12, 2),
        },
    ]


def test_parse_packages_skips_package_without_id() -> None:
    root = ET.fromstring(
        '<npl:medicinalproduct xmlns:npl="urn:schemas-npl:instance:12"'
        ' xmlns:mpa="urn:schemas-npl:mpa:12">'
        "<mpa:nplid>00000000000001</mpa:nplid>"
        "<npl:package><mpa:pack-text><mpa:v>No id</mpa:v></mpa:pack-text></npl:package>"
        "</npl:medicinalproduct>"
    )
    assert parse_packages(root) == []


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


def test_parse_register_missing_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(IngestError):
        parse_register(tmp_path / "does-not-exist")
