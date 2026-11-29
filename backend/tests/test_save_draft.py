import os

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.services.metadata import load_topic_metadata, save_topic_metadata
from app.services.preapproved_parser import PreapprovedLessonsParser

client = TestClient(app)

EDITED = "# TEMA 7\n\n## I. INTRODUCCIÓN (Minutos 0 - 15)\nTexto corregido a mano.\n"


@pytest.fixture(autouse=True)
def published(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "PUBLISHED_DIR", tmp_path)
    draft = settings.DRAFTS_DIR / "tema_07_borrador.md"  # copia aislada (ver conftest)
    draft.write_text("# TEMA 7\n\nborrador inicial\n", encoding="utf-8")
    return tmp_path


def save(topic, content):
    return client.put(f"/api/lessons/draft/{topic}", json={"content": content})


def active(topic=7):
    return client.get(f"/api/lessons/active/{topic}").json()


def publish_file(folder, mtime_offset):
    path = folder / "tema_07_x.v1.0.0.md"
    path.write_text("# TEMA 7\n\nversión publicada\n", encoding="utf-8")
    draft = settings.DRAFTS_DIR / "tema_07_borrador.md"
    stamp = draft.stat().st_mtime + mtime_offset
    os.utime(path, (stamp, stamp))


def test_saved_text_is_what_loads_afterwards():
    res = save(7, EDITED)
    assert res.status_code == 200
    assert res.json()["content"] == EDITED
    assert active()["content"] == EDITED
    assert (settings.DRAFTS_DIR / "tema_07_borrador.md").read_text(encoding="utf-8") == EDITED


def test_saving_updates_the_topic_status():
    save_topic_metadata(7, True, True)
    save(7, EDITED)  # sin citas: ya no está aprobada
    assert load_topic_metadata(7)["fact_valid"] is False
    assert client.get("/api/lessons/status").json()["7"]["label"] == "EN REVISIÓN"


@pytest.mark.parametrize("topic,content", [(7, ""), (7, "  \n"), (0, EDITED), (17, EDITED)])
def test_empty_text_and_unknown_topics_are_rejected(topic, content):
    before = sorted(p.name for p in settings.DRAFTS_DIR.iterdir())
    draft = settings.DRAFTS_DIR / "tema_07_borrador.md"
    text = draft.read_text(encoding="utf-8")
    assert save(topic, content).status_code == 422
    assert draft.read_text(encoding="utf-8") == text
    assert sorted(p.name for p in settings.DRAFTS_DIR.iterdir()) == before


def test_edit_saved_after_publishing_is_shown(published):
    save(7, EDITED)
    publish_file(published, mtime_offset=-60)
    shown = active()
    assert shown["content"] == EDITED and shown["is_published"] is False
    assert client.get("/api/lessons/status").json()["7"]["label"] != "PUBLICADA"


def test_publication_newer_than_the_draft_is_shown(published):
    save(7, EDITED)
    publish_file(published, mtime_offset=60)
    assert active()["is_published"] is True
    assert client.get("/api/lessons/status").json()["7"]["label"] == "PUBLICADA"


def test_preapproved_load_keeps_the_status_of_an_edited_draft():
    save_topic_metadata(1, True, True)
    PreapprovedLessonsParser.parse_all(force_reload=True)
    assert load_topic_metadata(1) == {"format_valid": True, "fact_valid": True}
