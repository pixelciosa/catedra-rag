import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.harness.auditor import CitationAuditor
from app.harness.engine import harness_engine
from app.main import app
from app.services.citations import Corpus

client = TestClient(app)

QUOTE = '"El poder no es un medio, sino un fin en sí mismo" [Orwell_1984_Pag10]'


def lesson(body):
    return f"""# TEMA 7

## I. INTRODUCCIÓN (Minutos 0 - 15)
{body}

## II. DEBATE Y CASOS PRÁCTICOS (Minutos 70 - 80)
Debate.

## III. CIERRE Y SÍNTESIS (Minutos 80 - 90)
Cierre.
"""


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "BASE_DIR", tmp_path)
    monkeypatch.setattr(settings, "PUBLISHED_DIR", tmp_path)
    monkeypatch.setattr(settings, "MIN_VERIFIED_CITATIONS", 1)
    corpus = Corpus([("[Orwell_1984_Pag10]", "El poder no es un medio, sino un fin en sí mismo.")])
    monkeypatch.setattr(CitationAuditor, "load_corpus", classmethod(lambda cls: corpus))

    async def judge(prompt):
        return '{"respaldada": false, "motivo": "no lo dice"}'

    monkeypatch.setattr(harness_engine.judge, "generate_response", judge)
    return tmp_path


def publish(content, **extra):
    body = {"theme_number": 7, "theme_slug": "vigilancia", "content": content, **extra}
    return client.post("/api/lessons/publish", json=body)


def test_valid_lesson_is_published(sandbox):
    res = publish(lesson(QUOTE))
    assert res.status_code == 200, res.text
    assert (sandbox / res.json()["filename"]).exists()


@pytest.mark.parametrize("content", [
    "texto sin formato ni citas",
    lesson("Sin ninguna cita."),
    lesson('"Una cita inventada que no figura en ninguna fuente" [Orwell_1984_Pag10]'),
    lesson(f"{QUOTE}\n\nOrwell defiende la bondad del poder [Orwell_1984_Pag10]."),
])
def test_invalid_lesson_is_rejected_and_not_written(sandbox, content):
    res = publish(content)
    assert res.status_code == 422
    assert "fact_summary" in res.json()["detail"]
    assert list(sandbox.glob("*.md")) == []


@pytest.mark.parametrize("extra", [{"theme_slug": "../../x"}, {"version": "../v1"}])
def test_path_traversal_in_file_name_is_rejected(sandbox, extra):
    assert publish(lesson(QUOTE), **extra).status_code == 422
    assert list(sandbox.glob("*.md")) == []
