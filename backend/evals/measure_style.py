"""Mide el estilo de lecciones guardadas (sin llamar al LLM).

Uso (desde backend/):  python -m evals.measure_style <salida> <archivo.md>...
La salida queda en evals/results/estilo/<salida>.json.
"""
import re
import sys
from pathlib import Path

from app.config import settings
from app.services import style
from evals.common import RESULTS_DIR, save_json


def preapproved() -> dict:
    """Las lecciones preaprobadas, como referencia de estilo."""
    text = (settings.BASE_DIR / "WIP Lecciones pre aprobadas.md").read_text(encoding="utf-8")
    parts = re.split(r"(?m)^(?=## \**I\\?\. )", text)[1:]
    return {f"preaprobada_{i}": style.measure(part) for i, part in enumerate(parts, 1)}


def main(label: str, files: list) -> None:
    report = preapproved()
    for name in files:
        path = Path(name)
        report[f"{path.parent.name}/{path.name}"] = style.measure(path.read_text(encoding="utf-8"))
    save_json(RESULTS_DIR / "estilo" / f"{label}.json", report)
    for name, m in report.items():
        print(name, {k: v for k, v in m.items() if k != "block_chars"})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
