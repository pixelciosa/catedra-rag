import os
import json
import time
from pathlib import Path
from typing import Dict, Any, Callable, Optional, List
from app.config import settings
from app.services import telemetry
from app.agents.lecturer import LecturerAgent
from app.agents.editor import EditorAgent
from app.agents.fact_checker import FactCheckerAgent, ParaphraseJudgeAgent
from app.harness.repair import repair_paragraphs, repair_repeated_quotes
from app.services.citations import citation_reuse_problems
from app.agents.versioner import VersionerAgent
from app.agents.knowledge_mgr import KnowledgeManagerAgent
from app.harness.linter import MarkdownLinter
from app.harness.auditor import CitationAuditor
from app.harness.review import review_block
from app.services import citations, quote_bank, style

class HarnessEngine:
    """Motor central del arnés de ingeniería que coordina los bucles deterministas de validación."""

    def __init__(self):
        self.lecturer = LecturerAgent()
        self.editor = EditorAgent()
        self.fact_checker = FactCheckerAgent()
        self.judge = ParaphraseJudgeAgent()
        self.versioner = VersionerAgent()
        self.knowledge_mgr = KnowledgeManagerAgent()
        self.max_retries = settings.MAX_RETRY_LOOPS

    async def execute_lesson_lifecycle(self, *args, **kwargs) -> Dict[str, Any]:
        """Ejecuta el ciclo de vida y adjunta las métricas de las llamadas al LLM."""
        started = time.perf_counter()
        with telemetry.collect_calls() as calls:
            result = await self._run_lifecycle(*args, **kwargs)
        result["metrics"] = {**telemetry.summarize(calls), "wall_time_s": round(time.perf_counter() - started, 2)}
        settings.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        with open(settings.LOGS_DIR / "harness_metrics.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"theme": result.get("theme_number"), **result["metrics"]}) + "\n")
        return result

    async def _run_lifecycle(
        self,
        theme_number: int, 
        theme_title: str, 
        subtopics: List[str],
        status_callback: Optional[Callable[[str, str], Any]] = None
    ) -> Dict[str, Any]:
        """Ejecuta el ciclo de vida completo de generación, linter y fact-checking con reintentos."""
        
        async def notify(stage: str, message: str):
            if status_callback:
                if callable(status_callback):
                    res = status_callback(stage, message)
                    if hasattr(res, "__await__"):
                        await res

        # 1. Ingestión y RAG Context
        await notify("RAG", f"Recuperando fuentes para Tema {theme_number}: {theme_title}...")
        queries = [f"{theme_title} {' '.join(subtopics)}"] + [f"{theme_title}. {s}" for s in subtopics]
        fragments = self.knowledge_mgr.retrieve_fragments(queries, top_k=5)
        rag_context = self.knowledge_mgr.format_context(fragments)
        bank = quote_bank.build(fragments)

        def review(block: str, previous: str):
            return review_block(block, previous, CitationAuditor.load_corpus())
        
        # Extraer conceptos claves desde TEMARIO.md
        from app.services.metadata import extract_key_concepts_for_theme
        key_concepts = extract_key_concepts_for_theme(theme_number)

        # 2. Redacción Inicial (Catedrático)
        draft_file = settings.DRAFTS_DIR / f"tema_{theme_number:02d}_borrador.md"
        await notify("DRAFTING", f"El Agente Catedrático está iniciando la redacción del guion...")
        
        async def progress_cb(msg: str):
            await notify("DRAFTING", msg)

        current_draft = await self.lecturer.draft_lesson(
            theme_number=theme_number,
            theme_title=theme_title,
            subtopics=subtopics,
            rag_context=rag_context,
            editor=None,
            key_concepts=key_concepts,
            draft_file_path=str(draft_file),
            progress_callback=progress_cb,
            quotes=bank,
            review=review
        )

        # Validar si ocurrió un error fatal o timeout durante la redacción inicial
        if "[ERROR" in current_draft or len(current_draft.strip()) < 500:
            await notify("FATAL_ERROR", f"Error crítico detectado en la generación inicial del borrador: {current_draft[:150]}")
            return {
                "theme_number": theme_number,
                "content": current_draft,
                "format_valid": False,
                "fact_valid": False,
                "char_count": len(current_draft),
                "error": current_draft
            }

        current_draft = citations.restore_signed_quotes(current_draft, CitationAuditor.load_corpus)

        # 3. Bucle de Formato (Linter + Editor)
        format_passed = False
        format_attempts = 0
        violations = []

        while not format_passed and format_attempts < self.max_retries:
            format_attempts += 1
            await notify("FORMAT_LINTER", f"Auditando formato Markdown (Intento {format_attempts}/{self.max_retries})...")
            
            is_valid, violations = MarkdownLinter.validate(current_draft)
            if is_valid:
                format_passed = True
                await notify("FORMAT_SUCCESS", "✅ Formato conforme (Encabezados H1-H3 válidos, cero diagramas en código).")
            elif any(v["code"] in MarkdownLinter.STRUCTURE_CODES | {"ERR_DEGENERATE_TEXT"} for v in violations):
                # Reescribir la lección entera no lo recupera (y puede truncarla): queda sin certificar.
                break
            elif all(v["code"] in MarkdownLinter.REUSE_CODES for v in violations):
                break  # se corrigen párrafo a párrafo después de auditar las citas
            else:
                summary = MarkdownLinter.get_summary_report(violations)
                await notify("FORMAT_RETRY", f"⚠️ Infracciones de formato detectadas. Invocando Agente Editor...")
                current_draft = await self.editor.fix_format_violations(current_draft, summary)

        # Al corregir, las citas nuevas salen del mismo banco de frases completas.
        repair_context = (f"{rag_context}\n\nCITAS DISPONIBLES (si sustituyes una cita, usa solo una de estas, "
                          f"completa y con su firma):\n{quote_bank.listing(bank)}")

        async def rewrite(prompt: str) -> str:
            return await self.fact_checker.rewrite_paragraph(prompt, repair_context)

        # 4. Bucle de Veracidad y Citas (Auditor + Fact-Checker)
        fact_passed = False
        fact_attempts = 0
        citation_results = []
        fact_summary = ""

        while not fact_passed and fact_attempts < self.max_retries:
            fact_attempts += 1
            await notify("FACT_CHECKING", f"Auditando veracidad de citas contra /knowledge_base/ (Intento {fact_attempts}/{self.max_retries})...")

            fact_passed, citation_results, fact_summary = await CitationAuditor.audit_with_paraphrases(
                current_draft, self.judge.generate_response)
            if fact_passed:
                await notify("FACT_SUCCESS", "✅ Citas y paráfrasis con firma respaldadas por el corpus.")
            elif not any(r["status"] == "FAIL" for r in citation_results):
                await notify("FACT_ERROR", "❌ La lección no alcanza el mínimo de citas verificadas.")
                break
            elif fact_attempts < self.max_retries:
                await notify("FACT_RETRY", f"⚠️ Citas rechazadas. El Fact-Checker reescribe los párrafos afectados...")

                current_draft = await repair_paragraphs(current_draft, citation_results, rewrite)

        # Citas repetidas: se revisan al final porque la corrección de citas puede introducirlas.
        audited_draft = current_draft
        for _ in range(self.max_retries):
            repeats = citation_reuse_problems(current_draft)
            if not repeats:
                break
            await notify("FORMAT_RETRY", f"⚠️ {len(repeats)} citas mal reutilizadas. Se reescriben los párrafos afectados...")
            current_draft = await repair_repeated_quotes(current_draft, repeats, rewrite)
        if current_draft != audited_draft:
            fact_passed, citation_results, fact_summary = await CitationAuditor.audit_with_paraphrases(
                current_draft, self.judge.generate_response)

        # El veredicto de formato corresponde al texto que se guarda.
        format_passed, violations = MarkdownLinter.validate(current_draft)
        if not format_passed:
            await notify("FORMAT_ERROR", "❌ El borrador no supera la validación de formato. Se requiere intervención.")

        style_warnings = style.warnings(current_draft)
        if style_warnings:
            await notify("STYLE_WARNINGS", f"⚠️ {len(style_warnings)} avisos de estilo para tu revisión.")

        # 5. Guardar borrador final en lessons/drafts/ y sus metadatos de validación
        from app.services.metadata import save_topic_metadata
        save_topic_metadata(theme_number, format_passed, fact_passed)
        draft_file = settings.DRAFTS_DIR / f"tema_{theme_number:02d}_borrador.md"
        with open(draft_file, "w", encoding="utf-8") as f:
            f.write(current_draft)

        # 6. Registrar en logs
        log_entry = {
            "theme": theme_number,
            "title": theme_title,
            "format_passed": format_passed,
            "format_attempts": format_attempts,
            "fact_passed": fact_passed,
            "fact_attempts": fact_attempts,
            "citations_audited": len(citation_results),
            "style_warnings": len(style_warnings)
        }
        log_file = settings.LOGS_DIR / "harness_runs.log"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")

        await notify("COMPLETED", f"Borrador del Tema {theme_number} listo para revisión del usuario.")

        return {
            "theme_number": theme_number,
            "theme_title": theme_title,
            "draft_file": str(draft_file),
            "content": current_draft,
            "format_certified": format_passed,
            "fact_certified": fact_passed,
            "citations_summary": fact_summary,
            "warnings": style_warnings,
            "violations_summary": MarkdownLinter.get_summary_report(violations) if not format_passed else "Ninguna"
        }

harness_engine = HarnessEngine()
