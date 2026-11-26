import json
import re
from pathlib import Path
from typing import Optional, List
from app.config import settings

def get_topic_metadata_path(topic_number: int) -> Path:
    return settings.DRAFTS_DIR / f"tema_{topic_number:02d}_metadata.json"

def load_topic_metadata(topic_number: int) -> dict:
    meta_path = get_topic_metadata_path(topic_number)
    if meta_path.exists():
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"format_valid": False, "fact_valid": False}

def save_topic_metadata(topic_number: int, format_valid: bool, fact_valid: bool):
    meta_path = get_topic_metadata_path(topic_number)
    settings.DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({"format_valid": format_valid, "fact_valid": fact_valid}, f)

def extract_topic_number_from_text(text: str) -> Optional[int]:
    # Buscar "TEMA X" o "TEMA XX"
    match = re.search(r'TEMA\s*(\d+)', text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None

def extract_key_concepts_for_theme(theme_number: int) -> List[str]:
    """Extrae dinámicamente los Conceptos Claves para un tema específico desde el archivo TEMARIO.md."""
    temario_path = settings.BASE_DIR / "TEMARIO.md"
    if not temario_path.exists():
        return []
    try:
        with open(temario_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Buscar el bloque del tema específico hasta el siguiente tema o módulo
        pattern = rf"(#### Tema\s+{theme_number}:.*?)(\n#### Tema\s+|\n### MÓDULO|$)"
        match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
        if match:
            section_text = match.group(1)
            concept_match = re.search(r"Conceptos\s+Claves?:\s*(.*)", section_text, re.IGNORECASE)
            if concept_match:
                concepts_line = concept_match.group(1).strip()
                # Limpiar viñetas, asteriscos y dividir por comas/puntos
                concepts_line = re.sub(r'[\*\.\_\`]', '', concepts_line)
                concepts = [c.strip() for c in re.split(r'[,;]', concepts_line)]
                return [c for c in concepts if c]
    except Exception:
        pass
    return []
