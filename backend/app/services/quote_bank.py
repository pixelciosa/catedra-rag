"""Frases completas y breves de los fragmentos recuperados, listas para citar.

El modelo elige de aquí en vez de recortar los fragmentos, que se cortan cada
250 palabras sin mirar dónde terminan las frases.
"""
import re
from dataclasses import dataclass
from typing import Any, Dict, List

from app.services.citations import ANY_QUOTED_RE, MAX_QUOTE_WORDS, MIN_UNTAGGED_REPEAT_WORDS, normalize
from app.services.degeneration import FUNCTION_WORDS
from app.services.style import load_works

BANK_SIZE = 40


@dataclass
class Quote:
    key: str
    text: str
    signature: str
    author: str
    title: str


def _usable(sentence: str) -> bool:
    words = sentence.split()
    if not MIN_UNTAGGED_REPEAT_WORDS <= len(words) <= MAX_QUOTE_WORDS:
        return False
    # Comillas o corchetes interiores romperían la cita; los dígitos suelen ser notas o paginación.
    if re.search(r'["“”«»\[\]\d_|]', sentence) or not sentence[0].isupper() and sentence[0] not in "¿¡":
        return False
    if sentence.isupper() or not sentence.endswith((".", "!", "?")):
        return False
    common = sum(w.strip(".,;:!?¿¡—").lower() in FUNCTION_WORDS for w in words)
    return common / len(words) >= 0.2


def _credits(author: str, title: str):
    """Autor y obra tal como se presentan en clase: la ficha corrige metadatos mal asignados."""
    for work in load_works():
        mark = work.get("match")
        if mark and mark in f"{author} {title}":
            return work["author"], work["title"]
    return author, title


def build(fragments: List[Dict[str, Any]], limit: int = BANK_SIZE) -> List[Quote]:
    """Reparte el cupo entre fragmentos para que no domine el primero."""
    per_fragment = []
    for fragment in fragments:
        text = re.sub(r"\s+", " ", fragment.get("text", "")).strip()
        text = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", text)  # palabras partidas por el PDF
        sentences = re.split(r"(?<=[.!?])\s+", text)
        usable = [s.lstrip("—- ") for s in sentences]
        per_fragment.append((fragment, [s for s in usable if s and _usable(s)]))

    bank: List[Quote] = []
    seen: List[str] = []
    for turn in range(max((len(s) for _, s in per_fragment), default=0)):
        for fragment, sentences in per_fragment:
            if turn >= len(sentences) or len(bank) >= limit:
                continue
            key = normalize(sentences[turn])
            if any(key in other or other in key for other in seen):
                continue
            seen.append(key)
            metadata = fragment.get("metadata", {})
            author, title = _credits(metadata.get("author", ""), metadata.get("title", ""))
            bank.append(Quote(f"C{len(bank) + 1}", sentences[turn], f"[{fragment.get('signature', '').strip('[]')}]",
                              author, title))
    return bank


def restore_quote_marks(text: str, quotes: List[Quote]) -> str:
    """El modelo a veces copia una cita del banco sin comillas: se las devuelve, con su firma."""
    for quote in quotes:
        at = text.find(quote.text)
        if at < 0 or any(m.start() <= at < m.end() for m in ANY_QUOTED_RE.finditer(text)):
            continue
        rest = text[at + len(quote.text):]
        signature = "" if rest.lstrip().startswith("[") else f" {quote.signature}"
        text = f'{text[:at]}"{quote.text}"{signature}{rest}'
    return text


def listing(quotes: List[Quote]) -> str:
    return "\n".join(f'{q.key} — de {q.author}, {q.title}:\n"{q.text}" {q.signature}' for q in quotes) or "(ninguna)"
