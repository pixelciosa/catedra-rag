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
# Sin firma y más corta que esto puede ser un título de obra: no cuenta como cita repetida.
MIN_UNTAGGED_REPEAT_WORDS = 8
NEAR_THRESHOLD = 0.90
SEED_LENGTH = 12

QUOTE_RE = re.compile(r'"([^"\n]{15,600})"|“([^“”\n]{15,600})”|«([^«»\n]{15,600})»')
# El modelo a veces cita en cursiva; cuenta como cita solo si la sigue una firma.
ITALIC_RE = re.compile(r'(?<![*\w])\*(?![*\s])([^*\n]{15,600}?)(?<![*\s])\*(?!\*)(?=\s*\.?\s*\[[^\[\]\n]*(?:_|Pag|Pág|Min))')
# Cita en bloque (">") sin comillas, seguida de su firma.
BLOCKQUOTE_RE = re.compile(
    r'^>[ \t*]*((?:[^\n]|\n>){15,600}?)[ \t*]*(?:\n>[ \t]*)?(?=\[[^\[\]\n]*(?:_|Pag|Pág|Min))', re.MULTILINE)
# Fórmulas con las que el texto reconoce que vuelve sobre una cita (se comparan sin tildes).
_NOUN = r"(?:cita|pasaje|frase|fragmento|texto|palabras|advertencia|sentencia)s?"
# Sustantivos que señalan la cita misma, no el libro ni una idea.
_QUOTE_NOUN = r"(?:cita|pasaje|frase|fragmento|sentencia)s?"
_SEEN = r"(?:citad|mencionad|leid|escuchad|vist|estudiad|analizad|comentad)"
_WE_SAID = r"(?:citamos|mencionamos|leimos|vimos|dijimos|senalamos|escuchamos|cite|mencione|lei)\b"
ACKNOWLEDGEMENT_RE = re.compile("|".join((
    rf"\b(?:ya|antes|anteriormente) (?:lo |la |las |los |les )?(?:hemos |habiamos )?(?:{_SEEN}|{_WE_SAID})",
    rf"\b(?:{_SEEN}\w*|{_WE_SAID}) (?:ya|antes|anteriormente|al (?:inicio|comienzo|principio)|en el bloque)",
    rf"\bcomo (?:ya )?(?:les )?{_WE_SAID}",
    rf"\b{_NOUN}\b[^.!?]{{0,60}}\bque (?:ya )?(?:hemos {_SEEN}|{_WE_SAID})",
    rf"\b(?:volv\w+|vuelv\w+|regres\w+|retom\w+|record\w+|recuerd\w+)\b[^.!?]{{0,40}}\b{_NOUN}\b",
)))
# Fórmulas que afirman que esta misma cita ya se usó: falsas en su primera aparición.
RECALL_CLAIM_RE = re.compile("|".join((
    r"\bya (?:la |lo |las |los )?(?:hemos |habiamos )?(?:citad\w*|leid\w*|citamos|leimos|cite|lei)\b",
    r"\bcomo (?:ya )?(?:les )?(?:citamos|leimos|cite|lei)\b",
    r"\bantes (?:citad|leid)\w*",
    rf"\b{_QUOTE_NOUN}\b[^.!?]{{0,60}}\bque (?:ya )?(?:hemos {_SEEN}|{_WE_SAID})",
    rf"\b(?:volv|vuelv|regres|retom)\w+ (?:a |sobre )?(?:la|esta|esa|aquella|nuestra) {_QUOTE_NOUN}\b",
)))
# "Vuelvo sobre «…»": la frase que lleva directamente a la cita ya anuncia el regreso.
RETURN_LEAD_RE = re.compile(r"\b(?:volv|vuelv|regres|retom)\w+(?: a| sobre)?\s*[:,]?\s*[\"“«>]?\s*$")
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
    problem: str = ""         # uso indebido: ver citation_reuse_problems


