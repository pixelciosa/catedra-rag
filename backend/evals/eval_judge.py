"""Evalúa al revisor de paráfrasis. Uso (desde backend/): python -m evals.eval_judge [etiqueta]

Verdaderas: las consultas de retrieval_queries.json (paráfrasis fieles de una página).
Falsas: judge_false_claims.json (contradicen la página o le añaden algo que no dice).
"""
import asyncio
import json
import sys

from app.config import settings
from app.harness.auditor import PARAPHRASE_PROMPT, CitationAuditor
from app.harness.engine import harness_engine
from evals.common import EVALS_DIR, RESULTS_DIR, git_commit, save_json


async def main(label: str) -> None:
    out = RESULTS_DIR / label
    settings.LOGS_DIR = out / "work"
    corpus = CitationAuditor.load_corpus()
    load = lambda name: json.loads((EVALS_DIR / name).read_text(encoding="utf-8"))
    cases = [(c["source"], c["q"], True) for c in load("retrieval_queries.json")]
    cases += [(c["source"], c["claim"], False) for c in load("judge_false_claims.json")]

    details = []
    for source, claim, expected in cases:
        if not corpus.has_signature(source):
            source = f"George {source}"
        text = corpus.original_text(source)[:6000]
        assert text, source
        answer = await harness_engine.judge.generate_response(
            PARAPHRASE_PROMPT.format(claim=claim, tag=source, source=text))
        accepted, reason = CitationAuditor._parse_judgement(answer)
        details.append({"source": source, "claim": claim, "expected": expected, "accepted": accepted, "reason": reason})

    positives = [d for d in details if d["expected"]]
    negatives = [d for d in details if not d["expected"]]
    metrics = {
        "faithful": len(positives), "faithful_accepted": sum(d["accepted"] for d in positives),
        "false": len(negatives), "false_accepted": sum(d["accepted"] for d in negatives),
    }
    save_json(out / "judge.json", {"label": label, "commit": git_commit(),
                                   "model": harness_engine.judge.get_model(), "metrics": metrics, "details": details})
    print(json.dumps(metrics))
    for d in details:
        if d["expected"] != d["accepted"]:
            print("FALLO", d["expected"], d["claim"], "->", d["reason"][:160])


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "juez"))
