# 🏛️ Cátedra-AI-Lesson-Engine

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.0+-61DAFB.svg?style=flat&logo=react)](https://reactjs.org)
[![Vite](https://img.shields.io/badge/Vite-5.0+-646CFF.svg?style=flat&logo=vite)](https://vitejs.dev)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG_Vector_Store-orange.svg?style=flat)](https://trychroma.com)
[![NVIDIA NIM](https://img.shields.io/badge/NVIDIA_NIM-Gemma_31B-76B900.svg?style=flat&logo=nvidia)](https://build.nvidia.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **Plataforma de Ingeniería de Arnés y Orquestación Multi-Agente para la Generación, Validación Fáctica y Publicación Oficial de Lecciones Universitarias Magistrales (90 minutos) sobre Filosofía, Sociología y Ética de la Inteligencia Artificial.**

---

## 🌟 Descripción General

**Cátedra-AI-Lesson-Engine** es un entorno interactivo y automatizado diseñado para redactar guiones magistrales de nivel doctorado (PhD). Cruza con rigor la metafísica clásica y cristiana (Sócrates, Platón, Aristóteles, Boecio, Mounier, Schopenhauer, Marco Aurelio) con la arquitectura computacional moderna (Transformers, Espacios Latentes, Funciones de Pérdida, Backpropagation, RLHF).

El sistema se apoya en un **arnés determinista de validación (*Harness Engineering*)** con tolerancia cero a alucinaciones, garantizando que cada lección cumpla estrictamente con las fuentes documentales indexadas (PDFs y transcripciones de video con minutaje) y las reglas de formato editorial.

---

## 🤖 Ecosistema de Agentes Especializados

```
                        ┌───────────────────────────────┐
                        │   0. Agente Orquestador       │
                        │   (Master Harness Engine)     │
                        └──────────────┬────────────────┘
                                       │
         ┌─────────────────────────────┼─────────────────────────────┐
         ▼                             ▼                             ▼
┌──────────────────┐         ┌───────────────────┐         ┌───────────────────┐
│  1. Gestor de    │         │  2. Catedrático   │         │ 3. Editor         │
│  Conocimiento    │◄───────►│  (Redactor PhD)   │◄───────►│    Estilístico    │
│  (RAG ChromaDB)  │         │  (Gemma-31B NIM)  │         │  (Linter Formato) │
└──────────────────┘         └───────────────────┘         └───────────────────┘
                                       │
                                       ▼
                             ┌───────────────────┐
                             │  4. Fact-Checker  │
                             │  (Auditor Citas)  │
                             └─────────┬─────────┘
                                       │
                                       ▼
                             ┌───────────────────┐
                             │  5. Versionador   │
                             │ (Publicación/Logs)│
                             └───────────────────┘
```

1. **Agente Orquestador (`Orchestrator`):** Coordina la máquina de estados del ciclo de vida y los reintentos automáticos (hasta 3 iteraciones).
2. **Agente Gestor de Conocimiento (`KnowledgeManager`):** Ingesta, limpia, segmenta semánticamente y vectoriza libros PDF y transcripciones de YouTube generando firmas canónicas (ej. `[George Orwell_1984_Pag204]`, `[Karen Hao_AgendaOcultaChatGPT_Min05:12]`).
3. **Agente Catedrático (`LecturerAgent`):** Redacta el guion oral de 90 minutos (~12.000 a 20.000 caracteres) con voz docente solemne, dialéctica socrática e interpelación a los estudiantes.
4. **Agente Editor Estilístico (`EditorAgent`):** Audita la jerarquía de encabezados (`H1-H3`), prohíbe diagramas ASCII en bloques de código y estructura la narrativa.
5. **Agente Fact-Checker (`FactCheckerAgent`):** Contrasta cada cita entrecomillada contra los 4.042 fragmentos vectorizados en ChromaDB.
6. **Agente Versionador (`VersionerAgent`):** Gestiona el archivado oficial de versiones (`v1.0.0`, `v1.1.0`) en `/lessons/published/`, actualizando `CHANGELOG.md` y `MEMORIA.md`.

---

## 📐 Estructura Canónica de una Lección

Cada lección generada sigue el estándar editorial unificado:

```markdown
# **TRANSCRIPCIÓN MAGISTRAL: TEMA X**

**Curso:** Introducción a la Filosofía y Pensamiento Crítico para IA

**Módulo X:** [Nombre del Módulo según TEMARIO.md]

**Tema:** [Título del Tema]

## I. INTRODUCCIÓN: EL CÓDIGO FUENTE DE LA REALIDAD (Minutos 0 - 15)
(Entrada al aula, silencio reflexivo e interpelación socrática).

## II. [BLOQUE TEÓRICO CENTRAL] (Minutos 15 - 45)
(Desarrollo conceptual cruzando filosofía y técnica de IA).

## III. [ANÁLISIS DOCUMENTAL Y EXÉGESIS] (Minutos 45 - 70)
(Citas de fuentes y crítica a la tecnocracia).

## IV. DEBATE Y CASOS PRÁCTICOS APLICADOS (Minutos 70 - 80)
(Dilemas éticos contemporáneos y diálogo en el aula).

## V. CIERRE, SÍNTESIS Y TAREA DE PENSAMIENTO (Minutos 80 - 90)
(Síntesis humanista, tarea de reflexión y lectura preparatoria).
```

---

## 🚀 Inicio Rápido (Quickstart)

### 1. Prerrequisitos
* **Python 3.10+**
* **Node.js 18+** y **npm**
* Clave de API de [NVIDIA NIM](https://build.nvidia.com) (gratuita para inferencia de modelos abiertos como Gemma / LLaMA).

### 2. Clonar y Configurar Entorno
```bash
git clone https://github.com/tu-usuario/catedra-ai-lesson-engine.git
cd catedra-ai-lesson-engine

# Copiar variables de entorno
cp .env.example .env
```

Edita `.env` y coloca tu API Key de NVIDIA:
```ini
NVIDIA_API_KEY=nvapi-tuClaveAqui
LLM_MODEL=google/gemma-4-31b-it
```

### 3. Backend (FastAPI & ChromaDB)
```bash
# Crear entorno virtual e instalar dependencias
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

# Ejecutar servidor backend
PYTHONPATH=backend uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. Frontend (React & Vite)
En una nueva terminal:
```bash
cd frontend
npm install
npm run dev
```

Abre tu navegador en **[http://localhost:5173](http://localhost:5173)**.

---

## 🧪 Pruebas Automatizadas

El proyecto incluye una suite de pruebas con `pytest` que audita el linter de formato, el parser de temas pre-aprobados, la auditoría fáctica y los endpoints REST:

```bash
PYTHONPATH=backend ./.venv/bin/python -m pytest backend/tests/ -v
```

Resultado esperado:
```
backend/tests/test_api.py::test_api_health PASSED
backend/tests/test_api.py::test_api_temario PASSED
backend/tests/test_api.py::test_api_catalog PASSED
backend/tests/test_api.py::test_api_preapproved PASSED
backend/tests/test_api.py::test_api_active_lesson_7 PASSED
backend/tests/test_api.py::test_api_validate_endpoint PASSED
backend/tests/test_linter.py::test_valid_markdown_passes PASSED
backend/tests/test_linter.py::test_forbidden_code_block_fails PASSED
backend/tests/test_linter.py::test_invalid_header_depth_fails PASSED
backend/tests/test_linter.py::test_missing_intro_fails PASSED
backend/tests/test_preapproved_parser.py::test_parse_all_lessons PASSED
backend/tests/test_preapproved_parser.py::test_topic_6_structure PASSED

============================= 12 passed in 50s ==============================
```

---

## 📁 Estructura del Proyecto

```
.
├── backend/
│   ├── app/
│   │   ├── agents/          # Agentes: Orquestador, Catedrático, Editor, FactChecker, Versioner
│   │   ├── harness/         # Motor de arnés, Linter sintáctico y Auditor de citas
│   │   ├── services/        # Ingestión PDF, parser de YouTube y lecciones pre-aprobadas
│   │   ├── config.py        # Configuración centralizada Pydantic V2
│   │   └── main.py          # Endpoints API REST (FastAPI)
│   ├── tests/               # Tests unitarios e integrados (pytest)
│   └── requirements.txt     # Dependencias Python
├── frontend/
│   ├── src/                 # Aplicación React, barra de estadísticas en vivo y Skeletons
│   ├── package.json
│   └── vite.config.ts
├── knowledge_base/
│   ├── pdf/                 # Corpus de libros y ensayos en PDF
│   └── transcripts/         # Transcripciones y fuentes multimedia
├── lessons/
│   ├── drafts/              # Borradores en redacción activa
│   └── published/           # Lecciones oficiales publicadas con SemVer
├── AGENTS.md                # Especificación formal de los 5 agentes y prompts
├── ARCHITECTURE.md          # Arquitectura del sistema y flujo de datos
├── CHANGELOG.md             # Historial de versiones del curso
├── MEMORIA.md               # Contexto operativo y decisiones del Catedrático
├── SOURCES_CATALOG.md       # Catálogo indexado de fuentes RAG (4.042 chunks)
├── TEMARIO.md               # Plan de estudios integral de 16 temas
├── VALIDATION_RULES.md      # Heurísticas de validación y tolerancia cero
├── .gitignore               # Protección estricta de secretos y caches
└── README.md                # Documentación principal del repositorio
```

---

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Consulta el archivo [LICENSE](LICENSE) para más detalles.