def extract(text: str) -> List[Citation]:
    """Citas textuales (con su etiqueta si la tienen) y etiquetas sueltas."""
    tags = list(TAG_RE.finditer(text))
    used: Set[int] = set()
    citations: List[Citation] = []

    quoted = list(QUOTE_RE.finditer(text))
    matches = list(quoted)
    for pattern in (BLOCKQUOTE_RE, ITALIC_RE):
        matches += [m for m in pattern.finditer(text)
                    if not any(m.start() < other.end() and other.start() < m.end() for other in matches)]

    for match in sorted(matches, key=lambda m: m.start()):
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


def comment_follows(text: str, citation: Citation) -> bool:
    """¿La cita ocupa un párrafo propio y el siguiente la comenta (sin traer otra cita)?"""
    before = text[:citation.start].split("\n\n")[-1]
    paragraphs = text[citation.start:].split("\n\n")
    after = TAG_RE.sub("", text[citation.end:].split("\n\n", 1)[0])
    marks = " \n>.*_\"”»()"
    if before.strip(marks) or len(after.strip(marks)) >= 10 or len(paragraphs) < 2:
        return False
    following = paragraphs[1]
    return not following.startswith(("#", ">", '"', "“", "«")) and not QUOTE_RE.search(following)


def _context(text: str, citation: Citation) -> str:
    """Lo que presenta la cita y lo que la sigue, sin tildes ni marcas de formato."""
    paragraphs = text[:citation.start].split("\n\n")
    before = paragraphs[-1]
    # La cita abre el párrafo: la presentación está en el anterior.
    if len(before.strip()) < 40 and len(paragraphs) > 1:
        before = f"{paragraphs[-2]} {before}"
    following = text[citation.end:].split("\n\n")
    after = following[0][:150]
    # El comentario de una cita en párrafo propio empieza en el párrafo siguiente.
    if comment_follows(text, citation):
        after += " " + re.split(r"(?<=[.!?])\s", following[1], maxsplit=1)[0][:200]
    context = f"{before[-400:]} | {after}"
    plain = unicodedata.normalize("NFKD", context.lower())
    plain = "".join(c for c in plain if not unicodedata.combining(c) and c not in "*_")
    return re.sub(r"\s+", " ", plain)


def _returns_to(text: str, citation: Citation) -> bool:
    lead = text[:citation.start].split("\n\n")[-1][-60:]
    plain = unicodedata.normalize("NFKD", lead.lower())
    return bool(RETURN_LEAD_RE.search("".join(c for c in plain if not unicodedata.combining(c))))


def group_uses(quotes: Iterable[Citation]) -> List[Tuple[Citation, int]]:
    """Cada cita textual con las veces que ya se había usado (entera o en parte)."""
    seen: List[str] = []
    uses = []
    for citation in quotes:
        if citation.quote is None:
            continue
        if citation.tag is None and len(citation.quote.split()) < MIN_UNTAGGED_REPEAT_WORDS:
            continue
        key = normalize(citation.quote)
        uses.append((citation, sum(key in previous or previous in key for previous in seen)))
        seen.append(key)
    return uses


def citation_reuse_problems(text: str) -> List[Citation]:
    """Citas textuales mal reutilizadas; cada una indica su `problem`.

    false_recall     primera aparición presentada como ya vista
    unacknowledged   segunda aparición sin decir que se vuelve sobre ella
    overused         tercera aparición o posterior
    """
    problems = []
    for citation, previous in group_uses(extract(text)):
        returns = _returns_to(text, citation)
        if previous == 0 and (returns or RECALL_CLAIM_RE.search(_context(text, citation))):
            citation.problem = "false_recall"
        elif previous == 1 and not (returns or ACKNOWLEDGEMENT_RE.search(_context(text, citation))):
            citation.problem = "unacknowledged"
        elif previous >= 2:
            citation.problem = "overused"
        if citation.problem:
            problems.append(citation)
    return problems


