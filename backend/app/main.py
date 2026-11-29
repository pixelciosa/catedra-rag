import os
import json
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks, Path as PathParam
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import settings
from app.agents.orchestrator import orchestrator
from app.agents.knowledge_mgr import KnowledgeManagerAgent
from app.services.preapproved_parser import PreapprovedLessonsParser
from app.harness.linter import MarkdownLinter
from app.harness.auditor import CitationAuditor
from app.services import style
from app.services.metadata import save_topic_metadata
from app.harness.engine import harness_engine

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Motor de Orquestación y Harness Engineering para Lecciones de Filosofía y Ética de la IA."
)

# CORS para permitir conexión desde el frontend Vite
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Modelos Pydantic para peticiones
class GenerateLessonRequest(BaseModel):
    theme_number: int
    theme_title: str
    subtopics: List[str]

class ValidateTextRequest(BaseModel):
    markdown_text: str

class SaveDraftRequest(BaseModel):
    content: str = Field(pattern=r"\S")  # un texto vacío borraría el borrador

class PublishLessonRequest(BaseModel):
    theme_number: int
    theme_slug: str = Field(pattern=r"^[A-Za-z0-9_-]{1,120}$")
    content: str
    version: str = Field(default="v1.0.0", pattern=r"^v\d+\.\d+\.\d+$")
    summary: str = "Aprobada por el usuario"

def _with_warnings(format_summary: str, content: str):
    """Añade los avisos de estilo al informe de formato, sin afectar al veredicto."""
    warnings = style.warnings(content)
    return "\n\n".join(filter(None, [format_summary, style.report(warnings)])), warnings

def _build_lesson_response(topic_number: int, content: str, is_published: bool = False, filename: str = "") -> Dict[str, Any]:
    format_valid, format_violations = MarkdownLinter.validate(content)
    format_summary = MarkdownLinter.get_summary_report(format_violations)
    fact_valid, citation_results, fact_summary = CitationAuditor.audit_lesson_citations(content)
    format_summary, warnings = _with_warnings(format_summary, content)
    
    return {
        "warnings": warnings,
        "topic_number": topic_number,
        "content": content,
        "filename": filename,
        "is_published": is_published,
        "char_count": len(content),
        "line_count": len(content.splitlines()),
        "word_count": len(content.split()) if content.strip() else 0,
        "format_valid": format_valid,
        "format_violations": format_violations,
        "format_summary": format_summary,
        "fact_valid": fact_valid,
        "citation_results": citation_results,
        "fact_summary": fact_summary,
        "can_publish": format_valid and fact_valid
    }

@app.get("/api/health")
def health_check():
    has_api_key = bool(settings.NVIDIA_API_KEY or os.getenv("NVIDIA_API_KEY"))
    return {
        "status": "ONLINE",
        "app": settings.PROJECT_NAME,
        "model": os.getenv("LLM_MODEL") or settings.LLM_MODEL,
        "provider": "NVIDIA NIM",
        "has_api_key": has_api_key
    }

@app.get("/api/temario")
def get_temario():
    temario_path = settings.BASE_DIR / "TEMARIO.md"
    if not temario_path.exists():
        raise HTTPException(status_code=404, detail="TEMARIO.md no encontrado.")
    with open(temario_path, "r", encoding="utf-8") as f:
        return {"raw_markdown": f.read()}

@app.get("/api/catalog")
def get_catalog():
    catalog_path = settings.BASE_DIR / "SOURCES_CATALOG.md"
    if not catalog_path.exists():
        return {"raw_markdown": "# Catálogo vacío. Ejecute la ingestión de fuentes."}
    with open(catalog_path, "r", encoding="utf-8") as f:
        return {"raw_markdown": f.read()}

@app.post("/api/ingest")
def trigger_ingestion():
    result = orchestrator.run_ingestion()
    return result

def _current_publication(topic_number: int) -> Optional[Path]:
    """Última versión publicada del tema, salvo que el borrador se haya guardado después."""
    published = sorted(settings.PUBLISHED_DIR.glob(f"tema_{topic_number:02d}_*.md"))
    if not published:
        return None
    draft = settings.DRAFTS_DIR / f"tema_{topic_number:02d}_borrador.md"
    if draft.exists() and draft.stat().st_mtime > published[-1].stat().st_mtime:
        return None
    return published[-1]

