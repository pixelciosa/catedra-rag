import asyncio

from app.agents import outline
from app.agents.lecturer import LECTURER_SYSTEM_PROMPT, LecturerAgent
from app.harness.review import review_block
from app.services import citations, quote_bank

SOMA = "Siempre hay el soma para calmar nuestra ira y hacernos pacientes."
HAPPY = "El problema de la felicidad es lograr que la gente ame su servidumbre."
BANK = [quote_bank.Quote("C1", SOMA, "[Huxley_Mundo_Pag1]", "Aldous Huxley", "Un mundo feliz"),
        quote_bank.Quote("C2", HAPPY, "[Huxley_Mundo_Pag2]", "Aldous Huxley", "Un mundo feliz")]
OUTLINE = """BLOQUE I
TESIS: El placer gobierna mejor que el miedo.
CONCEPTOS: Servidumbre feliz
CITAS: C2, C9
**BLOQUE II**
TESIS: El soma anestesia.
CITAS: C2, C1
RETOMA: C2 - para contrastar placer y calma
APARTADO: La calma | el soma como infraestructura
BLOQUE III
TESIS: Sin dolor no hay carácter.
RETOMA: C2 - otra vez
"""


def test_outline_gives_each_quote_to_one_block_and_allows_one_retake():
    plans = outline.parse(OUTLINE, ["I", "II", "III"], ["C1", "C2"], [])
    assert [p.quotes for p in plans] == [["C2"], ["C1"], []]
    assert plans[1].retake == ("C2", "para contrastar placer y calma")
    assert plans[2].retake is None
    assert plans[1].sections == [("La calma", "el soma como infraestructura")]
    assert plans[0].thesis == "El placer gobierna mejor que el miedo."


def test_without_a_readable_outline_the_code_distributes():
    plans = outline.parse("no sé", ["I", "II"], ["C1", "C2"], ["Soma", "Castas", "Hipnopedia"])
    assert [p.quotes for p in plans] == [["C1"], ["C2"]]
    assert "Soma, Hipnopedia" in plans[0].notes and "Castas" in plans[1].notes


def draft(monkeypatch, review=None, answers=None):
    # El texto de relleno basta para no contar como parte corta.
    agent = LecturerAgent()
    prompts = []

    async def generate(prompt, context=None):
        prompts.append(prompt)
        if "SECCIÓN ESPECÍFICA" not in prompt:
            return OUTLINE
        header = prompt.split("SECCIÓN ESPECÍFICA A REDACTAR AHORA:\n")[1].split("\n")[0]
        body = answers.pop(0) if answers else "Es el cuerpo de la parte del bloque. " * 120
        return f"{header}\n\n{body}"

    monkeypatch.setattr(agent, "generate_response", generate)
    lesson = asyncio.run(agent.draft_lesson(8, "Huxley", ["Soma"], "contexto", quotes=BANK, review=review))
    return lesson, prompts


def test_each_block_receives_only_its_part(monkeypatch):
    _, prompts = draft(monkeypatch)
    first = prompts[1]
    second = next(p for p in prompts[1:] if "PERTENECE AL BLOQUE: ## II." in p)
    assert HAPPY in first and SOMA not in first
    assert "El soma anestesia" not in first
    block_two = [p for p in prompts if "PERTENECE AL BLOQUE: ## II." in p]
    assert SOMA in second and "PUEDES RETOMAR" in block_two[-1] and "PUEDES RETOMAR" not in second
    assert "El placer gobierna mejor" in second.split("YA TRATADO")[1].split("ÚLTIMO PÁRRAFO")[0]
    assert len(block_two) >= 3 and "al menos 3" in first
    assert "Mustafá Mond (novela «Un mundo feliz»" in first


def test_a_failing_block_is_rewritten_with_the_reasons(monkeypatch):
    def review(block, previous):
        return [{"blocking": False, "message": "demasiados debemos"}] if "mala" in block else []

    lesson, prompts = draft(monkeypatch, review, ["El texto de la parte mala.", "El texto de la parte buena."])
    assert "parte buena" in lesson and "parte mala" not in lesson
    assert "demasiados debemos" in prompts[2]


def test_a_short_part_is_asked_to_grow(monkeypatch):
    lesson, prompts = draft(monkeypatch, lambda *a: [], ["Es la versión corta de la parte."])
    assert "versión corta" not in lesson and "Quedó corta" in prompts[2]


def test_long_blocks_are_written_in_parts_with_their_own_headings(monkeypatch):
    lesson, prompts = draft(monkeypatch)
    assert lesson.count("\n## ") == 5 and "\n### " in lesson
    assert len(prompts) > 10


def test_the_best_attempt_is_kept(monkeypatch):
    def review(block, previous):
        count = block.count("fallo")
        return [{"blocking": count > 1, "message": "x"}] if count else []

    lesson, _ = draft(monkeypatch, review, ["El de la fallo y el fallo.", "Es el de un solo fallo.", "El de la fallo y el fallo."])
    assert "un solo fallo" in lesson


def test_review_separates_integrity_from_style():
    corpus = citations.Corpus([("[Huxley_Mundo_Pag1]", SOMA)])
    previous = f'## I. A (Minutos 0 - 15)\n\n"{SOMA}" [Huxley_Mundo_Pag1]'
    block = f'## II. B (Minutos 15 - 45)\n\nDebemos ver. Debemos oír.\n\n"{SOMA}" [Huxley_Mundo_Pag1]'
    problems = review_block(block, previous, corpus)
    assert [p["blocking"] for p in problems].count(True) == 1
    assert any("debemos" in p["message"] for p in problems if not p["blocking"])


def test_prompt_no_longer_pushes_to_repeat():
    for phrase in ("exhaustiv", "cada uno de los Conceptos Claves", "Extensión profunda"):
        assert phrase not in LECTURER_SYSTEM_PROMPT


def test_echoed_paragraphs_and_stray_minutes_are_removed(monkeypatch):
    echo = "Es la pregunta que les dejo a todos antes de seguir con la clase de hoy."
    part = "Es el cuerpo de la parte del bloque. " * 120
    lesson, _ = draft(monkeypatch, None, [f"{part}\n\n{echo}", f"{echo}\n\nEs la idea nueva de esta parte. (Minutos 0 - 15)"])
    assert lesson.count(echo) == 1
    assert "idea nueva de esta parte." in lesson and "parte. (Minutos" not in lesson
