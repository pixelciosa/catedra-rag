import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_api_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ONLINE"
    assert "NVIDIA NIM" in data["provider"]

def test_api_temario():
    res = client.get("/api/temario")
    assert res.status_code == 200
    data = res.json()
    assert "Tema 1:" in data["raw_markdown"]
    assert "Tema 7:" in data["raw_markdown"]

def test_api_catalog():
    res = client.get("/api/catalog")
    assert res.status_code == 200
    data = res.json()
    assert "Catálogo" in data["raw_markdown"] or "Libros" in data["raw_markdown"] or "YouTube" in data["raw_markdown"]

@pytest.mark.course_material
def test_api_preapproved():
    res = client.get("/api/lessons/preapproved")
    assert res.status_code == 200
    data = res.json()
    assert "1" in data or 1 in data
    assert "6" in data or 6 in data

@pytest.mark.course_material
def test_api_active_lesson_7():
    res = client.get("/api/lessons/active/7")
    assert res.status_code == 200
    data = res.json()
    assert data["topic_number"] == 7
    assert "TRANSCRIPCIÓN MAGISTRAL: TEMA 7" in data["content"]
    assert data["char_count"] > 1000

@pytest.mark.course_material
def test_api_active_lesson_8():
    res = client.get("/api/lessons/active/8")
    assert res.status_code == 200
    data = res.json()
    assert data["topic_number"] == 8
    assert "# **TRANSCRIPCIÓN MAGISTRAL: TEMA 8**" in data["content"]
    assert "Módulo III" in data["content"]
    assert "Poder, tecnocracia y control global" in data["content"]
    assert "ascética" not in data["content"].lower()
    assert data["char_count"] > 5000

@pytest.mark.course_material
def test_api_lessons_status_all_16_topics():
    """Valida que el endpoint /api/lessons/status devuelva los estados dinámicos correctos para la barra lateral."""
    res = client.get("/api/lessons/status")
    assert res.status_code == 200
    data = res.json()
    
    # 1. Validar que los 16 temas existen en la respuesta
    assert len(data) == 16
    for i in range(1, 17):
        key = str(i)
        assert key in data, f"Tema {i} falta en el mapa de estados"
        topic_status = data[key]
        assert "label" in topic_status
        assert "className" in topic_status
        assert topic_status["label"] in ["PENDIENTE", "EN CURSO", "EN REVISIÓN", "APROBADA", "PUBLICADA"]
        assert topic_status["className"] in ["badge-pending", "badge-current", "badge-warning", "badge-success", "badge-published"]
    
    # 2. Validar que Temas 1 a 8 tienen borrador/contenido activo
    for i in range(1, 9):
        key = str(i)
        assert data[key]["label"] in ["EN CURSO", "EN REVISIÓN", "APROBADA", "PUBLICADA"]
        assert data[key]["filename"] is not None
        
    # 3. Validar que Temas 9 a 16 están en estado PENDIENTE
    for i in range(9, 17):
        key = str(i)
        assert data[key]["label"] == "PENDIENTE"
        assert data[key]["className"] == "badge-pending"
        assert data[key]["filename"] is None

def test_api_validate_endpoint():
    valid_text = """# **TRANSCRIPCIÓN MAGISTRAL: TEMA 1**

**Curso:** Introducción a la Filosofía y Pensamiento Crítico para IA
**Módulo I:** Cimientos ontológicos
**Tema:** Tema 1

## I. INTRODUCCIÓN (Minutos 0 - 15)
Texto de introducción.

## II. DEBATE Y CASOS PRÁCTICOS (Minutos 70 - 80)
Debate aquí.

## III. CIERRE Y SÍNTESIS (Minutos 80 - 90)
Cierre aquí.
"""
    res = client.post("/api/lessons/validate", json={"markdown_text": valid_text})
    assert res.status_code == 200
    data = res.json()
    assert data["format_valid"] is True
