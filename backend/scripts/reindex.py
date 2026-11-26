"""Re-indexa los fragmentos existentes con el modelo configurado (EMBEDDING_PROVIDER).

Uso: python -m scripts.reindex [--force]   (--force recalcula también los ya indexados)
Copia texto y metadatos de la colección original (que se conserva); no vuelve a leer PDFs ni YouTube.
"""
import sys
import time

from app.services.rag_service import COLLECTIONS, passage_text, rag_service

BATCH = 128


def main() -> None:
    source = rag_service.client.get_collection(COLLECTIONS["minilm"])
    target = rag_service.collection
    if target.name == source.name:
        raise SystemExit("EMBEDDING_PROVIDER=minilm: no hay nada que re-indexar.")
    data = source.get(include=["documents", "metadatas"])
    present = set() if "--force" in sys.argv else set(target.get(include=[])["ids"])
    pending = [i for i, doc_id in enumerate(data["ids"]) if doc_id not in present]
    print(f"{len(data['ids'])} fragmentos, {len(pending)} por indexar en '{target.name}'")

    started = time.perf_counter()
    for start in range(0, len(pending), BATCH):
        batch = pending[start:start + BATCH]
        documents = [data["documents"][i] for i in batch]
        metadatas = [data["metadatas"][i] for i in batch]
        texts = [passage_text(d, m) for d, m in zip(documents, metadatas)]
        target.upsert(ids=[data["ids"][i] for i in batch], documents=documents, metadatas=metadatas,
                      embeddings=rag_service.embedder.embed_passages(texts))
        print(f"{start + len(batch)}/{len(pending)}  {time.perf_counter() - started:.0f}s", flush=True)
    print(f"Listo: {target.count()} fragmentos en {time.perf_counter() - started:.0f}s")


if __name__ == "__main__":
    main()
