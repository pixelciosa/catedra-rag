import asyncio

import pytest

from app.config import settings
from app.harness.auditor import CitationAuditor
from app.harness.repair import repair_paragraphs
from app.services.citations import Corpus

CORPUS = Corpus([
    ("[Orwell_1984_Pag10]", "El poder no es un medio, sino un fin en sí mismo."),
    ("[Huxley_Mundo_Pag5]", "Todo el mundo pertenece a todo el mundo, repetían las voces."),
])


@pytest.fixture(autouse=True)
def one_citation_is_enough(monkeypatch):
    monkeypatch.setattr(settings, "MIN_VERIFIED_CITATIONS", 1)


def repair(text, answer):
    prompts = []

    async def rewrite(prompt):
        prompts.append(prompt)
        return answer

    _, results, _ = CitationAuditor.audit_lesson_citations(text, corpus=CORPUS)
    return asyncio.run(repair_paragraphs(text, results, rewrite)), prompts


def test_only_the_failing_paragraph_is_rewritten():
    text = ('## I\n\n"El poder no es un medio, sino un fin en sí mismo" [Orwell_1984_Pag10]\n\n'
            '“La máquina sueña con dominar el alma de los hombres libres” [Orwell_1984_Pag10]')
    fixed, prompts = repair(text, "Cabe pensar que la máquina no sueña.")
    assert len(prompts) == 1
    assert fixed.split("\n\n")[:2] == text.split("\n\n")[:2]
    assert fixed.endswith("Cabe pensar que la máquina no sueña.")


def test_wrong_signature_is_fixed_without_calling_the_model():
    text = '"El poder no es un medio, sino un fin en sí mismo" [Huxley_Mundo_Pag5]'
    fixed, prompts = repair(text, "no debería usarse")
    assert prompts == []
    assert fixed.endswith("[Orwell_1984_Pag10]")
    assert CitationAuditor.audit_lesson_citations(fixed, corpus=CORPUS)[0]


def test_model_error_keeps_the_original_text():
    text = '“La máquina sueña con dominar el alma de los hombres libres” [Orwell_1984_Pag10]'
    fixed, _ = repair(text, "[ERROR en Agente X]: timeout")
    assert fixed == text
