"""Genera lecciones para un set fijo de temas y mide citas, tokens, costo y latencia.

Uso (desde backend/):  python -m evals.run_lessons <etiqueta> [temas...]
No toca lessons/ ni logs/: todo queda en evals/results/<etiqueta>/.
"""
import asyncio
import json
import sys
from collections import Counter

from app.config import settings
from app.harness.engine import harness_engine
from app.services import citations, style
from app.services.degeneration import degenerate_share
from evals.common import RESULTS_DIR, git_commit, load_corpus, save_json, syllabus

# 2, 7, 12 y 13 tienen libro en el corpus; 5 (Gödel, Turing, Polanyi) no tiene: es el control.
THEMES = [2, 5, 7, 12, 13]


def score_text(text: str, corpus) -> dict:
    checked = [citations.check(c, corpus) for c in citations.extract(text)]
    statuses = Counter(str(r["status"]) for r in checked)
    quotes = [r for r in checked if r["quote"] is not None]
    tags = [r for r in checked if r["tag"] is not None]
    return {
        "chars": len(text),
        "degenerate_share": degenerate_share(text),
        "quotes": len(quotes),
        "quotes_in_corpus": sum(1 for r in quotes if r["found_in"]),
        "quotes_verified_with_tag": statuses["verified"],
        "quotes_not_in_corpus": sum(1 for r in quotes if not r["found_in"]),
        "tags": len(tags),
        "tags_unknown": statuses["tag_unknown"],
        "statuses": dict(statuses),
        "style": style.measure(text),
        "detail": checked,
    }


async def run_theme(number: int, theme: dict, corpus, out) -> dict:
    first_draft = {}
    original = harness_engine.lecturer.draft_lesson

    async def capture(*args, **kwargs):
        first_draft["text"] = await original(*args, **kwargs)
        return first_draft["text"]

    harness_engine.lecturer.draft_lesson = capture
    stages = []
    try:
        result = await harness_engine.execute_lesson_lifecycle(
            theme_number=number, theme_title=theme["title"], subtopics=theme["subtopics"],
            status_callback=lambda stage, message: stages.append(stage))
    finally:
        harness_engine.lecturer.draft_lesson = original

    draft, final = first_draft.get("text", ""), result.get("content", "")
    (out / f"tema_{number:02d}_primer_borrador.md").write_text(draft, encoding="utf-8")
    (out / f"tema_{number:02d}_final.md").write_text(final, encoding="utf-8")
    return {
        "theme": number,
        "title": theme["title"],
        "error": bool(result.get("error")),
        "format_passed": bool(result.get("format_certified")),
        "gate_fact_passed": bool(result.get("fact_certified")),
        "fact_retries": stages.count("FACT_RETRY"),
        "first_draft": score_text(draft, corpus),
        "final": score_text(final, corpus),
        "metrics": result["metrics"],
    }


def totals(runs: list) -> dict:
    out = {"lessons": len(runs), "gate_fact_passed": sum(r["gate_fact_passed"] for r in runs),
           "errors": sum(r["error"] for r in runs)}
    for stage in ("first_draft", "final"):
        block = {key: sum(r[stage][key] for r in runs) for key in (
            "chars", "quotes", "quotes_in_corpus", "quotes_verified_with_tag", "quotes_not_in_corpus", "tags", "tags_unknown")}
        block["degenerate_share"] = round(sum(r[stage]["degenerate_share"] for r in runs) / len(runs), 3)
        block["verified_quote_rate"] = round(block["quotes_in_corpus"] / block["quotes"], 3) if block["quotes"] else None
        out[stage] = block
    for key in ("llm_calls", "failed_calls", "truncated_calls", "prompt_tokens", "completion_tokens", "wall_time_s"):
        out[f"{key}_per_lesson"] = round(sum(r["metrics"][key] for r in runs) / len(runs), 1)
    costs = [r["metrics"]["cost_usd"] for r in runs]
    out["cost_usd_per_lesson"] = None if None in costs else round(sum(costs) / len(costs), 4)
    return out


async def main(label: str, numbers: list) -> None:
    out = RESULTS_DIR / label
    out.mkdir(parents=True, exist_ok=True)
    settings.DRAFTS_DIR = out / "work"
    settings.LOGS_DIR = out / "work"
    settings.DRAFTS_DIR.mkdir(parents=True, exist_ok=True)

    corpus, themes, runs, commit = load_corpus(), syllabus(), [], git_commit()
    for number in numbers:
        print(f"Tema {number}...", flush=True)
        runs.append(await run_theme(number, themes[number], corpus, out))
        report = {"label": label, "commit": commit, "model": harness_engine.lecturer.get_model(),
                  "themes": numbers, "totals": totals(runs), "runs": runs}
        save_json(out / "lessons.json", report)
        brief = runs[-1]
        print(json.dumps({"gate": brief["gate_fact_passed"], "final_quotes": brief["final"]["quotes"],
                          "in_corpus": brief["final"]["quotes_in_corpus"], **brief["metrics"]}), flush=True)
    print(json.dumps(report["totals"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    chosen = [int(a) for a in sys.argv[2:]] or THEMES
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "baseline", chosen))
