import re
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

from app.config import settings
from app.services import citations

Judge = Callable[[str], Awaitable[str]]

ERRORS = {
    "quote_not_found": "El texto entrecomillado no aparece en ninguna fuente de /knowledge_base/.",
    "tag_unknown": "La firma no corresponde a ninguna fuente indexada.",
    "tag_mismatch": "La cita existe, pero no en la fuente que indica la firma.",
    "quote_too_long": f"La cita supera las {citations.MAX_QUOTE_WORDS} palabras.",
    "quote_truncated": "La cita empieza o termina a mitad de una frase de la fuente.",
    "unquoted_source": "Texto copiado de una fuente sin comillas ni firma.",
    "truncated_paragraph": "El párrafo termina con una frase a medias.",
}

PARAPHRASE_PROMPT = """Decide si el FRAGMENTO de la fuente respalda la AFIRMACIÓN que lo cita.
Responde únicamente con JSON: {{"respaldada": true o false, "motivo": "una frase"}}.
Es false si el fragmento no dice eso, aunque la afirmación sea verdadera según otros textos.

AFIRMACIÓN:
{claim}

FRAGMENTO [{tag}]:
{source}"""


class CitationAuditor:
    """Comprueba cada cita y firma de una lección contra el texto del corpus indexado."""

    _corpus_cache: Optional[Tuple[int, citations.Corpus]] = None

    @classmethod
    def load_corpus(cls) -> citations.Corpus:
        from app.services.rag_service import rag_service

        size = rag_service.collection.count()
        if cls._corpus_cache is None or cls._corpus_cache[0] != size:
            data = rag_service.collection.get(include=["documents", "metadatas"])
            corpus = citations.Corpus(
                (m.get("signature", ""), d) for d, m in zip(data["documents"], data["metadatas"]))
            cls._corpus_cache = (size, corpus)
        return cls._corpus_cache[1]

    @staticmethod
    def _claim_around(text: str, start: int, end: int) -> str:
        """Oración completa que contiene la firma suelta, sin las firmas."""
        before = text[:start].rsplit("\n\n", 1)[-1].rstrip(" (")
        after = text[end:].split("\n\n", 1)[0].lstrip(" )")
        # Firma colocada después del punto: la oración es la anterior.
        closed = before.endswith((".", "!", "?"))
        head = re.split(r"(?<=[.!?])\s+", before)[-1]
        tail = "" if closed else re.split(r"(?<=[.!?])\s+", after, maxsplit=1)[0]
        claim = citations.TAG_RE.sub("", f"{head} {tail}")
        return re.sub(r"\s+([.,;:!?])", r"\1", re.sub(r"\s+", " ", claim)).strip()

    @classmethod
    def audit_lesson_citations(
        cls, text: str, corpus: Optional[citations.Corpus] = None
    ) -> Tuple[bool, List[Dict[str, Any]], str]:
        """Comprobación determinista. Las paráfrasis quedan en REVIEW (ver audit_with_paraphrases)."""
        extracted = citations.extract(text)
        corpus = corpus or cls.load_corpus()
        results = []
        for item in extracted:
            verdict = citations.check(item, corpus)
            status = verdict["status"]
            found = verdict["found_in"]
            signature = f"[{found.strip('[]')}]" if found else None
            entry = {
                "start": item.start,
                "quote": item.quote or "",
                "claim": cls._claim_around(text, item.start, item.end) if item.quote is None else None,
                "author": item.tag or "Sin firma",
                "explicit_signature": f"[{item.tag}]" if item.tag else None,
                "check": status,
                "verified": status in ("verified", "verified_untagged"),
                "confidence": verdict["score"] or 0.0,
                "suggested_signature": signature,
                "status": "FAIL" if status in ERRORS else "REVIEW" if status == "tag_only" else "PASS",
            }
            if status in ERRORS:
                entry["error"] = ERRORS[status]
            results.append(entry)
        cls._add_integrity(text, corpus, results)
        return cls._verdict(results)

    @staticmethod
    def _add_integrity(text: str, corpus: citations.Corpus, results: List[Dict[str, Any]]) -> None:
        """Marca las citas cortadas o largas y añade el texto copiado o inacabado."""
        by_start = {r["start"]: r for r in results}
        for code, item in citations.integrity_problems(text, corpus):
            entry = by_start.get(item.start) if code.startswith("quote_") else None
            if entry and entry["status"] == "FAIL":
                continue  # ya está rechazada por otro motivo
            if not entry:
                entry = {"start": item.start, "quote": item.quote, "claim": None, "author": "Sin firma",
                         "explicit_signature": None, "confidence": 0.0, "suggested_signature": None}
                results.append(entry)
            entry.update(check=code, status="FAIL", verified=False, error=ERRORS[code])
        results.sort(key=lambda r: r["start"])

    @classmethod
    async def audit_with_paraphrases(
        cls, text: str, judge: Judge, corpus: Optional[citations.Corpus] = None
    ) -> Tuple[bool, List[Dict[str, Any]], str]:
        """Auditoría completa: además pide al juez revisar cada paráfrasis con firma."""
        corpus = corpus or cls.load_corpus()
        _, results, _ = cls.audit_lesson_citations(text, corpus=corpus)
        for entry in results:
            if entry["status"] != "REVIEW":
                continue
            tag = entry["explicit_signature"]
            answer = await judge(PARAPHRASE_PROMPT.format(
                claim=entry["claim"], tag=tag.strip("[]"), source=cls._source_text(corpus, tag)))
            supported, reason = cls._parse_judgement(answer)
            entry["status"] = "PASS" if supported else "FAIL"
            entry["verified"] = supported
            if not supported:
                entry["error"] = f"Paráfrasis no respaldada por {tag}: {reason}"
        return cls._verdict(results)

    @staticmethod
    def _source_text(corpus: citations.Corpus, tag: str) -> str:
        return corpus.original_text(tag)[:6000]

    @staticmethod
    def _parse_judgement(answer: str) -> Tuple[bool, str]:
        """El modelo a veces devuelve JSON mal formado: se lee el campo, no el documento."""
        verdict = re.search(r'\{\s*"respaldada"\s*:\s*(true|false)\b', answer)
        if not verdict:
            return False, "El revisor no devolvió un veredicto legible."
        reason = re.search(r'"motivo"\s*:\s*"?(.*?)"?\s*\}', answer, re.DOTALL)
        return verdict.group(1) == "true", reason.group(1) if reason else ""

    @classmethod
    def _verdict(cls, results: List[Dict[str, Any]]) -> Tuple[bool, List[Dict[str, Any]], str]:
        failed = sum(r["status"] == "FAIL" for r in results)
        passed = sum(r["status"] == "PASS" for r in results)
        pending = sum(r["status"] == "REVIEW" for r in results)
        required = settings.MIN_VERIFIED_CITATIONS
        # Las paráfrasis pendientes aún pueden verificarse en la auditoría completa.
        approved = failed == 0 and passed + pending >= required

        lines = [f"📊 REPORTE DE AUDITORÍA FÁCTICA: {passed} verificadas, {failed} rechazadas, "
                 f"{pending} paráfrasis por revisar (mínimo de verificadas: {required})."]
        for index, r in enumerate(results, 1):
            icon = {"PASS": "✅ PASS", "FAIL": "❌ FAIL", "REVIEW": "🔎 REVISAR"}[r["status"]]
            excerpt = (r["quote"] or r["claim"] or "")[:200]
            lines.append(f"{index}. {icon} {r['explicit_signature'] or '(sin firma)'}: \"{excerpt}\"")
            if r["status"] == "FAIL":
                hint = f" Firma correcta: {r['suggested_signature']}." if r["check"] == "tag_mismatch" else ""
                lines.append(f"   Problema: {r['error']}{hint}")
        return approved, results, "\n".join(lines)