@app.get("/api/lessons/status")
def get_all_topics_status():
    """Devuelve el estado dinámico y determinista de los 16 temas del curso usando caché de metadatos ligera."""
    from app.services.metadata import load_topic_metadata
    statuses = {}
    
    # Asegurar calentamiento de cache/borradores de temas pre-aprobados 1 vez
    try:
        PreapprovedLessonsParser.parse_all()
    except Exception:
        pass
        
    for topic_num in range(1, 17):
        # 1. Comprobar si está publicada
        latest = _current_publication(topic_num)
        if latest:
            statuses[topic_num] = {
                "label": "PUBLICADA",
                "className": "badge-published",
                "filename": latest.name
            }
            continue
            
        # 2. Comprobar si existe borrador
        draft_file = settings.DRAFTS_DIR / f"tema_{topic_num:02d}_borrador.md"
        if draft_file.exists():
            meta = load_topic_metadata(topic_num)
            format_valid = meta.get("format_valid", False)
            fact_valid = meta.get("fact_valid", False)
            
            if format_valid and fact_valid:
                statuses[topic_num] = {
                    "label": "APROBADA",
                    "className": "badge-success",
                    "filename": draft_file.name
                }
            else:
                statuses[topic_num] = {
                    "label": "EN REVISIÓN",
                    "className": "badge-warning",
                    "filename": draft_file.name
                }
            continue
            
        # 3. Comprobar si es lección pre-aprobada (Temas 1-6) sin borrador en disco pero parseada
        try:
            preapproved = PreapprovedLessonsParser.parse_all()
            if topic_num in preapproved:
                p = preapproved[topic_num]
                if p.get("format_valid") and p.get("fact_valid"):
                    statuses[topic_num] = {
                        "label": "APROBADA",
                        "className": "badge-success",
                        "filename": "preapproved"
                    }
                else:
                    statuses[topic_num] = {
                        "label": "EN REVISIÓN",
                        "className": "badge-warning",
                        "filename": "preapproved"
                    }
                continue
        except Exception:
            pass
            
        # 4. Pendiente
        statuses[topic_num] = {
            "label": "PENDIENTE",
            "className": "badge-pending",
            "filename": None
        }
        
    return statuses

@app.get("/api/lessons/preapproved")
def get_all_preapproved():
    """Devuelve los 6 temas parseados y auditados desde WIP Lecciones pre aprobadas.md."""
    try:
        lessons = PreapprovedLessonsParser.parse_all()
        return lessons
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/lessons/preapproved/{topic_number}")
def get_preapproved_topic(topic_number: int):
    """Devuelve el texto exacto y auditoría de un tema pre-aprobado específico (1 a 6)."""
    try:
        lessons = PreapprovedLessonsParser.parse_all()
        if topic_number not in lessons:
            raise HTTPException(status_code=404, detail=f"El tema {topic_number} no se encuentra en las lecciones pre-aprobadas (disponibles: 1 a 6).")
        return lessons[topic_number]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/lessons/active/{topic_number}")
def get_active_lesson(topic_number: int):
    """Devuelve la lección activa más reciente (publicada, borrador o pre-aprobada) para el tema solicitado."""
    # 1. Buscar en published
    latest = _current_publication(topic_number)
    if latest:
        with open(latest, "r", encoding="utf-8") as f:
            content = f.read()
        return _build_lesson_response(topic_number, content, is_published=True, filename=latest.name)
        
    # 2. Buscar en drafts
    draft_file = settings.DRAFTS_DIR / f"tema_{topic_number:02d}_borrador.md"
    if draft_file.exists():
        with open(draft_file, "r", encoding="utf-8") as f:
            content = f.read()
        return _build_lesson_response(topic_number, content, is_published=False, filename=draft_file.name)
        
    # 3. Buscar en preapproved
    if 1 <= topic_number <= 6:
        lessons = PreapprovedLessonsParser.parse_all()
        if topic_number in lessons:
            p = lessons[topic_number]
            return _build_lesson_response(topic_number, p["raw_text"], is_published=False, filename="preapproved")
            
    # 4. Fallback plantilla vacía
    return _build_lesson_response(topic_number, f"# TEMA {topic_number}\n\n(Sin contenido generado aún)")

@app.get("/api/lessons/draft/{topic_number}")
def get_draft_by_topic(topic_number: int):
    """Devuelve el borrador persistido para el tema solicitado."""
    draft_path = settings.DRAFTS_DIR / f"tema_{topic_number:02d}_borrador.md"
    if not draft_path.exists():
        raise HTTPException(status_code=404, detail=f"No hay borrador generado para el tema {topic_number}.")
    with open(draft_path, "r", encoding="utf-8") as f:
        content = f.read()
    return _build_lesson_response(topic_number, content, is_published=False, filename=draft_path.name)

