"""Extracción y comprobación léxica de citas contra el texto real del corpus.

Es determinista y no usa embeddings: una cita textual está respaldada solo si sus
palabras aparecen en alguna fuente (tolerando artefactos de extracción de PDF).
"""
import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Dict, Iterable, List, Optional, Set, Tuple

# Menos palabras que esto se considera un término entrecomillado, no una cita.
MIN_QUOTE_WORDS = 6
NEAR_THRESHOLD = 0.90
SEED_LENGTH = 12

QUOTE_RE = re.compile(r'"([^"\n]{15,600})"|“([^“”\n]{15,600})”|«([^«»\n]{15,600})»')
# El modelo a veces cita en cursiva; cuenta como cita solo si la sigue una firma.
ITALIC_RE = re.compile(r'(?<![*\w])\*(?![*\s])([^*\n]{15,600}?)(?<![*\s])\*(?!\*)(?=\s*\.?\s*\[[^\[\]\n]*(?:_|Pag|Pág|Min))')
TAG_RE = re.compile(r'\[([^\[\]\n]*(?:_|Pag|Pág|Min)[^\[\]\n]*)\](?!\()')
ELLIPSIS_RE = re.compile(r'\[\s*(?:\.{3}|…)\s*\]|\(\s*(?:\.{3}|…)\s*\)|\.{3}|…')


