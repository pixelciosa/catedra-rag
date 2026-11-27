import pytest

from app.harness.linter import MarkdownLinter
from app.services import citations

QUOTE = "El problema de lograr que la gente ame su servidumbre"
TAG = "[Huxley_Mundo_Pag10_P1]"
FIRST = f'El prólogo lo dice: "{QUOTE}" {TAG}.'


def repeats(second):
    return citations.citation_reuse_problems(f"{FIRST}\n\nOtra idea.\n\n{second}")


def test_quote_used_once_is_fine():
    assert citations.citation_reuse_problems(FIRST) == []


@pytest.mark.parametrize("second", [
    f'Traigo una evidencia textual: "{QUOTE}" {TAG}.',
    f'El autor describe el objetivo: «lograr que la gente ame su servidumbre» {TAG}.',
    f'El autor escribe con claridad:\n\n> {QUOTE}. {TAG}',
    f'Recuerden que la virtud exige esfuerzo: "{QUOTE}".',
])
def test_unacknowledged_repetition_is_reported(second):
    assert len(repeats(second)) == 1


@pytest.mark.parametrize("second", [
    f'Como ya citamos al comienzo, "{QUOTE}" {TAG}.',
    f'Volvamos a la cita del prólogo: "{QUOTE}" {TAG}.',
    f'En el texto que hemos estudiado, recuerden este pasaje: «{QUOTE}» {TAG}.',
    f'Retomemos aquellas palabras de Huxley.\n\n> {QUOTE}. {TAG}',
    f'"{QUOTE}" {TAG}, una frase que ya leímos antes.',
])
def test_acknowledged_repetition_is_allowed(second):
    assert repeats(second) == []


def test_blockquote_with_signature_is_a_literal_quote():
    for text in (f"> {QUOTE}. {TAG}", f"> {QUOTE}.\n> {TAG}"):
        found = citations.extract(text)
        assert len(found) == 1
        assert found[0].quote.startswith(QUOTE)
        assert found[0].tag == TAG.strip("[]")


def test_quoted_blockquote_is_counted_once():
    assert len(citations.extract(f'> "{QUOTE}" {TAG}')) == 1


def test_linter_reports_the_line():
    text = ("## I. INTRODUCCIÓN (Minutos 0 - 15)\n\n" + FIRST + "\n\n"
            "## II. DEBATE (Minutos 15 - 80)\n\n" + FIRST + "\n\n## III. CIERRE (Minutos 80 - 90)")
    violations = MarkdownLinter.validate(text)[1]
    assert [(v["code"], v["line"]) for v in violations] == [("ERR_REPEATED_CITATION", 7)]


def kinds(text):
    return [c.problem for c in citations.citation_reuse_problems(text)]


def test_third_use_is_rejected_even_if_acknowledged():
    text = (f'{FIRST}\n\nComo ya citamos, "{QUOTE}" {TAG}.\n\n'
            f'Volvamos a la cita del prólogo: "{QUOTE}" {TAG}.')
    assert kinds(text) == ["overused"]


@pytest.mark.parametrize("first", [
    f'En uno de los fragmentos que hemos estudiado se lee: "{QUOTE}" {TAG}.',
    f'Como ya citamos, "{QUOTE}" {TAG}.',
    f'Volvamos a esta cita:\n\n> {QUOTE}. {TAG}',
])
def test_first_use_cannot_be_presented_as_already_seen(first):
    assert kinds(first) == ["false_recall"]


@pytest.mark.parametrize("first", [
    f'Volvamos al texto de Huxley: "{QUOTE}" {TAG}.',
    f'Como vimos, la libertad cuesta. El prólogo lo dice: "{QUOTE}" {TAG}.',
    f'Recordemos las palabras del prólogo: "{QUOTE}" {TAG}.',
])
def test_first_use_may_refer_to_the_book_or_to_earlier_ideas(first):
    assert kinds(first) == []


def test_comment_after_a_block_quote_counts():
    first = f"Permítanme introducir un fragmento:\n\n> {QUOTE}. {TAG}\n\nVuelvo sobre esta cita para pensarla."
    assert kinds(first) == ["false_recall"]
    assert kinds(first.replace(f"> {QUOTE}. {TAG}", f'> "{QUOTE}" {TAG}')) == ["false_recall"]
    assert kinds(first.replace(f"> {QUOTE}. {TAG}", f'"{QUOTE}" {TAG}')) == ["false_recall"]
    second = f"{FIRST}\n\nAtiendan:\n\n> {QUOTE}. {TAG}\n\nVuelvo sobre esta cita para pensarla."
    assert kinds(second) == []


def test_linter_has_a_code_for_each_problem():
    text = (f'## I. INTRODUCCIÓN (Minutos 0 - 15)\n\nComo ya citamos, "{QUOTE}" {TAG}.\n\n'
            f'## II. DEBATE (Minutos 15 - 80)\n\nOtra: "{QUOTE}" {TAG}.\n\n'
            f'## III. CIERRE (Minutos 80 - 90)\n\nComo ya citamos, "{QUOTE}" {TAG}.')
    assert [v["code"] for v in MarkdownLinter.validate(text)[1]] == [
        "ERR_FALSE_RECALL", "ERR_REPEATED_CITATION", "ERR_CITATION_OVERUSED"]


def test_returning_straight_to_the_quote_counts_as_acknowledgement():
    assert kinds(f'{FIRST}\n\nVuelvo sobre "{QUOTE}" {TAG} para mostrar otra cosa.') == []
    assert kinds(f'Vuelvo sobre "{QUOTE}" {TAG} para mostrar otra cosa.') == ["false_recall"]