MAX_QUOTE_WORDS = 60
# Palabras seguidas iguales a una fuente, fuera de una cita, que se consideran copia.
UNQUOTED_RUN_WORDS = 15
_SHINGLE, _STRIDE = 24, 8
ANY_QUOTED_RE = re.compile(r'"[^"\n]+"|“[^“”\n]+”|«[^«\n]+»')
_SENTENCE_END = ".!?…:\"”»—"


def integrity_problems(text: str, corpus: "Corpus") -> List[Tuple[str, Citation]]:
    """Fallos de integridad de la fuente: (código, cita o fragmento afectado)."""
    problems: List[Tuple[str, Citation]] = []
    quotes = [c for c in extract(text) if c.quote is not None]
    for citation, _ in group_uses(quotes):
        if len(ELLIPSIS_RE.sub(" ", citation.quote).split()) > MAX_QUOTE_WORDS:
            problems.append(("quote_too_long", citation))
        elif corpus.cuts_sentence(citation.quote):
            problems.append(("quote_truncated", citation))

    # Citas de más de 600 caracteres: el extractor no las ve, pero siguen siendo demasiado largas.
    for match in ANY_QUOTED_RE.finditer(text):
        inner = match.group(0)[1:-1]
        if len(inner) > 600 and corpus.copied_run(inner):
            problems.append(("quote_too_long", Citation(inner, None, match.start(), match.end())))

    marked = [(c.start, c.end) for c in quotes] + [m.span() for m in ANY_QUOTED_RE.finditer(text)]
    visible = list(text)
    for start, end in marked:
        visible[start:end] = " " * (end - start)
    visible = "".join(visible)
    position = 0
    for paragraph in text.split("\n\n"):
        start, end = position, position + len(paragraph)
        position = end + 2
        body = paragraph.strip()
        if not body or body.startswith(("#", "**Curso", "**Módulo", "**Tema")):
            continue
        copied = corpus.copied_run(TAG_RE.sub(" ", visible[start:end]))
        if copied:
            problems.append(("unquoted_source", Citation(copied, None, start, end)))
        last = body.split("\n")[-1].strip()
        is_list = re.match(r"([-*>|]\s|\d+[.)]\s)", last)
        if len(body.split()) >= 12 and not is_list and not re.search(r"[.!?…:)\]\"”»*_—]$", last):
            problems.append(("truncated_paragraph", Citation(body[-80:], None, start, end)))
    return problems


def _whole_sentence(fragment: str, source: str) -> Optional[str]:
    """La frase completa y breve de la fuente de la que `fragment` es casi todo."""
    wanted = normalize(fragment)
    for sentence in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", source)):
        if (wanted in normalize(sentence) and len(wanted) >= 0.8 * len(normalize(sentence))
                and len(sentence.split()) <= MAX_QUOTE_WORDS and not re.search(r'["“”«»\[\]]', sentence)):
            return sentence
    return None


def restore_signed_quotes(text: str, load_corpus) -> str:
    """Pone comillas al párrafo que es, entero, una frase completa y breve de la fuente que firma."""
    paragraphs = text.split("\n\n")
    corpus = None
    for index, paragraph in enumerate(paragraphs):
        found = re.fullmatch(r"\s*([^\"“”«»\[\]#>*\n]+?)\s*(\[[^\[\]\n]*(?:_|Pag|Pág|Min)[^\[\]\n]*\])\s*", paragraph)
        if not found:
            continue
        body, tag = found.groups()
        if not UNQUOTED_RUN_WORDS <= len(body.split()) <= MAX_QUOTE_WORDS:
            continue
        corpus = corpus or load_corpus()
        source = corpus.original_text(tag)
        if normalize(body) not in normalize(source):
            continue
        if corpus.cuts_sentence(body):
            body = _whole_sentence(body, source)
        if body:
            paragraphs[index] = f'"{body}" {tag}'
    return "\n\n".join(paragraphs)


