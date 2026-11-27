"""Corrección dirigida: solo se reescriben los párrafos con citas rechazadas."""
import re
from typing import Any, Awaitable, Callable, Dict, List

from app.services.citations import Citation, comment_follows

Rewrite = Callable[[str], Awaitable[str]]

REPAIR_PROMPT = """Reescribe el PÁRRAFO de una lección corrigiendo las citas rechazadas.

Para cada cita rechazada elige una opción:
a) sustituirla por una frase copiada literalmente de los FRAGMENTOS del contexto, seguida de la firma de ese fragmento; o
b) quitar las comillas y la firma y exponer la idea como reflexión propia, sin atribuirla a ninguna fuente.

Una cita debe ser una frase completa de la fuente, de hasta 60 palabras, entre comillas y con su firma.
El texto copiado sin comillas se sustituye por una cita así o se explica con tus palabras.
Una frase cortada se completa con tus palabras o se elimina.

No añadas otras citas ni firmas. Conserva el resto del párrafo, su extensión y su tono.
Devuelve únicamente el párrafo reescrito.

CITAS RECHAZADAS:
{problems}

PÁRRAFO:
{paragraph}"""


REUSE_INSTRUCTIONS = {
    "unacknowledged": """El fragmento repite una cita que ya apareció antes, sin decirlo. Elige una opción:
a) si la cita aporta algo nuevo aquí, consérvala con su firma, di expresamente que vuelve sobre ella y explica para qué la retoma; o
b) quita la cita y su firma, y desarrolla la idea con tus propias palabras, sin comillas.""",
    "overused": """La cita ya se usó dos veces y no puede aparecer una tercera.
Quita la cita y su firma, y desarrolla la idea con tus propias palabras, sin comillas.
Quita también las alusiones a «esta cita» o «esta frase» y fórmulas como «como ya citamos».""",
    "false_recall": """El fragmento presenta la cita como ya vista, pero aparece por primera vez en la lección.
Conserva la cita y su firma, y preséntala como nueva: elimina toda alusión a haberla citado, leído o estudiado antes.""",
}

REUSE_PROMPT = """Corrige el uso de una cita en este FRAGMENTO de una lección.

{instruction}

No añadas otras citas, firmas ni encabezados. Conserva el resto del texto, su extensión y su tono.
Devuelve únicamente el fragmento reescrito.

CITA:
{quote}

FRAGMENTO:
{fragment}"""


async def repair_repeated_quotes(text: str, repeats: List[Citation], rewrite: Rewrite) -> str:
    """Reescribe cada cita mal reutilizada junto con el párrafo que la presenta."""
    # De atrás hacia delante: los cambios no desplazan las citas pendientes.
    limit = len(text)
    for repeat in sorted(repeats, key=lambda r: -r.start):
        start = text.rfind("\n\n", 0, repeat.start) + 2 if "\n\n" in text[:repeat.start] else 0
        if repeat.start - start < 40 and start >= 2:
            previous = text.rfind("\n\n", 0, start - 2) + 2 if "\n\n" in text[:start - 2] else 0
            if not text[previous:].startswith("#"):
                start = previous
        end = text.find("\n\n", repeat.end)
        end = len(text) if end < 0 else end
        if comment_follows(text, repeat):
            following = text.find("\n\n", end + 2)
            end = len(text) if following < 0 else following
        if end > limit:  # dos repeticiones en el mismo fragmento: ya se reescribió
            continue
        fragment = text[start:end]
        answer = (await rewrite(REUSE_PROMPT.format(
            instruction=REUSE_INSTRUCTIONS[repeat.problem], quote=repeat.quote, fragment=fragment))).strip()
        # Un error del modelo, o una respuesta con encabezados, nunca reemplaza contenido.
        if answer and not answer.startswith("[ERROR") and not re.search(r"(?m)^#", answer):
            text = text[:start] + answer + text[end:]
            limit = start
    return text


def fix_signatures(text: str, results: List[Dict[str, Any]]) -> str:
    """Sin LLM: si la cita es auténtica y solo la firma es errónea, pone la firma correcta."""
    for r in sorted(results, key=lambda r: -r["start"]):
        if r["check"] != "tag_mismatch" or not r["suggested_signature"]:
            continue
        position = text.find(r["explicit_signature"], r["start"])
        if position >= 0:
            end = position + len(r["explicit_signature"])
            text = text[:position] + r["suggested_signature"] + text[end:]
    return text


async def repair_paragraphs(text: str, results: List[Dict[str, Any]], rewrite: Rewrite) -> str:
    failed = [r for r in results if r["status"] == "FAIL" and r["check"] != "tag_mismatch"]
    mismatched = [r for r in results if r["check"] == "tag_mismatch"]
    paragraphs = text.split("\n\n")

    offsets, position = [], 0
    for paragraph in paragraphs:
        offsets.append((position, position + len(paragraph)))
        position += len(paragraph) + 2

    for index, (start, end) in enumerate(offsets):
        problems = [r for r in failed if start <= r["start"] <= end]
        if not problems:
            continue
        listing = "\n".join(
            f"- {r['explicit_signature'] or '(sin firma)'} \"{r['quote'] or r['claim']}\": {r['error']}"
            for r in problems)
        answer = (await rewrite(REPAIR_PROMPT.format(problems=listing, paragraph=paragraphs[index]))).strip()
        # Un error del modelo nunca reemplaza contenido de la lección.
        if answer and not answer.startswith("[ERROR"):
            paragraphs[index] = answer

    repaired = "\n\n".join(paragraphs)
    if mismatched:
        # Los desplazamientos cambiaron: se corrige sobre el texto nuevo buscando cada cita.
        shifted = []
        for r in mismatched:
            where = repaired.find(r["quote"])
            if where >= 0:
                shifted.append({**r, "start": where})
        repaired = fix_signatures(repaired, shifted)
    return repaired
