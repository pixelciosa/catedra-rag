"""Evalúa la recuperación del RAG. Uso (desde backend/): python -m evals.eval_retrieval <etiqueta>"""
import json
import sys

from app.services.citations import base_signature
from app.services.rag_service import rag_service
from evals.common import EVALS_DIR, RESULTS_DIR, git_commit, save_json, syllabus

K = 10
# Libro que debería dominar el contexto de cada tema (según TEMARIO.md)
THEME_SOURCES = {2: "Schopenhauer", 6: "Salbuchi|World Government|Jungla", 7: "Orwell", 8: "Huxley",
                 9: "rifkin", 12: "Marco Aurelio", 13: "geneSharp"}


def main(label: str) -> None:
    queries = json.loads((EVALS_DIR / "retrieval_queries.json").read_text(encoding="utf-8"))
    details = []
    for item in queries:
        expected = base_signature(item["source"])
        results = rag_service.search(item["q"], n_results=K)
        rank = next((i for i, r in enumerate(results, 1) if base_signature(r["signature"]) == expected), None)
        details.append({"q": item["q"], "expected": item["source"], "rank": rank,
                        "top1": results[0]["signature"] if results else None})

    n = len(details)
    metrics = {f"hit@{k}": round(sum(1 for d in details if d["rank"] and d["rank"] <= k) / n, 3) for k in (1, 5, 8, 10)}
    metrics["mrr@10"] = round(sum(1 / d["rank"] for d in details if d["rank"]) / n, 3)

    coverage = {}
    themes = syllabus()
    for number, pattern in THEME_SOURCES.items():
        theme = themes[number]
        results = rag_service.search(f"{theme['title']} {' '.join(theme['subtopics'])}", n_results=8)
        hits = [r for r in results if any(p.lower() in r["signature"].lower() for p in pattern.split("|"))]
        coverage[number] = round(len(hits) / 8, 3)
    metrics["theme_source_share@8"] = round(sum(coverage.values()) / len(coverage), 3)

    report = {"label": label, "commit": git_commit(), "queries": n, "metrics": metrics,
              "theme_source_share": coverage, "details": details}
    save_json(RESULTS_DIR / label / "retrieval.json", report)
    print(json.dumps({"queries": n, **metrics, "por_tema": coverage}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "baseline")
