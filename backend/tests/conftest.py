import shutil

import pytest

from app.config import settings

_WIP = settings.BASE_DIR / "WIP Lecciones pre aprobadas.md"
HAS_COURSE = ((settings.DRAFTS_DIR / "tema_08_borrador.md").exists()
              and _WIP.exists() and "TEMA 6" in _WIP.read_text(encoding="utf-8"))


def pytest_configure(config):
    config.addinivalue_line("markers", "course_material: usa las lecciones propias del curso")


def pytest_collection_modifyitems(items):
    if HAS_COURSE:
        return
    skip = pytest.mark.skip(reason="el material del curso no se incluye en el repositorio público")
    for item in items:
        if item.get_closest_marker("course_material"):
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def isolated_lessons(tmp_path_factory, monkeypatch):
    """Las pruebas trabajan sobre una copia: nunca reescriben tus borradores ni tus logs."""
    root = tmp_path_factory.mktemp("lecciones")
    shutil.copytree(settings.DRAFTS_DIR, root / "drafts")
    monkeypatch.setattr(settings, "DRAFTS_DIR", root / "drafts")
    monkeypatch.setattr(settings, "LOGS_DIR", root / "logs")
    (root / "logs").mkdir()
