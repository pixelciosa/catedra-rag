"""Detecta texto degenerado: listas de palabras sin sintaxis o palabras pegadas."""
import re

WINDOW = 60
# En prosa española normal, más de un tercio de las palabras son estas.
FUNCTION_WORDS = frozenset(
    "de la el en y a que los las un una del se por con su para al lo como no es más o pero "
    "sus le ya este esta entre cuando sin sobre ser son nos ni sino también donde desde "
    "ha muy porque qué esa ese si".split())
MIN_FUNCTION_SHARE = 0.20
MAX_WORD_LENGTH = 28
MAX_DEGENERATE_SHARE = 0.10


def degenerate_share(text: str) -> float:
    """Fracción (0-1) de ventanas de 60 palabras que no parecen prosa en español."""
    # Fuera encabezados y firmas, que no son prosa.
    prose = re.sub(r"^#.*$|\[[^\[\]\n]*\]", " ", text, flags=re.MULTILINE)
    words = [w.strip(".,;:!?¡¿()\"'*«»“”—-").lower() for w in prose.split()]
    words = [w for w in words if w]
    if not words:
        return 0.0
    windows = [words[i:i + WINDOW] for i in range(0, len(words), WINDOW)]
    if len(windows) > 1 and len(windows[-1]) < WINDOW // 2:
        windows.pop()

    def broken(window):
        share = sum(w in FUNCTION_WORDS for w in window) / len(window)
        glued = sum(len(w) > MAX_WORD_LENGTH for w in window)
        return share < MIN_FUNCTION_SHARE or glued >= 2

    return round(sum(map(broken, windows)) / len(windows), 3)
