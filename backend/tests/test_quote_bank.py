from app.services import citations, quote_bank
from app.services.degeneration import degenerate_share


def fragment(text, tag="[Huxley_Mundo_Pag1]", author="Aldous Huxley"):
    return {"text": text, "signature": tag, "metadata": {"author": author, "title": "Un mundo feliz"}}


TEXT = ("cortada desde antes y sigue hasta aquí. El soma es la droga que calma toda ira en el Estado Mundial. "
        "Breve frase. —Todos los hombres son físico-químicamente iguales —dijo Henry sentenciosamente a Lenina. "
        'Dijo que la palabra "felicidad" ya no significaba nada para los habitantes de aquella ciudad. '
        + "Esta frase es demasiado larga " + "porque repite palabras " * 20 + "sin fin. "
        "Y el resto queda cortado a mitad de la")


def test_only_complete_short_sentences_without_inner_quotes():
    quotes = [q.text for q in quote_bank.build([fragment(TEXT)])]
    assert quotes == [
        "El soma es la droga que calma toda ira en el Estado Mundial.",
        "Todos los hombres son físico-químicamente iguales —dijo Henry sentenciosamente a Lenina.",
    ]


def test_every_banked_quote_passes_the_auditor():
    corpus = citations.Corpus([("[Huxley_Mundo_Pag1]", TEXT)])
    for q in quote_bank.build([fragment(TEXT)]):
        assert citations.integrity_problems(f'"{q.text}" {q.signature}', corpus) == []


def test_no_duplicates_across_overlapping_fragments_and_a_limit():
    sentence = "El soma es la droga que calma toda ira en el Estado Mundial."
    found = quote_bank.build([fragment(sentence), fragment(sentence, "[Huxley_Mundo_Pag2]")])
    assert [q.key for q in found] == ["C1"]
    names = [a + b for a in "abcdefgh" for b in "abcdefgh"]
    many = [fragment(f"El caso de {n} muestra que la droga calma toda la ira de la casta.") for n in names]
    assert len(quote_bank.build(many, limit=10)) == 10


def test_pdf_hyphenation_is_removed():
    text = "El concep- to de igualdad ya no existe para los miembros del Partido."
    assert quote_bank.build([fragment(text)])[0].text.startswith("El concepto de igualdad")


def test_swapped_metadata_is_corrected_by_the_work_sheet():
    swapped = {"text": "La cámara de video controla hoy los nervios de toda la humanidad.", "signature": "[X_Salbuchi_Pag1]",
               "metadata": {"author": "Bienvenidos a la Jungla", "title": "Salbuchi"}}
    assert quote_bank.build([swapped])[0].author == "Adrián Salbuchi"


def test_listing_names_author_and_work():
    line = quote_bank.listing(quote_bank.build([fragment(TEXT)])[:1])
    assert line == ('C1 — de Aldous Huxley, Un mundo feliz:\n'
                    '"El soma es la droga que calma toda ira en el Estado Mundial." [Huxley_Mundo_Pag1]')


def test_quote_marks_are_restored_around_banked_sentences():
    bank = quote_bank.build([fragment(TEXT)])
    first, sig = bank[0].text, bank[0].signature
    expected = f'"{first}" {sig}'
    assert quote_bank.restore_quote_marks(f"Antes.\n\n{first} {sig}", bank) == f"Antes.\n\n{expected}"
    assert quote_bank.restore_quote_marks(f"Lo dice así: {first}", bank) == f"Lo dice así: {expected}"
    for untouched in (expected, f"«{first}» {sig}", f'"Atiendan: {first} Nada más." {sig}', "Prosa propia."):
        assert quote_bank.restore_quote_marks(untouched, bank) == untouched
