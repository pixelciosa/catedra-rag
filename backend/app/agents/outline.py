"""Guion previo: reparte ideas y citas entre los bloques antes de redactarlos."""
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

QUOTES_PER_BLOCK = 4

OUTLINE_PROMPT = """Antes de redactar, reparte la lección entre sus bloques para que ninguno repita a otro.

TEMA {theme_number}: {theme_title}
Subtemas:
{subtopics}
Conceptos clave (cada uno se desarrolla en UN solo bloque): {concepts}

BLOQUES:
{blocks}

CITAS DISPONIBLES:
{quotes}

Responde solo con este formato, un apartado por bloque, sin redactar la lección:

BLOQUE I
TESIS: una frase que solo se defiende en este bloque
CONCEPTOS: los conceptos clave que le tocan
APARTADO: título breve | la idea que desarrolla y su ejemplo propio
(tantas líneas APARTADO como indique el bloque, cada una con una idea y un ejemplo que no aparezcan en ninguna otra)
CITAS: códigos de una a {per_block} citas (por ejemplo C2, C5); cada código en un solo bloque
RETOMA: opcional y solo si de verdad aporta; un código de un bloque anterior y para qué se retoma
"""


@dataclass
class BlockPlan:
    notes: str = ""
    thesis: str = ""
    quotes: List[str] = field(default_factory=list)
    retake: Optional[Tuple[str, str]] = None  # (código, para qué)
    sections: List[Tuple[str, str]] = field(default_factory=list)  # (título, idea)


def parse(answer: str, numerals: List[str], keys: List[str], concepts: List[str]) -> List[BlockPlan]:
    """Lee el guion con tolerancia y hace cumplir el reparto de citas."""
    sections = {}
    parts = re.split(r"(?m)^[\s#*]*BLOQUE\s+([IVXL]+)\b.*$", answer)
    for numeral, body in zip(parts[1::2], parts[2::2]):
        sections.setdefault(numeral, body)

    plans, taken, retaken = [], set(), set()
    for position, numeral in enumerate(numerals):
        body = sections.get(numeral, "")
        plan = BlockPlan()
        notes = []
        for line in body.splitlines():
            clean = line.strip().lstrip("*-# ").replace("**", "")
            label, _, value = clean.partition(":")
            label = label.strip().upper()
            if label == "CITAS":
                for key in re.findall(r"\bC\d+\b", value):
                    if key in keys and key not in taken and len(plan.quotes) < QUOTES_PER_BLOCK:
                        plan.quotes.append(key)
                        taken.add(key)
            elif label == "RETOMA":
                found = re.search(r"\b(C\d+)\b[\s:,—–-]*(.*)", value)
                # Solo una cita de un bloque anterior, una vez y con un motivo.
                if found and found.group(2).strip() and found.group(1) in taken - retaken - set(plan.quotes):
                    plan.retake = (found.group(1), found.group(2).strip())
                    retaken.add(found.group(1))
            elif label == "APARTADO":
                title, _, idea = value.partition("|")
                if title.strip():
                    plan.sections.append((title.strip(), idea.strip()))
            elif clean and not clean.startswith("("):
                notes.append(clean)
                if label == "TESIS":
                    plan.thesis = value.strip()
        plan.notes = "\n".join(notes)
        if not plan.notes and concepts:
            mine = concepts[position::len(numerals)]
            plan.notes = f"CONCEPTOS: {', '.join(mine)}" if mine else ""
        plans.append(plan)

    # Un bloque sin citas recibe una que nadie use.
    free = [key for key in keys if key not in taken]
    for plan in plans:
        if not plan.quotes and free:
            plan.quotes.append(free.pop(0))
    return plans
