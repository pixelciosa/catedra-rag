# 🏛️ Cátedra-AI-Lesson-Engine

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.0+-61DAFB.svg?style=flat&logo=react)](https://reactjs.org)
[![Vite](https://img.shields.io/badge/Vite-5.0+-646CFF.svg?style=flat&logo=vite)](https://vitejs.dev)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG_Vector_Store-orange.svg?style=flat)](https://trychroma.com)
[![NVIDIA NIM](https://img.shields.io/badge/NVIDIA_NIM-API-76B900.svg?style=flat&logo=nvidia)](https://build.nvidia.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **Plataforma de Ingeniería de Arnés y Orquestación Multi-Agente para la Generación, Validación Fáctica y Publicación Oficial de Lecciones Universitarias Magistrales (90 minutos) sobre Filosofía, Sociología y Ética de la Inteligencia Artificial.**

---

## 🌟 Descripción General

**Cátedra-AI-Lesson-Engine** es un entorno interactivo y automatizado diseñado para redactar guiones magistrales de nivel doctorado (PhD). Cruza con rigor la metafísica clásica y cristiana (Sócrates, Platón, Aristóteles, Boecio, Mounier, Schopenhauer, Marco Aurelio) con la arquitectura computacional moderna (Transformers, Espacios Latentes, Funciones de Pérdida, Backpropagation, RLHF).

El sistema se apoya en un **arnés de validación (*Harness Engineering*)**: un linter de formato y una auditoría que compara cada cita y firma con las fuentes indexadas (PDFs y transcripciones de video con minutaje). Una lección que no supera ambas no se puede publicar. Las mediciones de antes y después están en [docs/CASO_DE_ESTUDIO.md](docs/CASO_DE_ESTUDIO.md).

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
│  (RAG ChromaDB)  │         │    (LLM en NIM)   │         │  (Linter Formato) │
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
3. **Agente Catedrático (`LecturerAgent`):** Redacta el guion oral de 90 minutos (~35.000 a 42.000 caracteres) con voz docente solemne, dialéctica socrática e interpelación a los estudiantes.
4. **Agente Editor Estilístico (`EditorAgent`):** Audita la jerarquía de encabezados (`H1-H3`), prohíbe diagramas ASCII en bloques de código y estructura la narrativa.
5. **Agente Fact-Checker (`FactCheckerAgent`):** Reescribe los párrafos cuyas citas rechaza la auditoría; un revisor LLM evalúa las paráfrasis con firma.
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
* Clave de API de [NVIDIA NIM](https://build.nvidia.com) y un modelo de chat disponible en su catálogo.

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
# Cualquier modelo de chat del catálogo (Gemma 4 31B se retiró el 2026-11-24)
LLM_MODEL=nvidia/nemotron-3.5-super-vl-120b-a12b
```

El corpus (PDFs con derechos de autor) y el índice no se incluyen en el repositorio: coloque sus fuentes en `knowledge_base/pdf/` y ejecute la ingestión (`POST /api/ingest`).

### 3. Backend (FastAPI & ChromaDB)
```bash
# Crear entorno virtual e instalar dependencias
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

# Modelo de embeddings multilingüe (487 MB, una sola vez)
(cd backend && python -m scripts.download_embedding_model)

# Solo si ya existía un índice creado con MiniLM
(cd backend && python -m scripts.reindex)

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

Pruebas con `pytest` del linter, el parser, la auditoría de citas, la reparación, la publicación, el cliente LLM, los embeddings y la API:

```bash
(cd backend && ../.venv/bin/python -m pytest)
```

### Evaluaciones

```bash
(cd backend && ../.venv/bin/python -m evals.eval_retrieval mi_etiqueta)   # recuperación, sin LLM
(cd backend && ../.venv/bin/python -m evals.run_lessons mi_etiqueta)      # 5 lecciones, usa la API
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
