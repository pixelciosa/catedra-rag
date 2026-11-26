from app.services import citations as c

CORPUS = c.Corpus([
    ("[Orwell_1984_Pag10_P1]", "El poder no es un medio, sino un fin en sí mismo. No se establece una dictadura para salvaguardar una revolución."),
    ("[Rifkin_ENTROPIA_Pag3]", "Nuestros antepasados debí an ser me- nos humanos de lo que somos ahora."),
])


def verdict(text):
    found = c.extract(text)
    assert len(found) == 1, found
    return c.check(found[0], CORPUS)["status"]


def test_exact_quote_with_correct_tag():
    assert verdict('"El poder no es un medio, sino un fin en sí mismo" [Orwell_1984_Pag10]') == "verified"


def test_pdf_artifacts_are_tolerated():
    assert verdict("«Nuestros antepasados debían ser menos humanos de lo que somos» [Rifkin_ENTROPIA_Pag3]") == "verified"


def test_invented_quote_is_not_found_even_with_real_tag():
    text = '“La máquina sueña con dominar el alma de los hombres libres” [Orwell_1984_Pag10]'
    assert verdict(text) == "quote_not_found"


def test_nonexistent_tag():
    assert verdict('"El poder no es un medio, sino un fin en sí mismo" [Orwell_1984_Pag999]') == "tag_unknown"


def test_tag_pointing_to_another_source():
    assert verdict('"El poder no es un medio, sino un fin en sí mismo" [Rifkin_ENTROPIA_Pag3]') == "tag_mismatch"


def test_altered_quote_is_rejected():
    assert verdict('"El poder no es un fin, sino apenas un medio para la libertad"') == "quote_not_found"


def test_removed_negation_is_rejected():
    assert verdict('"El poder es un medio, sino un fin en sí mismo"') == "quote_not_found"
    long_quote = ("El poder es un medio, sino un fin en sí mismo. No se establece "
                  "una dictadura para salvaguardar una revolución")
    assert verdict(f'"{long_quote}"') == "quote_not_found"


def test_footnote_number_and_single_typo_are_tolerated():
    corpus = c.Corpus([("[A_B_Pag1]", "No se establece una dictadura 14 para salvaguardar una revolucién popular.")])
    found = c.extract('"No se establece una dictadura para salvaguardar una revolución popular"')[0]
    assert c.check(found, corpus)["status"] == "verified_untagged"


def test_ellipsis_requires_every_segment():
    good = '"El poder no es un medio [...] No se establece una dictadura"'
    bad = '"El poder no es un medio [...] sino la forma suprema del amor al prójimo"'
    assert verdict(good) == "verified_untagged"
    assert verdict(bad) == "quote_not_found"


def test_short_quoted_terms_are_not_citations():
    assert c.extract('El concepto de "caja negra" y la "Neolengua".') == []


def test_standalone_tag_and_markdown_links():
    assert verdict("Orwell sostiene que el poder se justifica solo [Orwell_1984_Pag10].") == "tag_only"
    assert c.extract("Ver [mi_sitio](https://example.com)") == []


def test_italic_text_with_signature_is_checked_as_a_quote():
    assert verdict("*El poder no es un medio, sino un fin en sí mismo* [Orwell_1984_Pag10]") == "verified"
    assert verdict("*La máquina sueña con dominar el alma de los hombres* [Orwell_1984_Pag10]") == "quote_not_found"
    assert c.extract("Esto es *una pregunta retórica que no cita a nadie*.") == []
