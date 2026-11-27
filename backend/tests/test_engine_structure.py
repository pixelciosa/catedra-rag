import asyncio

import pytest

from app.config import settings
from app.harness.auditor import CitationAuditor
from app.harness.engine import HarnessEngine
from app.services import metadata

QUOTE = '"El problema de lograr que la gente ame su servidumbre" [Huxley_Mundo_Pag10_P1]'
FILLER = "La libertad exige un esfuerzo que ninguna máquina puede hacer por nosotros. " * 10


def lesson(second, numeral="II"):
    return (f"## I. INTRODUCCIÓN (Minutos 0 - 15)\n\n{QUOTE}\n\n{FILLER}\n\n"
            f"## {numeral}. DEBATE (Minutos 15 - 80)\n\n{second}\n\n## III. CIERRE (Minutos 80 - 90)\n\nFin.")


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DRAFTS_DIR", tmp_path)
    monkeypatch.setattr(settings, "LOGS_DIR", tmp_path)
    monkeypatch.setattr(metadata, "save_topic_metadata", lambda *a: None)
    engine = HarnessEngine()
    monkeypatch.setattr(engine.knowledge_mgr, "retrieve_fragments", lambda *a, **k: [])
    engine.audits = []

    async def audit(text, judge, corpus=None):
        engine.audits.append(text)
        return True, [], "ok"

    monkeypatch.setattr(CitationAuditor, "audit_with_paraphrases", audit)

    async def editor_must_not_run(*args):
        raise AssertionError("el Editor reescribiría la lección entera")

    monkeypatch.setattr(engine.editor, "fix_format_violations", editor_must_not_run)
    return engine


def run(engine, monkeypatch, draft, rewritten="Idea expuesta sin cita."):
    async def draft_lesson(**kwargs):
        return draft

    async def rewrite_paragraph(prompt, context):
        return rewritten

    monkeypatch.setattr(engine.lecturer, "draft_lesson", draft_lesson)
    monkeypatch.setattr(engine.fact_checker, "rewrite_paragraph", rewrite_paragraph)
    return asyncio.run(engine.execute_lesson_lifecycle(8, "Huxley", ["Soma"]))


def test_repeated_quote_is_repaired_and_audited_again(engine, monkeypatch):
    result = run(engine, monkeypatch, lesson(QUOTE))
    assert result["content"].count(QUOTE) == 1
    assert result["format_certified"] is True
    assert engine.audits[-1] == result["content"]


def test_unrepaired_repetition_is_not_certified(engine, monkeypatch):
    result = run(engine, monkeypatch, lesson(QUOTE), rewritten=QUOTE)
    assert result["format_certified"] is False
    assert "ERR_REPEATED_CITATION" in result["violations_summary"]


def test_repairs_are_offered_the_quote_bank(engine, monkeypatch):
    contexts = []

    async def draft_lesson(**kwargs):
        return lesson(QUOTE)

    async def rewrite_paragraph(prompt, context):
        contexts.append(context)
        return "Idea expuesta sin cita."

    monkeypatch.setattr(engine.lecturer, "draft_lesson", draft_lesson)
    monkeypatch.setattr(engine.fact_checker, "rewrite_paragraph", rewrite_paragraph)
    asyncio.run(engine.execute_lesson_lifecycle(8, "Huxley", ["Soma"]))
    assert "CITAS DISPONIBLES" in contexts[0]


def test_broken_structure_is_not_certified_nor_rewritten(engine, monkeypatch):
    result = run(engine, monkeypatch, lesson("Texto.", numeral="I"))
    assert result["format_certified"] is False
    assert "ERR_DUPLICATE_BLOCK" in result["violations_summary"]