@app.put("/api/lessons/draft/{topic_number}")
def save_draft(req: SaveDraftRequest, topic_number: int = PathParam(ge=1, le=16)):
    """Guarda el texto editado como borrador del tema y actualiza su estado."""
    draft_path = settings.DRAFTS_DIR / f"tema_{topic_number:02d}_borrador.md"
    response = _build_lesson_response(topic_number, req.content, filename=draft_path.name)
    settings.DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    # Escritura atómica: un fallo a mitad no deja el borrador cortado
    temporary = draft_path.with_suffix(".md.tmp")
    temporary.write_text(req.content, encoding="utf-8")
    os.replace(temporary, draft_path)
    save_topic_metadata(topic_number, response["format_valid"], response["fact_valid"])
    return response

@app.post("/api/lessons/prepopulate")
def prepopulate_preapproved():
    """Prepopula y guarda los borradores de los temas 1 a 6 en el almacenamiento del sistema."""
    try:
        lessons = PreapprovedLessonsParser.parse_all()
        results = []
        for num, data in lessons.items():
            results.append({
                "topic_number": num,
                "lines": data["line_count"],
                "chars": data["char_count"],
                "format_valid": data["format_valid"],
                "draft_path": data["draft_path"],
                "citations_count": len(data["citation_results"])
            })
        return {
            "status": "SUCCESS",
            "message": "Temas 1 a 6 prepopulados con éxito desde WIP Lecciones pre aprobadas.md",
            "topics": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/lessons/published")
def list_published():
    files = list(settings.PUBLISHED_DIR.glob("*.md"))
    return [{"filename": f.name, "path": str(f)} for f in files]

@app.get("/api/lessons/drafts")
def list_drafts():
    files = list(settings.DRAFTS_DIR.glob("*.md"))
    return [{"filename": f.name, "path": str(f)} for f in files]

@app.get("/api/lessons/read")
def read_lesson(path: str):
    """Lee una lección (.md) de borradores o publicadas; ningún otro archivo."""
    try:
        # resolve() deshace '..' y enlaces simbólicos antes de comprobar la carpeta.
        file_path = Path(path).resolve()
        allowed = file_path.suffix == ".md" and file_path.is_file() and any(
            file_path.is_relative_to(folder.resolve())
            for folder in (settings.DRAFTS_DIR, settings.PUBLISHED_DIR))
    except (OSError, ValueError):
        allowed = False
    # Misma respuesta si no existe o está fuera: no se revela qué hay en el servidor.
    if not allowed:
        raise HTTPException(status_code=404, detail="Archivo no encontrado.")
    with open(file_path, "r", encoding="utf-8") as f:
        return {"content": f.read(), "filename": file_path.name}

@app.post("/api/lessons/validate")
def validate_markdown(req: ValidateTextRequest):
    format_valid, format_violations = MarkdownLinter.validate(req.markdown_text)
    format_summary = MarkdownLinter.get_summary_report(format_violations)
    fact_valid, citation_results, fact_summary = CitationAuditor.audit_lesson_citations(req.markdown_text)
    format_summary, warnings = _with_warnings(format_summary, req.markdown_text)
    
    # Intentar guardar metadatos si se detecta número de tema
    from app.services.metadata import extract_topic_number_from_text
    topic_number = extract_topic_number_from_text(req.markdown_text)
    if topic_number:
        save_topic_metadata(topic_number, format_valid, fact_valid)
        
    return {
        "warnings": warnings,
        "format_valid": format_valid,
        "format_violations": format_violations,
        "format_summary": format_summary,
        "fact_valid": fact_valid,
        "citation_results": citation_results,
        "fact_summary": fact_summary,
        "can_publish": format_valid and fact_valid
    }

@app.post("/api/lessons/publish")
async def publish_lesson(req: PublishLessonRequest):
    # La validación se repite en el servidor: no se confía en el estado del cliente.
    format_valid, format_violations = MarkdownLinter.validate(req.content)
    fact_valid, citation_results, fact_summary = await CitationAuditor.audit_with_paraphrases(
        req.content, harness_engine.judge.generate_response)
    if not (format_valid and fact_valid):
        raise HTTPException(status_code=422, detail={
            "message": "La lección no supera las validaciones y no se publicó.",
            "format_valid": format_valid,
            "format_summary": MarkdownLinter.get_summary_report(format_violations),
            "fact_valid": fact_valid,
            "fact_summary": fact_summary,
        })
    published_path = orchestrator.publish_approved_lesson(
        theme_number=req.theme_number,
        theme_slug=req.theme_slug,
        content=req.content,
        version=req.version,
        summary=req.summary
    )
    return {
        "status": "PUBLISHED",
        "file_path": str(published_path),
        "filename": published_path.name
    }

@app.post("/api/lessons/generate")
async def generate_lesson_endpoint(req: GenerateLessonRequest):
    result = await orchestrator.generate_lesson(
        theme_number=req.theme_number,
        theme_title=req.theme_title,
        subtopics=req.subtopics
    )
    return result
