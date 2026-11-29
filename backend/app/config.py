import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

# Directorio raíz del proyecto
# Fuera de Docker se deduce de la ubicación de este archivo (<raíz>/backend/app/config.py).
# Dentro del contenedor el código vive en /app/app, así que esa cuenta daría "/":
# docker-compose define CATEDRA_ROOT=/app para corregirlo.
ROOT_DIR = Path(os.getenv("CATEDRA_ROOT") or Path(__file__).resolve().parent.parent.parent)

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        extra="allow"
    )

    PROJECT_NAME: str = "Cátedra-AI-Lesson-Engine"
    VERSION: str = "1.0.0"
    
    BASE_DIR: Path = ROOT_DIR
    
    # NVIDIA NIM LLM
    NVIDIA_API_KEY: str = ""
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    LLM_MODEL: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"
    
    # Los modelos de razonamiento pueden devolver la respuesta vacía si "piensan";
    # None = no enviar el parámetro (modelos que no lo admiten).
    LLM_ENABLE_THINKING: Optional[bool] = False
    # Precios de referencia (USD por millón de tokens) para estimar costo
    LLM_PRICE_INPUT_PER_MTOK: Optional[float] = None
    LLM_PRICE_OUTPUT_PER_MTOK: Optional[float] = None

    # Embeddings: "e5" (multilingüe) o "minilm" (por defecto de Chroma)
    EMBEDDING_PROVIDER: str = "e5"
    EMBEDDING_MODEL_DIR: Path = Path.home() / ".cache" / "catedra" / "multilingual-e5-small"

    # Harness
    MAX_RETRY_LOOPS: int = 3
    # Citas verificadas que necesita una lección para aprobar la auditoría
    MIN_VERIFIED_CITATIONS: int = 3
    
    # Directorios
    KNOWLEDGE_BASE_DIR: Path = ROOT_DIR / "knowledge_base"
    PDF_DIR: Path = ROOT_DIR / "knowledge_base" / "pdf"
    TRANSCRIPTS_DIR: Path = ROOT_DIR / "knowledge_base" / "transcripts"
    INDEX_DIR: Path = ROOT_DIR / "knowledge_base" / "index"
    LESSONS_DIR: Path = ROOT_DIR / "lessons"
    DRAFTS_DIR: Path = ROOT_DIR / "lessons" / "drafts"
    PUBLISHED_DIR: Path = ROOT_DIR / "lessons" / "published"
    LOGS_DIR: Path = ROOT_DIR / "logs"
    CONFIG_DIR: Path = ROOT_DIR / "config"

settings = Settings()