def normalize(text: str) -> str:
    """Solo letras y números en minúscula y sin tildes ("debí an" == "debían")."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if c.isalnum())


def base_signature(signature: str) -> str:
    """Firma normalizada a nivel de página (sin el número de parte)."""
    inner = signature.strip().strip("[]")
    return normalize(re.sub(r'_P\d+$', '', inner))


@dataclass
class Citation:
    quote: Optional[str]      # None si es una etiqueta sin texto entrecomillado
    tag: Optional[str]
    start: int
    end: int


def extract(text: str) -> List[Citation]:
    """Citas textuales (con su etiqueta si la tienen) y etiquetas sueltas."""
    tags = list(TAG_RE.finditer(text))
    used: Set[int] = set()
    citations: List[Citation] = []

    quoted = list(QUOTE_RE.finditer(text))
    italic = [m for m in ITALIC_RE.finditer(text) if not any(m.start() < q.end() and q.start() < m.end() for q in quoted)]

    for match in sorted(quoted + italic, key=lambda m: m.start()):
        quote = next(g for g in match.groups() if g is not None).strip()
        if len(quote.split()) < MIN_QUOTE_WORDS:
            continue
        tag = None
        for index, candidate in enumerate(tags):
            gap = text[match.end():candidate.start()]
            # La etiqueta pertenece a la cita si la sigue de cerca en el mismo párrafo.
            if candidate.start() >= match.end() and len(gap) <= 80 and "\n" not in gap and not QUOTE_RE.search(gap):
                tag = candidate.group(1)
                used.add(index)
                break
        citations.append(Citation(quote, tag, match.start(), match.end()))

    for index, candidate in enumerate(tags):
        if index not in used:
            citations.append(Citation(None, candidate.group(1), candidate.start(), candidate.end()))

    return sorted(citations, key=lambda c: c.start)


class Corpus:
    """Texto normalizado de las fuentes indexadas."""

    def __init__(self, chunks: Iterable[Tuple[str, str]]):
        """chunks: pares (firma, texto)."""
        self.chunks: List[Tuple[str, str]] = []
        self.pages: Dict[str, List[str]] = {}
        self.originals: Dict[str, List[str]] = {}
        for signature, text in chunks:
            normalized = normalize(text)
            self.chunks.append((signature, normalized))
            self.pages.setdefault(base_signature(signature), []).append(normalized)
            self.originals.setdefault(base_signature(signature), []).append(text)

    def has_signature(self, tag: str) -> bool:
        return base_signature(tag) in self.pages

    def original_text(self, tag: str) -> str:
        return " ".join(self.originals.get(base_signature(tag), []))

    def _segments(self, quote: str) -> List[str]:
        parts = [normalize(p) for p in ELLIPSIS_RE.split(quote)]
        return [p for p in parts if len(p) >= SEED_LENGTH] or [normalize(quote)]

    @staticmethod
    def _coverage(segment: str, text: str) -> float:
        """Fracción del segmento presente, en orden, en la ventana más parecida."""
        anchor = SequenceMatcher(None, segment, text, autojunk=False).find_longest_match(0, len(segment), 0, len(text))
        if anchor.size < SEED_LENGTH:
            return 0.0
        margin = len(segment) // 10 + 5
        start = max(0, anchor.b - anchor.a - margin)
        window = text[start:start + len(segment) + 2 * margin]
        opcodes = SequenceMatcher(None, segment, window, autojunk=False).get_opcodes()
        # Los extremos de la ventana que sobran no cuentan como diferencias.
        if opcodes and opcodes[0][0] == "insert":
            opcodes = opcodes[1:]
        if opcodes and opcodes[-1][0] == "insert":
            opcodes = opcodes[:-1]
        differences = 0
        for operation, i1, i2, j1, j2 in opcodes:
            if operation == "equal":
                continue
            added = window[j1:j2]
            if operation == "insert" and added.isdigit():
                continue  # números de página o de nota intercalados por el PDF
            differences += max(i2 - i1, j2 - j1)
        # Se tolera una errata de extracción por cada 60 caracteres; quitar un "no" ya excede.
        if differences > max(1, len(segment) // 60) or (differences > 1 and len(segment) < 120):
            return min(NEAR_THRESHOLD - 0.01, 1 - differences / len(segment))
        return 1 - differences / len(segment)

    def _best_for_segment(self, segment: str, chunks: List[Tuple[str, str]]) -> Tuple[float, Optional[str]]:
        for signature, text in chunks:
            if segment in text:
                return 1.0, signature
        step = max(1, SEED_LENGTH // 2)
        seeds = {segment[i:i + SEED_LENGTH] for i in range(0, max(1, len(segment) - SEED_LENGTH + 1), step)}
        scored = [(sum(seed in text for seed in seeds), signature, text) for signature, text in chunks]
        candidates = sorted((s for s in scored if s[0]), key=lambda s: -s[0])[:5]
        best: Tuple[float, Optional[str]] = (0.0, None)
        for _, signature, text in candidates:
            score = self._coverage(segment, text)
            if score > best[0]:
                best = (score, signature)
        return best

    def find(self, quote: str, tag: Optional[str] = None) -> Tuple[float, Optional[str]]:
        """(puntaje 0-1, firma) de la mejor coincidencia; limitada a la página de `tag` si se indica."""
        chunks = self.chunks
        if tag is not None:
            key = base_signature(tag)
            chunks = [c for c in self.chunks if base_signature(c[0]) == key]
        results = [self._best_for_segment(segment, chunks) for segment in self._segments(quote)]
        # Todos los tramos (separados por elipsis) deben estar respaldados.
        return min(results, key=lambda r: r[0])


def check(citation: Citation, corpus: Corpus) -> Dict[str, object]:
    """Veredicto de una cita.

    quote_not_found     el texto entrecomillado no está en el corpus
    tag_unknown         la etiqueta no corresponde a ninguna fuente indexada
    tag_mismatch        la cita existe, pero no en la fuente que indica la etiqueta
    verified_untagged   la cita existe, sin etiqueta
    verified            la cita existe en la fuente etiquetada
    tag_only            etiqueta existente sin texto entrecomillado (paráfrasis sin comprobar)
    """
    result: Dict[str, object] = {"quote": citation.quote, "tag": citation.tag, "score": None, "found_in": None}
    tag_exists = citation.tag is not None and corpus.has_signature(citation.tag)

    if citation.quote is None:
        result["status"] = "tag_only" if tag_exists else "tag_unknown"
        return result

    if tag_exists:
        score, signature = corpus.find(citation.quote, tag=citation.tag)
        if score >= NEAR_THRESHOLD:
            return {**result, "status": "verified", "score": round(score, 3), "found_in": signature}

    score, signature = corpus.find(citation.quote)
    found = score >= NEAR_THRESHOLD
    result.update(score=round(score, 3), found_in=signature if found else None)
    if citation.tag is not None and not tag_exists:
        result["status"] = "tag_unknown"
    elif not found:
        result["status"] = "quote_not_found"
    else:
        result["status"] = "tag_mismatch" if citation.tag else "verified_untagged"
    return result
