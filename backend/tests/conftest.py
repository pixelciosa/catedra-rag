import shutil

import pytest

from app.config import settings


@pytest.fixture(autouse=True)
def isolated_lessons(tmp_path_factory, monkeypatch):
    """Las pruebas trabajan sobre una copia: nunca reescriben tus borradores ni tus logs."""
    root = tmp_path_factory.mktemp("lecciones")
    shutil.copytree(settings.DRAFTS_DIR, root / "drafts")
    monkeypatch.setattr(settings, "DRAFTS_DIR", root / "drafts")
    monkeypatch.setattr(settings, "LOGS_DIR", root / "logs")
    (root / "logs").mkdir()