class Corpus:
    """Texto normalizado de las fuentes indexadas."""

    def __init__(self, chunks: Iterable[Tuple[str, str]]):
        """chunks: pares (firma, texto)."""
        self.chunks: List[Tuple[str, str]] = []
        self.pages: Dict[str, List[str]] = {}
        self.originals: Dict[str, List[str]] = {}
        self.texts: List[str] = []
        for signature, text in chunks:
            normalized = normalize(text)
            self.chunks.append((signature, normalized))
            self.texts.append(text)
            self.pages.setdefault(base_signature(signature), []).append(normalized)
            self.originals.setdefault(base_signature(signature), []).append(text)

    def _shingles(self) -> Set[str]:
        if not hasattr(self, "_index"):
            self._index = {text[i:i + _SHINGLE] for _, text in self.chunks
                           for i in range(0, max(1, len(text) - _SHINGLE + 1), _STRIDE)}
        return self._index

    def copied_run(self, passage: str) -> Optional[str]:
        """Primer tramo de UNQUOTED_RUN_WORDS o más palabras que repite una fuente."""
        words = passage.split()
        pieces = [normalize(w) for w in words]
        joined = "".join(pieces)
        index = self._shingles()
        hits = [i for i in range(len(joined) - _SHINGLE + 1) if joined[i:i + _SHINGLE] in index]
        offsets, position = [], 0
        for piece in pieces:
            offsets.append((position, position + len(piece)))
            position += len(piece)
        run_start = previous = None
        for hit in hits + [None]:
            if run_start is not None and (hit is None or hit - previous > 2 * _STRIDE):
                inside = [w for w, (a, b) in zip(words, offsets) if a >= run_start and b <= previous + _SHINGLE]
                if len(inside) >= UNQUOTED_RUN_WORDS:
                    return " ".join(inside)
                run_start = None
            if hit is not None:
                run_start = hit if run_start is None else run_start
                previous = hit
        return None

    def cuts_sentence(self, quote: str) -> bool:
        """¿La cita empieza o termina a mitad de una frase en todas sus apariciones?"""
        stripped = quote.strip(" *_")
        segments = [normalize(s) for s in ELLIPSIS_RE.split(stripped) if len(normalize(s)) >= SEED_LENGTH]
        if not segments:
            return False
        opens = ELLIPSIS_RE.match(stripped.lstrip("([ ")) is not None or stripped.startswith(("[...]", "[…]"))
        closes = re.search(r"(\.{3}|…|\[\s*(\.{3}|…)\s*\])$", stripped) is not None
        starts_ok = opens or self._at_boundary(segments[0], before=True)
        ends_ok = closes or stripped.endswith((".", "!", "?")) or self._at_boundary(segments[-1], before=False)
        return not (starts_ok and ends_ok)

    def _at_boundary(self, segment: str, before: bool) -> bool:
        """Mira el texto original alrededor de cada aparición exacta del segmento."""
        found = False
        for number, (_, text) in enumerate(self.chunks):
            at = text.find(segment)
            while at >= 0:
                found = True
                original = self.texts[number]
                positions = [i for i, char in enumerate(original) for _ in normalize(char)]
                if before:
                    first = positions[at]
                    previous = original[:first].rstrip(" \n¿¡(—-«“\"'")
                    opening = original[:first].rstrip()[-1:] in ("—", "«", "“", '"')
                    if opening or (previous and previous[-1] in _SENTENCE_END) or (
                            not previous and original[first].isupper()):
                        return True
                else:
                    after = original[positions[at + len(segment) - 1] + 1:].lstrip()
                    if after and after[0] in _SENTENCE_END:
                        return True
                at = text.find(segment, at + 1)
        # Sin aparición exacta (erratas del PDF) no se puede juzgar.
        return not found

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
