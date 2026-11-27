"""Medidas y avisos de estilo de una lección. Son deterministas y nunca bloquean."""
import json
import re
from typing import Any, Dict, List, Optional

from app.config import settings

MIN_CHARS, MAX_CHARS = 35_000, 42_000
TARGET_CHARS = 38_000
LESSON_MINUTES = 90
BLOCK_TOLERANCE = 0.25
MAX_PARAGRAPH_WORDS = 80
MAX_TICS_PER_BLOCK = 1
MAX_TICS_PER_LESSON = 5
MIN_SENTENCE_WORDS = 8

TIC_RE = re.compile(r"\bdebemos\b", re.IGNORECASE)
MINUTES_RE = re.compile(r"minutos?\s+(\d+)\s*(?:\\?[-–—]|a)\s*(\d+)", re.IGNORECASE)
QUOTED_RE = re.compile(r'"[^"\n]+"|“[^“”\n]+”|«[^«»\n]+»|^>.*$', re.MULTILINE)


def load_works() -> List[Dict[str, Any]]:
    path = settings.BASE_DIR / "config" / "works.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))["works"]


def blocks(text: str) -> List[Dict[str, str]]:
    """Bloques '##' con su numeral, encabezado y texto completo."""
    found = []
    for part in re.split(r"(?m)^(?=## )", text):
        if not part.startswith("## "):
            continue
        header = part.split("\n", 1)[0]
        numeral = re.match(r"##\s+[\*_\s]*([IVXL]+)\b", header)
        found.append({"numeral": numeral.group(1) if numeral else header[3:], "header": header, "text": part.strip()})
    return found


def block_budget(header: str) -> Optional[int]:
    """Caracteres que le corresponden a un bloque según sus minutos."""
    minutes = MINUTES_RE.search(header)
    if not minutes:
        return None
    return round(TARGET_CHARS * (int(minutes.group(2)) - int(minutes.group(1))) / LESSON_MINUTES)


def _paragraphs(text: str) -> List[str]:
    return [p.strip() for p in text.split("\n\n") if p.strip() and not p.strip().startswith("#")]


def _own_sentences(text: str) -> List[str]:
    """Frases del profesor: sin citas, encabezados ni firmas."""
    own = QUOTED_RE.sub(" ", re.sub(r"(?m)^#.*$|\[[^\[\]\n]*\]", " ", text))
    sentences = re.split(r"(?<=[.!?])\s+|\n+", own)
    return [s.strip() for s in sentences if len(s.split()) >= MIN_SENTENCE_WORDS]


def repeated_sentences(text: str, previous: str = "") -> List[str]:
    seen = {re.sub(r"\W+", " ", s.lower()).strip() for s in _own_sentences(previous)}
    repeated = []
    for sentence in _own_sentences(text):
        key = re.sub(r"\W+", " ", sentence.lower()).strip()
        if key in seen:
            repeated.append(sentence)
        seen.add(key)
    return repeated


def unpresented_characters(text: str, previous: str = "") -> List[Dict[str, str]]:
    """Personajes de novela cuya primera mención no dice que lo son."""
    missing = []
    for work in load_works():
        if work.get("genre") != "novela":
            continue
        for character in work["characters"]:
            names = [character["name"], *character["aliases"]]
            pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, names)) + r")(?!\w)")
            if pattern.search(previous):
                continue
            first = next((p for p in _paragraphs(text) if pattern.search(p)), None)
            if first and not re.search(rf"personaje|novela|{re.escape(work['title'])}", first, re.IGNORECASE):
                missing.append({**character, "title": work["title"], "author": work["author"]})
    return missing


def _warning(code: str, message: str) -> Dict[str, str]:
    return {"code": code, "message": message}


def block_warnings(block: str, previous: str = "") -> List[Dict[str, str]]:
    """Avisos de un bloque, teniendo en cuenta lo que la lección dijo antes."""
    header = block.strip().split("\n", 1)[0]
    found = []
    budget = block_budget(header)
    if budget and abs(len(block) - budget) > budget * BLOCK_TOLERANCE:
        numeral = blocks(block)[0]["numeral"] if blocks(block) else header
        found.append(_warning("WARN_LENGTH", f"El bloque {numeral} tiene {len(block)} caracteres; le corresponden unos {budget}."))
    tics = len(TIC_RE.findall(block))
    if tics > MAX_TICS_PER_BLOCK:
        found.append(_warning("WARN_TIC", f"«debemos» aparece {tics} veces en el bloque (máximo {MAX_TICS_PER_BLOCK}); varíe la forma de interpelar."))
    for paragraph in _paragraphs(block):
        words = len(QUOTED_RE.sub(" ", paragraph).split())
        if words > MAX_PARAGRAPH_WORDS:
            found.append(_warning("WARN_LONG_PARAGRAPH", f"Párrafo de {words} palabras (máximo {MAX_PARAGRAPH_WORDS}): «{paragraph[:60]}…»"))
    for sentence in repeated_sentences(block, previous):
        found.append(_warning("WARN_REPEATED_SENTENCE", f"Frase ya dicha antes: «{sentence[:90]}»"))
    for character in unpresented_characters(block, previous):
        found.append(_warning("WARN_UNPRESENTED_CHARACTER",
                              f"{character['name']} se menciona sin decir que es un personaje de «{character['title']}» ({character['description']})"))
    return found


def report(found: List[Dict[str, str]]) -> str:
    """Avisos en texto, para mostrarlos junto al informe de formato."""
    if not found:
        return ""
    return "\n".join(["⚠️ AVISOS DE ESTILO (no impiden publicar):"] + [f"- {w['message']}" for w in found])


def warnings(text: str) -> List[Dict[str, str]]:
    """Avisos de la lección completa."""
    found = []
    parts = blocks(text)
    if parts and not MIN_CHARS <= len(text) <= MAX_CHARS:
        found.append(_warning("WARN_LENGTH", f"La lección tiene {len(text)} caracteres; el rango es {MIN_CHARS}-{MAX_CHARS}."))
    previous = ""
    for part in parts:
        found += block_warnings(part["text"], previous)
        previous += "\n\n" + part["text"]
    tics = len(TIC_RE.findall(text))
    if tics > MAX_TICS_PER_LESSON:
        found.append(_warning("WARN_TIC", f"«debemos» aparece {tics} veces en la lección (máximo {MAX_TICS_PER_LESSON})."))
    return found


def measure(text: str) -> Dict[str, Any]:
    paragraphs = [len(p.split()) for p in _paragraphs(text)]
    return {
        "chars": len(text),
        "block_chars": {b["numeral"]: len(b["text"]) for b in blocks(text)},
        "debemos": len(TIC_RE.findall(text)),
        "avg_paragraph_words": round(sum(paragraphs) / len(paragraphs)) if paragraphs else 0,
        "long_paragraphs": sum(n > MAX_PARAGRAPH_WORDS for n in paragraphs),
        "repeated_sentences": len(repeated_sentences(text)),
        "unpresented_characters": len(unpresented_characters(text)),
    }
