import asyncio
from types import SimpleNamespace

import pytest

from app.agents.base import BaseAgent
from app.config import settings
from app.services import telemetry


def fake_client(content, finish_reason="stop", seen=None):
    async def create(**kwargs):
        if seen is not None:
            seen.update(kwargs)
        usage = SimpleNamespace(prompt_tokens=100, completion_tokens=50, completion_tokens_details=None)
        choice = SimpleNamespace(finish_reason=finish_reason, message=SimpleNamespace(content=content))
        return SimpleNamespace(usage=usage, choices=[choice])
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


@pytest.fixture(autouse=True)
def isolated_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "LOGS_DIR", tmp_path)


def run(agent, monkeypatch, client):
    monkeypatch.setattr(agent, "get_client", lambda: client)
    with telemetry.collect_calls() as calls:
        text = asyncio.run(agent.generate_response("hola"))
    return text, calls


@pytest.mark.parametrize("model", ["vendor/otro-modelo", "vendor/modelo-nano-8b"])
def test_model_comes_from_env_without_overrides(monkeypatch, model):
    monkeypatch.setattr("app.agents.base.load_dotenv", lambda *a, **k: None)
    monkeypatch.setenv("LLM_MODEL", model)
    assert BaseAgent("t", "s").get_model() == model


def test_call_records_tokens_and_disables_thinking(monkeypatch):
    seen = {}
    monkeypatch.setattr(settings, "LLM_ENABLE_THINKING", False)
    text, calls = run(BaseAgent("t", "s"), monkeypatch, fake_client("respuesta", seen=seen))
    assert text == "respuesta"
    assert seen["extra_body"] == {"chat_template_kwargs": {"enable_thinking": False}}
    summary = telemetry.summarize(calls)
    assert summary["prompt_tokens"] == 100 and summary["completion_tokens"] == 50
    assert summary["failed_calls"] == 0


def test_empty_response_is_an_error(monkeypatch):
    text, calls = run(BaseAgent("t", "s"), monkeypatch, fake_client(None))
    assert text.startswith("[ERROR")
    assert telemetry.summarize(calls)["failed_calls"] == 1


def test_cost_is_none_without_prices(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PRICE_INPUT_PER_MTOK", None)
    assert telemetry.estimate_cost(1000, 1000) is None


def test_cost_with_reference_prices(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PRICE_INPUT_PER_MTOK", 1.0)
    monkeypatch.setattr(settings, "LLM_PRICE_OUTPUT_PER_MTOK", 2.0)
    assert telemetry.estimate_cost(1_000_000, 500_000) == pytest.approx(2.0)
