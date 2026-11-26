import asyncio

import pytest

from app.config import settings
from app.harness.auditor import CitationAuditor
from app.services.citations import Corpus

CORPUS = Corpus([
    ("[Orwell_1984_Pag10]", "El poder no es un medio, sino un fin en sí mismo. No se establece una dictadura para salvaguardar una revolución."),
    ("[Huxley_Mundo_Pag5]", "Todo el mundo pertenece a todo el mundo, repetían las voces durante el sueño."),
])
GOOD = '"El poder no es un medio, sino un fin en sí mismo" [Orwell_1984_Pag10]'


@pytest.fixture(autouse=True)
def one_citation_is_enough(monkeypatch):
    monkeypatch.setattr(settings, "MIN_VERIFIED_CITATIONS", 1)


def audit(text):
    return CitationAuditor.audit_lesson_citations(text, corpus=CORPUS)


def test_verified_quote_passes():
    ok, results, _ = audit(GOOD)
    assert ok and results[0]["status"] == "PASS"
    assert results[0]["suggested_signature"] == "[Orwell_1984_Pag10]"


@pytest.mark.parametrize("bad", [
    '"La máquina sueña con dominar el alma de los hombres libres" [Orwell_1984_Pag10]',  # inventada con firma real
    '"El poder no es un medio, sino un fin en sí mismo" [Orwell_1984_Pag999]',           # firma inexistente
    '"El poder no es un medio, sino un fin en sí mismo" [Huxley_Mundo_Pag5]',            # firma de otra fuente
    'Como dijo Heidegger, “la técnica nunca es algo meramente neutral para el hombre”',  # autor fuera de lista
    'Una idea cualquiera [Fuente_Inventada_Pag1].',                                      # etiqueta suelta falsa
])
def test_unsupported_citations_fail_even_next_to_a_good_one(bad):
    ok, results, _ = audit(f"{GOOD}\n\n{bad}")
    assert not ok
    assert [r["status"] for r in results] == ["PASS", "FAIL"]


def test_lesson_without_citations_does_not_pass():
    ok, results, summary = audit("Una clase entera sin una sola fuente.")
    assert not ok and results == [] and "0" in summary


def test_paraphrase_is_pending_until_reviewed():
    ok, results, _ = audit(f"{GOOD}\n\nOrwell sostiene que el poder se busca por sí mismo [Orwell_1984_Pag10].")
    assert ok
    assert results[1]["status"] == "REVIEW"
    assert "sostiene que el poder" in results[1]["claim"]


@pytest.mark.parametrize("answer,expected", [
    ('{"respaldada": true, "motivo": "ok"}', "PASS"),
    ('```json\n{"respaldada": false, "motivo": "no lo dice"}\n```', "FAIL"),
    ("no sé", "FAIL"),
    ("[ERROR en Agente]: timeout", "FAIL"),
])
def test_paraphrase_review_uses_the_judge_and_fails_closed(answer, expected):
    seen = []

    async def judge(prompt):
        seen.append(prompt)
        return answer

    text = f"{GOOD}\n\nOrwell sostiene que el poder se busca por sí mismo [Orwell_1984_Pag10]."
    ok, results, _ = asyncio.run(CitationAuditor.audit_with_paraphrases(text, judge, corpus=CORPUS))
    assert results[1]["status"] == expected
    assert ok is (expected == "PASS")
    assert "no es un medio" in seen[0]  # el juez recibe el texto de la página citada


def test_pending_paraphrases_count_toward_the_minimum_until_reviewed(monkeypatch):
    monkeypatch.setattr(settings, "MIN_VERIFIED_CITATIONS", 2)
    ok, results, _ = audit(f"{GOOD}\n\nEl poder se busca por sí mismo [Orwell_1984_Pag10].")
    assert ok and [r["status"] for r in results] == ["PASS", "REVIEW"]


def test_claim_is_the_whole_sentence_around_the_signature():
    text = ("Otra idea. El poder [Orwell_1984_Pag10] se busca como un fin [Huxley_Mundo_Pag5]. "
            "Algo distinto.")
    _, results, _ = audit(text)
    assert [r["claim"] for r in results] == ["El poder se busca como un fin."] * 2


@pytest.mark.parametrize("answer,expected", [
    ('{"respaldada": true, "motivo": El fragmento lo dice.}', True),      # JSON mal formado, visto en producción
    ('{"respaldada": false, "motivo": "dice "lo contrario""}', False),
    ('{"motivo": "respaldada: true"}', False),
])
def test_judge_verdict_survives_malformed_json(answer, expected):
    assert CitationAuditor._parse_judgement(answer)[0] is expected
