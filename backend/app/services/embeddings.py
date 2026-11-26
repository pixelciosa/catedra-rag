"""Modelos de embeddings: multilingüe (e5, ONNX local) o el MiniLM por defecto de Chroma."""
from pathlib import Path
from typing import List

import numpy as np

MAX_TOKENS = 512
BATCH_SIZE = 32


class E5Embedder:
    """intfloat/multilingual-e5 en ONNX. El modelo exige prefijos distintos para consulta y pasaje."""

    def __init__(self, model_dir: Path):
        model, tokenizer = model_dir / "model.onnx", model_dir / "tokenizer.json"
        if not model.exists() or not tokenizer.exists():
            raise FileNotFoundError(
                f"Faltan los archivos del modelo de embeddings en {model_dir}. "
                "Descárguelos con: python -m scripts.download_embedding_model")
        import onnxruntime
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(tokenizer))
        self.tokenizer.enable_truncation(max_length=MAX_TOKENS)
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id("<pad>"), pad_token="<pad>")
        self.session = onnxruntime.InferenceSession(str(model), providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.session.get_inputs()}

    def _embed(self, texts: List[str]) -> List[List[float]]:
        vectors: List[List[float]] = []
        for start in range(0, len(texts), BATCH_SIZE):
            encoded = self.tokenizer.encode_batch(texts[start:start + BATCH_SIZE])
            ids = np.array([e.ids for e in encoded], dtype=np.int64)
            mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
            feed = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.inputs:
                feed["token_type_ids"] = np.zeros_like(ids)
            hidden = self.session.run(None, feed)[0]
            weights = mask[..., None].astype(np.float32)
            pooled = (hidden * weights).sum(axis=1) / weights.sum(axis=1)
            pooled /= np.linalg.norm(pooled, axis=1, keepdims=True)
            vectors.extend(pooled.tolist())
        return vectors

    def embed_passages(self, texts: List[str]) -> List[List[float]]:
        return self._embed([f"passage: {t}" for t in texts])

    def embed_query(self, text: str) -> List[float]:
        return self._embed([f"query: {text}"])[0]


class MiniLMEmbedder:
    """Modelo por defecto de ChromaDB (all-MiniLM-L6-v2, pensado para inglés)."""

    def __init__(self):
        from chromadb.utils import embedding_functions
        self.function = embedding_functions.DefaultEmbeddingFunction()

    def embed_passages(self, texts: List[str]) -> List[List[float]]:
        return self.function(texts)

    def embed_query(self, text: str) -> List[float]:
        return self.function([text])[0]
