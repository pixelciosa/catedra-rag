import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.utils import embedding_functions

from app.config import settings

class RAGService:
    """Servicio central de indexación vectorial ChromaDB y recuperación semántica con trazabilidad."""
    
    def __init__(self):
        self.persist_dir = str(settings.INDEX_DIR)
        self.client = chromadb.PersistentClient(
            path=self.persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        # Función de embeddings por defecto de ChromaDB (ONNX / MiniLM ligera y sin dependencias pesadas)
        self.embedding_fn = embedding_functions.DefaultEmbeddingFunction()
        
        self.collection = self.client.get_or_create_collection(
            name="catedra_knowledge_base",
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"}
        )

    def add_chunks(self, chunks: List[Dict[str, Any]]):
        """Agrega o actualiza fragmentos en la base vectorial con metadatos."""
        if not chunks:
            return
            
        ids = []
        documents = []
        metadatas = []
        
        for idx, chunk in enumerate(chunks):
            doc_id = f"{chunk['signature']}_{idx}"
            ids.append(doc_id)
            documents.append(chunk["text"])
            metadatas.append({
                "author": str(chunk.get("author", "Desconocido")),
                "title": str(chunk.get("title", "")),
                "signature": str(chunk.get("signature", "")),
                "page": str(chunk.get("page", "")),
                "timestamp": str(chunk.get("timestamp", "")),
                "source": str(chunk.get("source_file", chunk.get("video_url", "")))
            })
            
        # ChromaDB calcula los embeddings automáticamente en lotes con su embedding_function
        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )

    def search(self, query_text: str, n_results: int = 5, author_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Realiza búsqueda semántica y devuelve fragmentos con firmas y puntajes."""
        where_clause = None
        if author_filter:
            where_clause = {"author": author_filter}
            
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where_clause
        )
        
        formatted = []
        if results and results.get("documents") and len(results["documents"]) > 0:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(docs)
            distances = results["distances"][0] if results.get("distances") else [0.0] * len(docs)
            
            for doc, meta, dist in zip(docs, metas, distances):
                similarity = max(0.0, 1.0 - dist)
                formatted.append({
                    "text": doc,
                    "metadata": meta,
                    "similarity": similarity,
                    "signature": meta.get("signature", "")
                })
        return formatted

    def verify_quote(self, quote_text: str, author: Optional[str] = None, min_similarity: float = 0.80) -> Dict[str, Any]:
        """Contrasta una cita textual para certificar autenticidad."""
        matches = self.search(query_text=quote_text, n_results=3, author_filter=author)
        if matches and matches[0]["similarity"] >= min_similarity:
            return {
                "verified": True,
                "confidence": matches[0]["similarity"],
                "signature": matches[0]["signature"],
                "matched_text": matches[0]["text"]
            }
        return {
            "verified": False,
            "confidence": matches[0]["similarity"] if matches else 0.0,
            "signature": None,
            "matched_text": matches[0]["text"] if matches else ""
        }

rag_service = RAGService()
