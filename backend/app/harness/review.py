"""Revisión de un bloque recién redactado, antes de aceptarlo."""
from typing import Dict, List

from app.harness.auditor import CitationAuditor
from app.services import citations, style

REUSE_MESSAGES = {
    "unacknowledged": "Repites una cita sin decir que vuelves sobre ella",
    "overused": "Usas una cita por tercera vez",
    "false_recall": "Presentas como ya vista una cita nueva",
}


def review_block(block: str, previous: str, corpus: citations.Corpus) -> List[Dict[str, object]]:
    """Problemas del bloque: los que impiden publicar (`blocking`) y los avisos de estilo."""
    problems: List[Dict[str, object]] = []
    block = citations.restore_signed_quotes(block, lambda: corpus)  # el arnés lo hará igual
    _, results, _ = CitationAuditor.audit_lesson_citations(block, corpus=corpus)
    for r in results:
        if r["status"] == "FAIL":
            excerpt = (r["quote"] or r["claim"] or "")[:90]
            problems.append({"blocking": True, "message": f"{r['error']} «{excerpt}»"})
    whole = f"{previous}\n\n{block}"
    for c in citations.citation_reuse_problems(whole):
        if c.start >= len(previous):
            problems.append({"blocking": True, "message": f"{REUSE_MESSAGES[c.problem]}: «{c.quote[:90]}»"})
    # La extensión la controla quien redacta, que sabe cuánto pidió para cada parte.
    problems += [{"blocking": False, "message": w["message"]}
                 for w in style.block_warnings(block, previous) if w["code"] != "WARN_LENGTH"]
    return problems
