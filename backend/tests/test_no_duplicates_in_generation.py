import asyncio

import pytest

from app.agents.lecturer import LecturerAgent, cut_at_foreign_block, used_quotes_listing
from app.harness.repair import repair_repeated_quotes
from app.services import citations

QUOTE = "El problema de lograr que la gente ame su servidumbre"
TAG = "[Huxley_Mundo_Pag10_P1]"
OTHER = "Todas las ventajas del cristianismo y del alcohol"
LESSON = f"""## I. INTRODUCCIÓN (Minutos 0 - 15)

"{QUOTE}" {TAG}.

## II. CIERRE (Minutos 15 - 90)

Traigo una evidencia textual:

> {QUOTE}. {TAG}

Final."""


def test_block_is_cut_where_the_model_starts_another_one():
    text = "## III. ANÁLISIS\n\nCuerpo.\n\n## III. ANÁLISIS\n\nMás.\n\n## V. CIERRE\n\nAdelantado."
    assert cut_at_foreign_block(text) == "## III. ANÁLISIS\n\nCuerpo.\n\n\nMás."


def test_lecturer_never_repeats_blocks_and_lists_used_quotes(monkeypatch):
    agent = LecturerAgent()
    prompts = []

    async def generate(prompt, context=None):
        if "SECCIÓN ESPECÍFICA" not in prompt:
            return "sin guion"
        prompts.append(prompt)
        header = prompt.split("SECCIÓN ESPECÍFICA A REDACTAR AHORA:\n")[1].split("\n")[0]
        return f'{header}\n\n"{QUOTE}" {TAG}.\n\n## VI. ADELANTADO (Minutos 85 - 90)\n\nNo debe quedar.'

    monkeypatch.setattr(agent, "generate_response", generate)
    lesson = asyncio.run(agent.draft_lesson(8, "Huxley", ["Soma"], "contexto"))
    headers = [line.split(".")[0] for line in lesson.splitlines() if line.startswith("## ")]
    assert headers == ["## I", "## II", "## III", "## IV", "## V"]
    assert "No debe quedar" not in lesson
    assert QUOTE not in prompts[0].split("CITAS YA USADAS")[1].split("SECCIÓN ESPECÍFICA")[0]
    assert QUOTE in prompts[1].split("CITAS YA USADAS")[1].split("SECCIÓN ESPECÍFICA")[0]


def test_repair_rewrites_the_quote_with_its_introduction():
    seen = []

    async def rewrite(prompt):
        seen.append(prompt)
        return f"Volvamos a la cita del comienzo:\n\n> {QUOTE}. {TAG}"

    repaired = asyncio.run(repair_repeated_quotes(LESSON, citations.citation_reuse_problems(LESSON), rewrite))
    assert "Traigo una evidencia textual" in seen[0].split("FRAGMENTO:")[1]
    assert "Traigo una evidencia textual" not in repaired
    assert citations.citation_reuse_problems(repaired) == []
    assert repaired.startswith(LESSON.split("Traigo")[0])
    assert "Final." in seen[0]  # el comentario que sigue a la cita en bloque también se corrige


def test_repair_keeps_the_text_when_the_model_fails_or_adds_headers():
    for answer in ("[ERROR timeout]", "## VI. OTRO BLOQUE", ""):
        async def rewrite(prompt, answer=answer):
            return answer

        repeats = citations.citation_reuse_problems(LESSON)
        assert asyncio.run(repair_repeated_quotes(LESSON, repeats, rewrite)) == LESSON


@pytest.mark.parametrize("problem, instruction", [
    ("unacknowledged", "vuelve sobre ella"), ("overused", "Quita la cita"), ("false_recall", "primera vez")])
def test_repair_asks_for_the_fix_that_each_problem_needs(problem, instruction):
    seen = []

    async def rewrite(prompt):
        seen.append(prompt)
        return ""

    found = citations.extract(LESSON)[1]
    found.problem = problem
    asyncio.run(repair_repeated_quotes(LESSON, [found], rewrite))
    assert instruction in seen[0]


def test_lecturer_marks_quotes_that_cannot_be_used_again():
    text = f'"{QUOTE}" {TAG}.\n\nComo ya citamos, "{QUOTE}" {TAG}.\n\n"{OTHER}" {TAG}.'
    listing = used_quotes_listing(text).splitlines()
    assert listing == [f"- {QUOTE} (usada 2 veces: no la uses más)", f"- {OTHER} (usada 1 vez)"]


def test_book_title_without_signature_is_not_a_repeated_citation():
    text = 'Lean "Sobre la voluntad en la naturaleza".\n\nAbran "Sobre la voluntad en la naturaleza".'
    assert citations.citation_reuse_problems(text) == []
