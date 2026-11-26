"""Registro de tokens, latencia y costo de cada llamada al LLM."""
import json
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, List, Optional

from app.config import settings

_collector: ContextVar[Optional[List[Dict[str, Any]]]] = ContextVar("llm_calls", default=None)


@contextmanager
def collect_calls() -> Iterator[List[Dict[str, Any]]]:
    """Acumula las llamadas hechas dentro del bloque (por ejemplo, una lección)."""
    calls: List[Dict[str, Any]] = []
    token = _collector.set(calls)
    try:
        yield calls
    finally:
        _collector.reset(token)


def estimate_cost(prompt_tokens: int, completion_tokens: int) -> Optional[float]:
    """Costo en USD según los precios de referencia de .env; None si no están configurados."""
    price_in = settings.LLM_PRICE_INPUT_PER_MTOK
    price_out = settings.LLM_PRICE_OUTPUT_PER_MTOK
    if price_in is None or price_out is None:
        return None
    return (prompt_tokens * price_in + completion_tokens * price_out) / 1_000_000


def record_call(entry: Dict[str, Any]) -> None:
    entry = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **entry}
    entry["cost_usd"] = estimate_cost(entry.get("prompt_tokens", 0), entry.get("completion_tokens", 0))

    calls = _collector.get()
    if calls is not None:
        calls.append(entry)

    settings.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with open(settings.LOGS_DIR / "llm_calls.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def summarize(calls: List[Dict[str, Any]]) -> Dict[str, Any]:
    costs = [c.get("cost_usd") for c in calls]
    return {
        "llm_calls": len(calls),
        "failed_calls": sum(1 for c in calls if not c.get("ok")),
        "truncated_calls": sum(1 for c in calls if c.get("finish_reason") == "length"),
        "prompt_tokens": sum(c.get("prompt_tokens", 0) for c in calls),
        "completion_tokens": sum(c.get("completion_tokens", 0) for c in calls),
        "reasoning_tokens": sum(c.get("reasoning_tokens", 0) for c in calls),
        "llm_latency_s": round(sum(c.get("latency_s", 0.0) for c in calls), 2),
        "cost_usd": round(sum(costs), 6) if costs and None not in costs else None,
    }
