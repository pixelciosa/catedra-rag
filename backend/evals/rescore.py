"""Vuelve a puntuar los textos guardados con el evaluador actual (sin llamar al LLM).

Uso (desde backend/):  python -m evals.rescore <etiqueta> [<etiqueta>...]
Sirve para que el antes y el después se midan con el mismo instrumento.
"""
import json
import sys

from evals.common import RESULTS_DIR, git_commit, load_corpus, save_json
from evals.run_lessons import score_text, totals


def main(labels: list) -> None:
    corpus = load_corpus()
    for label in labels:
        path = RESULTS_DIR / label / "lessons.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        for run in report["runs"]:
            for stage, suffix in (("first_draft", "primer_borrador"), ("final", "final")):
                text = (RESULTS_DIR / label / f"tema_{run['theme']:02d}_{suffix}.md").read_text(encoding="utf-8")
                run[stage] = score_text(text, corpus)
        report["evaluator_commit"] = git_commit()
        report["totals"] = totals(report["runs"])
        save_json(path, report)
        print(label, json.dumps(report["totals"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:] or ["baseline"])
