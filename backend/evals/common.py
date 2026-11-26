import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List

from app.config import settings

EVALS_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVALS_DIR / "results"


def load_corpus():
    from app.services.citations import Corpus
    from app.services.rag_service import rag_service

    data = rag_service.collection.get(include=["documents", "metadatas"])
    return Corpus((m.get("signature", ""), d) for d, m in zip(data["documents"], data["metadatas"]))


def syllabus() -> Dict[int, Dict[str, object]]:
    """Título y subtemas de cada tema según TEMARIO.md."""
    text = (settings.BASE_DIR / "TEMARIO.md").read_text(encoding="utf-8")
    themes = {}
    for match in re.finditer(r"#### Tema (\d+): (.+?)\n(.*?)(?=\n#### Tema |\n### |\Z)", text, re.DOTALL):
        number, title, body = int(match.group(1)), match.group(2).strip(), match.group(3)
        subtopics: List[str] = [s.strip() for s in re.findall(r"^  \* (.+)$", body, re.MULTILINE)]
        themes[number] = {"title": title, "subtopics": subtopics}
    return themes


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=settings.BASE_DIR, text=True).strip()
    except Exception:
        return "desconocido"


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
