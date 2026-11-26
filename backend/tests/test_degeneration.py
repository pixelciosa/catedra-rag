import asyncio

from app.agents.lecturer import LecturerAgent
from app.harness.linter import MarkdownLinter
from app.services.degeneration import degenerate_share

PROSE = ("La filosofía es un modo de vida y no solo una teoría que se aprende en el aula, "
         "porque el examen de la vida exige que cada uno se pregunte por lo que hace. ") * 8
SALAD = ("subir bajar entrar salir abrir cerrar encender apagar iniciar terminar comenzar "
         "finalizar continuar pausar detener esperar apresurar ralentizar acelerar frenar ") * 12


def test_prose_is_clean_and_word_salad_is_not():
    assert degenerate_share(PROSE) == 0.0
    assert degenerate_share(SALAD) == 1.0


def test_linter_rejects_degenerate_lessons():
    lesson = f"# TEMA\n\n## I. INTRODUCCIÓN (Minutos 0 - 15)\n{PROSE}\n{SALAD}\n\n## II. DEBATE (Minutos 15 - 80)\n\n## III. CIERRE (Minutos 80 - 90)\n"
    ok, violations = MarkdownLinter.validate(lesson)
    assert not ok
    assert [v["code"] for v in violations] == ["ERR_DEGENERATE_TEXT"]


def test_lecturer_retries_a_degenerate_block(monkeypatch):
    agent = LecturerAgent()
    answers = iter([SALAD, PROSE])

    async def generate(prompt, context=None):
        return next(answers, PROSE)

    monkeypatch.setattr(agent, "generate_response", generate)
    lesson = asyncio.run(agent.draft_lesson(1, "Tema", ["a"], "contexto"))
    assert degenerate_share(lesson) == 0.0
