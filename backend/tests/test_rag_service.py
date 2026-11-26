import pytest

from app.config import settings
from app.services.embeddings import E5Embedder
from app.services.rag_service import COLLECTIONS, RAGService, passage_text


class FakeEmbedder:
    """Dos dimensiones: cuánto habla el texto de poder y cuánto de felicidad."""

    def _vector(self, text):
        return [text.count("poder") + 0.01, text.count("felicidad") + 0.01]

    def embed_passages(self, texts):
        return [self._vector(t) for t in texts]

    def embed_query(self, text):
        return self._vector(text)


def test_index_and_search_use_the_configured_embedder(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "INDEX_DIR", tmp_path)
    monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", "e5")
    service = RAGService()
    service._embedder = FakeEmbedder()
    service.add_chunks([{"signature": "[A]", "text": "el poder"}, {"signature": "[B]", "text": "la felicidad"}])
    assert service.collection.name == COLLECTIONS["e5"]
    assert service.search("felicidad", n_results=1)[0]["signature"] == "[B]"


def test_missing_model_files_give_an_actionable_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="download_embedding_model"):
        E5Embedder(tmp_path)


@pytest.mark.skipif(not (settings.EMBEDDING_MODEL_DIR / "model.onnx").exists(), reason="modelo e5 no descargado")
def test_e5_matches_spanish_paraphrase():
    model = E5Embedder(settings.EMBEDDING_MODEL_DIR)
    related, other = model.embed_passages([
        "Los pesticidas destruyen los organismos del suelo.", "El tren partió de la estación al amanecer."])
    query = model.embed_query("los plaguicidas matan la vida de la tierra")
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    assert dot(query, related) > dot(query, other) + 0.05


def test_passage_text_includes_author_and_work_without_changing_the_stored_document():
    assert passage_text("Texto.", {"author": "Marco Aurelio", "title": "Meditaciones"}) == "Marco Aurelio. Meditaciones. Texto."
    assert passage_text("Texto.", {}) == "Texto."
