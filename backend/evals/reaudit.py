"""Audita los textos finales guardados con el auditor completo actual (incluye al revisor LLM).

Uso (desde backend/):  python -m evals.reaudit <etiqueta>
"""
import asyncio
import json
import sys
from collections import Counter

from app.config import settings
from app.harness.auditor import CitationAuditor
from app.harness.engine import harness_engine
from app.harness.linter import MarkdownLinter
from evals.common import RESULTS_DIR, git_commit, save_json


async def main(label: str) -> None:
    out = RESULTS_DIR / label
    settings.LOGS_DIR = out / "work"
    report = json.loads((out / "lessons.json").read_text(encoding="utf-8"))
    rows = []
    for theme in report["themes"]:
        text = (out / f"tema_{theme:02d}_final.md").read_text(encoding="utf-8")
        ok, results, _ = await CitationAuditor.audit_with_paraphrases(text, harness_engine.judge.generate_response)
        counts = Counter(r["status"] for r in results)
        rows.append({"theme": theme, "citations_ok": ok, "format_ok": MarkdownLinter.validate(text)[0],
                     "passed": counts["PASS"], "failed": counts["FAIL"],
                     "verbatim": sum(r["status"] == "PASS" and bool(r["quote"]) for r in results)})
        print(rows[-1], flush=True)
    save_json(out / "reaudit.json", {"commit": git_commit(), "min_verified": settings.MIN_VERIFIED_CITATIONS, "lessons": rows})


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
