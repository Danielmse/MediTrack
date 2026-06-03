from mediatrack_api.catalog.embed_medications import clinical_excerpt, compose_text


def test_clinical_excerpt_anchors_at_indication_dropping_boilerplate() -> None:
    text = (
        "PRODUKTRESUMÉ\n1. LÄKEMEDLETS NAMN\nFoo\n2. SAMMANSÄTTNING\nstuff\n"
        "4.1 Terapeutiska indikationer\nBehandling av migrän."
    )
    out = clinical_excerpt(text)
    assert out.lower().startswith("terapeutiska indikationer")
    assert "Behandling av migrän" in out
    assert "LÄKEMEDLETS NAMN" not in out  # the header boilerplate is dropped


def test_clinical_excerpt_handles_english_anchor() -> None:
    text = (
        "SUMMARY OF PRODUCT CHARACTERISTICS\n1. NAME\nFoo\n"
        "4.1 Therapeutic indications\nTreatment of migraine."
    )
    out = clinical_excerpt(text)
    assert out.lower().startswith("therapeutic indications")
    assert "Treatment of migraine" in out


def test_clinical_excerpt_is_empty_without_an_anchor() -> None:
    # No indication header → no excerpt (caller falls back to identity + substance).
    assert clinical_excerpt("just some text with no section header") == ""


def test_compose_text_includes_identity_substance_and_clinical() -> None:
    text = compose_text(
        "Alvedon", "N02BE01", "Tablett", "500 mg", "Oral användning", "Paracetamol",
        ["4.1 Terapeutiska indikationer\nTillfällig feber och värk."],
    )
    assert "Alvedon" in text
    assert "substans: Paracetamol" in text
    assert "ATC: N02BE01" in text
    assert "Tablett" in text and "500 mg" in text and "Oral användning" in text
    assert "Tillfällig feber" in text


def test_compose_text_adds_an_excerpt_per_linked_document() -> None:
    # A product can link several SmPCs; each contributes its own ≤max_chars indication excerpt.
    doc_a = "Terapeutiska indikationer: feber. " + "A" * 5000
    doc_b = "Therapeutic indications: pain. " + "B" * 5000
    text = compose_text("X", "N02", "Tablett", None, None, None, [doc_a, doc_b], max_chars=40)
    clinical_lines = text.split("\n")[1:]
    assert len(clinical_lines) == 2  # one excerpt per document
    assert all(len(line) <= 40 for line in clinical_lines)
    assert "feber" in text and "pain" in text


def test_compose_text_skips_documents_without_an_anchor() -> None:
    # Two docs, only one has an indication header → only that one is embedded.
    anchored = "4.1 Terapeutiska indikationer\nBehandling av feber."
    boilerplate = "1. LÄKEMEDLETS NAMN\nFoo 500 mg\n6.1 Hjälpämnen\nlaktos"
    text = compose_text("X", "N02", "Tablett", None, None, None, [boilerplate, anchored])
    assert "Behandling av feber" in text
    assert "Hjälpämnen" not in text  # the unanchored doc contributes nothing


def test_compose_text_omits_missing_optionals() -> None:
    text = compose_text("X", "C03CA01", "Tablett", None, None, None, None)
    assert text == "X · ATC: C03CA01 · Tablett"
