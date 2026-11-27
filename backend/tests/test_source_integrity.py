import asyncio

from app.harness.auditor import CitationAuditor
from app.harness.repair import repair_paragraphs
from app.services import citations

SOURCE = ("Y si alguna vez ocurriera algo desagradable, siempre hay el soma, que puede ofrecernos unas "
          "vacaciones de la realidad. Y siempre hay el soma para calmar nuestra ira, para reconciliarnos "
          "con nuestros enemigos, para hacernos pacientes y sufridos. En el pasado, tales cosas solo podían "
          "conseguirse haciendo un gran esfuerzo y al cabo de muchos años de duro entrenamiento moral. En el")
TAG = "[Huxley_Mundo_Pag154]"
CORPUS = citations.Corpus([(TAG, "Atiendan bien: " + SOURCE)])
SENTENCE = "Y siempre hay el soma para calmar nuestra ira, para reconciliarnos con nuestros enemigos, para hacernos pacientes y sufridos."


def checks(text):
    _, results, _ = CitationAuditor.audit_lesson_citations(text, corpus=CORPUS)
    return sorted(r["check"] for r in results if r["status"] == "FAIL")


def test_pasted_source_without_quotes_is_rejected():
    pasted = f"El diagnóstico es este:\n\n{SOURCE[:300]}."
    assert checks(pasted) == ["unquoted_source"]


def test_a_complete_quoted_sentence_passes():
    assert checks(f'Mond lo dice: "{SENTENCE}" {TAG}.') == []
    assert checks(f'Mond lo dice: «{SENTENCE.rstrip(".")}» {TAG}.') == []
    assert checks(f'> {SENTENCE} {TAG}') == []


def test_own_prose_with_short_borrowed_phrases_passes():
    assert checks("La frase es clara: siempre hay el soma para calmar nuestra ira, y nadie protesta.") == []


def test_truncated_quotes_are_rejected_unless_marked_with_ellipsis():
    cut_end = "Y siempre hay el soma para calmar nuestra ira, para reconciliarnos con nuestros"
    cut_start = "para calmar nuestra ira, para reconciliarnos con nuestros enemigos, para hacernos pacientes y sufridos."
    assert checks(f'"{cut_end}" {TAG}') == ["quote_truncated"]
    assert checks(f'"{cut_start}" {TAG}') == ["quote_truncated"]
    assert checks(f'"{cut_end} [...]" {TAG}') == []
    assert checks(f'"[...] {cut_start}" {TAG}') == []


def test_quotes_over_sixty_words_are_rejected():
    long = SOURCE.rsplit(" En el", 1)[0]
    assert len(long.split()) == citations.MAX_QUOTE_WORDS
    assert checks(f'"{long}" {TAG}') == []
    long = f"Atiendan bien: {long}"
    assert checks(f'"{long}" {TAG}') == ["quote_too_long"]


def test_paragraph_left_unfinished():
    assert checks("El soma no cura ni transforma a nadie, y por eso mismo conviene pensar en el") == ["truncated_paragraph"]
    for fine in ("**Curso:** Introducción a la Filosofía y Pensamiento Crítico para la Inteligencia Artificial",
                 "* un elemento de lista que no lleva punto final porque es un elemento de lista sin más",
                 "(Dibujo en la pizarra un hombre ciego y fuerte cargando a un hombre cojo y vidente)",
                 "Atiendan a lo que dice el Interventor cuando el Salvaje le pide explicaciones sobre todo esto:"):
        assert checks(fine) == []


def test_integrity_failures_are_repaired_paragraph_by_paragraph():
    text = f"Intro correcta.\n\n{SOURCE[:300]}.\n\nFinal."
    _, results, _ = CitationAuditor.audit_lesson_citations(text, corpus=CORPUS)

    async def rewrite(prompt):
        assert "sin comillas" in prompt and "60 palabras" in prompt
        return "Idea propia."

    assert asyncio.run(repair_paragraphs(text, results, rewrite)) == "Intro correcta.\n\nIdea propia.\n\nFinal."


def test_a_whole_signed_sentence_gets_its_quote_marks_back():
    pasted = f"Atiendan.\n\n{SENTENCE} {TAG}"
    fixed = citations.restore_signed_quotes(pasted, lambda: CORPUS)
    assert fixed == f'Atiendan.\n\n"{SENTENCE}" {TAG}'
    assert checks(fixed) == []


def test_cut_unsigned_or_foreign_paragraphs_are_left_for_review():
    cut = f"{SENTENCE.split(', ', 1)[1]} {TAG}"
    for text in (cut, SENTENCE, f"Es mi propia idea sobre el soma y la ira que nadie escribió antes en ningún libro. {TAG}"):
        assert citations.restore_signed_quotes(text, lambda: CORPUS) == text


def test_the_corpus_is_only_loaded_when_there_is_a_candidate():
    def fail():
        raise AssertionError("no hacía falta")

    assert citations.restore_signed_quotes("Prosa propia sin firmas.", fail) == "Prosa propia sin firmas."


def test_a_signed_sentence_missing_its_opening_words_is_completed_from_the_source():
    corpus = citations.Corpus([(TAG, "Otra frase previa. En mi doctrina, lo eterno e indestructible en el hombre, lo que "
                                     "forma en él el principio de vida, no es el alma, sino la voluntad. Y sigue.")])
    body = ("Lo eterno e indestructible en el hombre, lo que forma en él el principio de vida, "
            "no es el alma, sino la voluntad.")
    assert citations.restore_signed_quotes(f"{body} {TAG}", lambda: corpus) == f'"En mi doctrina, l{body[1:]}" {TAG}'
