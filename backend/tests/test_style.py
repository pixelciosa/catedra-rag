from app.services import style

HEAD = "## II. NÚCLEO (Minutos 15 - 45)"


def lesson(body, head=HEAD):
    return f"# TEMA 8\n\n{head}\n\n{body}\n"


def codes(text):
    return [w["code"] for w in style.warnings(text) if w["code"] != "WARN_LENGTH"]


def test_block_budget_is_proportional_to_minutes():
    assert style.block_budget("## I. X (Minutos 0 - 15)") == 6333
    assert style.block_budget("## IV. X (Minutos 70 - 80)") == 4222
    assert style.block_budget("## Sin minutaje") is None


def test_lesson_and_block_length_are_reported():
    found = [w["message"] for w in style.warnings(lesson("Corto.")) if w["code"] == "WARN_LENGTH"]
    assert len(found) == 2 and "II" in found[1]


def test_debemos_at_most_once_per_block():
    assert codes(lesson("Debemos mirar. Luego actuamos.")) == []
    assert codes(lesson("Debemos mirar.\n\nAhora debemos actuar.")) == ["WARN_TIC"]


def test_long_paragraphs():
    assert codes(lesson("palabra " * 90 + ".")) == ["WARN_LONG_PARAGRAPH"]


def test_own_sentences_repeated_but_not_quotes():
    sentence = "¿Qué sucede con la libertad cuando ya no hay nada que resistir?"
    assert codes(lesson(f"{sentence}\n\nOtra idea.\n\n{sentence}")) == ["WARN_REPEATED_SENTENCE"]
    quote = '"El problema de lograr que la gente ame su servidumbre es el más importante."'
    assert codes(lesson(f"{quote}\n\nOtra idea.\n\n{quote}")) == []


def test_character_must_be_introduced_the_first_time():
    bare = lesson("Note la precisión del diagnóstico: Mustafá Mond lo explica.")
    assert codes(bare) == ["WARN_UNPRESENTED_CHARACTER"]
    for intro in ("Mustafá Mond, personaje de Huxley, lo explica.",
                  "En la novela, Mond es el Interventor Mundial.",
                  "En Un mundo feliz, Mond lo explica."):
        assert codes(lesson(f"{intro}\n\nDespués Mond calla.")) == []


def test_measure_summarises_the_lesson():
    m = style.measure(lesson("Debemos mirar a Mond."))
    assert m["debemos"] == 1 and m["unpresented_characters"] == 1 and list(m["block_chars"]) == ["II"]
