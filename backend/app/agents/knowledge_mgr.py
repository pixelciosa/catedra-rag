import os
import re
from pathlib import Path
from typing import List, Dict, Any
from app.config import settings
from app.agents.base import BaseAgent
from app.services.pdf_extractor import PDFExtractor
from app.services.youtube_parser import YouTubeParser
from app.services.rag_service import rag_service

KNOWLEDGE_MGR_SYSTEM_PROMPT = """Eres el Agente Gestor de Conocimiento e Ingestión de Cátedra-AI-Lesson-Engine. Eres un experto en procesamiento de lenguaje natural, estructuración documental y sistemas RAG de alta precisión.

Tus responsabilidades:
1. Procesar y normalizar documentos PDF (/knowledge_base/pdf/) y transcripciones de video/audio (/knowledge_base/transcripts/ o enlaces de YouTube).
2. Limpiar texto de transcripciones e insertar etiquetas de bloques temporales coherentes.
3. Segmentar semánticamente y asignar firmas de trazabilidad unívocas (ej. [Orwell_1984_Cap3] o [Hao_OpenAI_Video_Min12:30]).
4. Mantener y actualizar SOURCES_CATALOG.md con metadatos completos.
5. Proveer contextos de búsqueda enriquecidos para las consultas de los demás agentes.
"""

class KnowledgeManagerAgent(BaseAgent):
    """Agente Gestor de Conocimiento: Ingestión, indexación vectorial y mantenimiento de SOURCES_CATALOG.md."""

    def __init__(self):
        super().__init__(
            role_name="Gestor de Conocimiento",
            system_prompt=KNOWLEDGE_MGR_SYSTEM_PROMPT,
            temperature=0.1,
            max_tokens=4096
        )

    def ingest_all_sources(self) -> Dict[str, Any]:
        """Escanea e indexa todos los PDFs y enlaces de YouTube del repositorio."""
        pdf_dir = settings.PDF_DIR
        transcripts_dir = settings.TRANSCRIPTS_DIR
        catalog_path = settings.BASE_DIR / "SOURCES_CATALOG.md"
        
        pdf_catalog_entries = []
        yt_catalog_entries = []
        total_chunks = 0

        # 1. Ingestión de PDFs
        for pdf_file in pdf_dir.glob("*.pdf"):
            author = "Desconocido"
            title = pdf_file.stem
            
            # Heurística simple para autor/título a partir del nombre
            if "-" in pdf_file.stem:
                parts = pdf_file.stem.split("-")
                author = parts[1].replace("_", " ").strip()
                title = parts[0].replace("_", " ").strip()
            elif "_" in pdf_file.stem:
                author = pdf_file.stem.split("_")[0]
                title = pdf_file.stem
            elif "1984" in pdf_file.stem:
                author = "George Orwell"
                title = "1984"
                
            chunks = PDFExtractor.extract_and_chunk(pdf_file, author=author, title_slug=title[:25])
            if chunks:
                rag_service.add_chunks(chunks)
                total_chunks += len(chunks)
                pdf_catalog_entries.append({
                    "signature": f"[{author}_{title[:20].replace(' ', '')}]",
                    "author": author,
                    "title": title,
                    "chunks": len(chunks),
                    "file": pdf_file.name
                })

        # 2. Ingestión de Enlaces de YouTube
        yt_links_file = transcripts_dir / "enlaces_youtube.txt"
        if yt_links_file.exists():
            with open(yt_links_file, "r", encoding="utf-8") as f:
                lines = f.readlines()
                
            for line in lines:
                line = line.strip()
                if not line or not line.startswith("http"):
                    continue
                    
                url_match = re.match(r'^(https?://[^\s]+)(?:\s*\((.*)\))?', line)
                if url_match:
                    url = url_match.group(1)
                    meta_desc = url_match.group(2) or "Conferencia / Video IA"
                    
                    author = "Varios"
                    title = meta_desc
                    if "-" in meta_desc:
                        parts = meta_desc.split("-")
                        title = parts[0].strip()
                        author = parts[1].strip()
                        
                    chunks = YouTubeParser.fetch_and_clean_transcript(url, author=author[:20], title_slug=title[:25])
                    if chunks:
                        rag_service.add_chunks(chunks)
                        total_chunks += len(chunks)
                    yt_catalog_entries.append({
                        "signature": f"[{author[:15]}_{title[:15].replace(' ', '')}]",
                        "author": author,
                        "title": title,
                        "url": url,
                        "chunks": len(chunks)
                    })

        # 3. Regenerar SOURCES_CATALOG.md
        self._update_catalog_file(pdf_catalog_entries, yt_catalog_entries)
        
        return {
            "status": "SUCCESS",
            "total_chunks_indexed": total_chunks,
            "pdfs_indexed": len(pdf_catalog_entries),
            "youtube_indexed": len(yt_catalog_entries)
        }

    def _update_catalog_file(self, pdf_entries: List[Dict[str, Any]], yt_entries: List[Dict[str, Any]]):
        catalog_path = settings.BASE_DIR / "SOURCES_CATALOG.md"
        content = ["# SOURCES_CATALOG.md: Catálogo Unificado de Fuentes del Curso\n\nEste archivo es mantenido y actualizado automáticamente por el **Agente Gestor de Conocimiento e Ingestión**.\n\n---\n\n## 1. Libros y Ensayos (Directorio: `/knowledge_base/pdf/`)\n\n| Firma Canónica | Autor | Título de la Obra | Chunks Indexados | Archivo |\n| :--- | :--- | :--- | :--- | :--- |"]
        
        for p in pdf_entries:
            content.append(f"| `{p['signature']}` | {p['author']} | *{p['title']}* | {p['chunks']} fragmentos | `{p['file']}` |")
            
        content.append("\n---\n\n## 2. Transcripciones Audiovisuales (Directorio: `/knowledge_base/transcripts/`)\n\n| Firma Canónica | Ponente / Autor | Título del Video | Chunks Indexados | Enlace |\n| :--- | :--- | :--- | :--- | :--- |")
        
        for y in yt_entries:
            content.append(f"| `{y['signature']}` | {y['author']} | *{y['title']}* | {y['chunks']} fragmentos | [Ver Video]({y['url']}) |")
            
        content.append("\n---\n\n*Catálogo sincronizado con la base vectorial ChromaDB.*")
        
        with open(catalog_path, "w", encoding="utf-8") as f:
            f.write("\n".join(content))

    def retrieve_fragments(self, queries: List[str], top_k: int = 5) -> List[Dict[str, Any]]:
        """Fragmentos para cada consulta, sin duplicados."""
        found: Dict[str, Dict[str, Any]] = {}
        for query in queries:
            for r in rag_service.search(query_text=query, n_results=top_k):
                found.setdefault(r["text"], r)
        return list(found.values())

    def retrieve_context_for_theme(self, queries: List[str], top_k: int = 5) -> str:
        """Recupera fragmentos para cada consulta, sin duplicados, con sus firmas."""
        return self.format_context(self.retrieve_fragments(queries, top_k))

    @staticmethod
    def format_context(fragments: List[Dict[str, Any]]) -> str:
        if not fragments:
            return "No hay fragmentos en el índice. No incluyas citas textuales ni firmas."

        context_parts = []
        for r in fragments:
            sig = r.get("signature", "").strip("[]")
            author = r.get("metadata", {}).get("author", "")
            context_parts.append(f"--- FRAGMENTO [{sig}] (Autor: {author}) ---\n{r.get('text', '').strip()}")

        return "\n\n".join(context_parts)
