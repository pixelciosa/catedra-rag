import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.services.embeddings import E5Embedder, MiniLMEmbedder

COLLECTIONS = {"minilm": "catedra_knowledge_base", "e5": "catedra_knowledge_base_e5"}


def passage_text(document: str, metadata: Dict[str, Any]) -> str:
    """Texto que se vectoriza: el fragmento precedido de autor y obra, que el texto rara vez menciona."""
    header = ". ".join(v for v in (metadata.get("author"), metadata.get("title")) if v)
    return f"{header}. {document}" if header else document


class RAGService:
    """Servicio central de indexación vectorial ChromaDB y recuperación semántica con trazabilidad."""

    def __init__(self):
        self.persist_dir = str(settings.INDEX_DIR)
        self.client = chromadb.PersistentClient(
            path=self.persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.provider = settings.EMBEDDING_PROVIDER
        self._embedder = None
        # Los vectores se calculan aquí: cada modelo tiene su propia colección.
        self.collection = self.client.get_or_create_collection(
            name=COLLECTIONS[self.provider],
            embedding_function=None,
            metadata={"hnsw:space": "cosine"}
        ) if self.provider == "e5" else self.client.get_or_create_collection(
            name=COLLECTIONS["minilm"], metadata={"hnsw:space": "cosine"})

    @property
    def embedder(self):
        """Carga perezosa: la app arranca aunque el modelo aún no esté descargado."""
        if self._embedder is None:
            self._embedder = (E5Embedder(settings.EMBEDDING_MODEL_DIR) if self.provider == "e5"
                              else MiniLMEmbedder())
        return self._embedder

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
            
        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=self.embedder.embed_passages([passage_text(d, m) for d, m in zip(documents, metadatas)])
        )

    def search(self, query_text: str, n_results: int = 5, author_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Realiza búsqueda semántica y devuelve fragmentos con firmas y puntajes."""
        where_clause = None
        if author_filter:
            where_clause = {"author": author_filter}
            
        results = self.collection.query(
            query_embeddings=[self.embedder.embed_query(query_text)],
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

rag_service = RAGService()
