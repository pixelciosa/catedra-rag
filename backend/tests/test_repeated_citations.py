import pytest

from app.harness.linter import MarkdownLinter
from app.services import citations

QUOTE = "El problema de lograr que la gente ame su servidumbre"
TAG = "[Huxley_Mundo_Pag10_P1]"
FIRST = f'El prólogo lo dice: "{QUOTE}" {TAG}.'


def repeats(second):
    return citations.unacknowledged_repeats(f"{FIRST}\n\nOtra idea.\n\n{second}")


def test_quote_used_once_is_fine():
    assert citations.unacknowledged_repeats(FIRST) == []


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
