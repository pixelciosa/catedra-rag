import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    drafts, published = tmp_path / "drafts", tmp_path / "published"
    drafts.mkdir()
    published.mkdir()
    (drafts / "tema_01_borrador.md").write_text("borrador", encoding="utf-8")
    (published / "tema_01_x.v1.0.0.md").write_text("publicada", encoding="utf-8")
    (drafts / "tema_01_metadata.json").write_text("{}", encoding="utf-8")
    (tmp_path / ".env").write_text("NVIDIA_API_KEY=secreto", encoding="utf-8")
    (tmp_path / "fuera.md").write_text("fuera", encoding="utf-8")
    (drafts / "enlace.md").symlink_to(tmp_path / ".env")
    monkeypatch.setattr(settings, "DRAFTS_DIR", drafts)
    monkeypatch.setattr(settings, "PUBLISHED_DIR", published)
    return tmp_path


def read(path):
    return client.get("/api/lessons/read", params={"path": str(path)})


@pytest.mark.parametrize("listing", ["drafts", "published"])
def test_listed_lessons_can_be_read(dirs, listing):
    files = client.get(f"/api/lessons/{listing}").json()
    lesson = next(f for f in files if f["filename"].startswith("tema_"))
    res = read(lesson["path"])
    assert res.status_code == 200
    assert res.json()["content"] in ("borrador", "publicada")


@pytest.mark.parametrize("relative", [
    ".env",
    "fuera.md",
    "drafts/../.env",
    "drafts/../fuera.md",
    "drafts/enlace.md",                # enlace simbólico que sale de la carpeta
    "drafts/tema_01_metadata.json",    # no es una lección
    "drafts",
    "drafts/no_existe.md",
])
def test_anything_else_is_not_served(dirs, relative):
    res = read(dirs / relative)
    assert res.status_code == 404
    assert "secreto" not in res.text


@pytest.mark.parametrize("path", ["/etc/hosts", "../.env", "a\x00.md"])
def test_arbitrary_and_malformed_paths_are_not_served(dirs, path):
    assert read(path).status_code == 404
