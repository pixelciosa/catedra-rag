import pytest

from app.harness.linter import MarkdownLinter

TITLES = {
    "I": "INTRODUCCIÓN", "II": "NÚCLEO TEÓRICO", "III": "ANÁLISIS",
    "IV": "CASOS PRÁCTICOS Y DEBATE", "V": "CONCLUSIÓN Y TAREA",
}
GOOD = [("I", "0 - 15"), ("II", "15 - 45"), ("III", "45 - 70"), ("IV", "70 - 80"), ("V", "80 - 90")]


def lesson(blocks):
    parts = ["# TEMA 8"]
    for numeral, minutes in blocks:
        time = f" (Minutos {minutes})" if minutes else ""
        parts.append(f"## {numeral}. {TITLES[numeral]}{time}\n\nTexto del bloque.")
    return "\n\n".join(parts)


def codes(blocks):
    return {v["code"] for v in MarkdownLinter.validate(lesson(blocks))[1]}


def test_ordered_blocks_with_contiguous_minutes_pass():
    assert codes(GOOD) == set()


def test_duplicated_and_unordered_blocks_like_theme_8():
    found = codes(GOOD[:3] + [("V", "85 - 90")] + GOOD[3:])
    assert {"ERR_BLOCK_ORDER", "ERR_DUPLICATE_BLOCK", "ERR_BLOCK_OVERLAP"} <= found


def test_skipped_numeral():
    assert codes(GOOD[:2] + GOOD[3:]) == {"ERR_BLOCK_ORDER"}


@pytest.mark.parametrize("minutes", ["40 - 70", "20 - 30", "0 - 90"])
def test_overlapping_minutes(minutes):
    assert codes(GOOD[:2] + [("III", minutes)] + GOOD[3:]) == {"ERR_BLOCK_OVERLAP"}


@pytest.mark.parametrize("minutes", ["", "70 - 45", "45 - 45"])
def test_missing_or_inverted_minutes(minutes):
    assert codes(GOOD[:2] + [("III", minutes)] + GOOD[3:]) == {"ERR_BLOCK_MINUTES"}


def test_unnumbered_block():
    text = lesson(GOOD) + "\n\n## NOTA FINAL (Minutos 90 - 95)\n\nTexto."
    assert [v["code"] for v in MarkdownLinter.validate(text)[1]] == ["ERR_BLOCK_UNNUMBERED"]


def test_bold_headers_and_escaped_dash_are_understood():
    text = lesson(GOOD).replace("## I. INTRODUCCIÓN (Minutos 0 - 15)", "## **I. INTRODUCCIÓN (Minutos 0 \\- 15)**")
    assert MarkdownLinter.validate(text)[0]
