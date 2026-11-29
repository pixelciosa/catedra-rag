# 🏛️ Cátedra-AI-Lesson-Engine

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.0+-61DAFB.svg?style=flat&logo=react)](https://reactjs.org)
[![Vite](https://img.shields.io/badge/Vite-5.0+-646CFF.svg?style=flat&logo=vite)](https://vitejs.dev)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG_Vector_Store-orange.svg?style=flat)](https://trychroma.com)
[![NVIDIA NIM](https://img.shields.io/badge/NVIDIA_NIM-API-76B900.svg?style=flat&logo=nvidia)](https://build.nvidia.com)

> **Plataforma de Ingeniería de Arnés y Orquestación Multi-Agente para la Generación, Validación Fáctica y Publicación Oficial de Lecciones Universitarias Magistrales (90 minutos) sobre Filosofía, Sociología y Ética de la Inteligencia Artificial.**

---

![Editor de la lección con temario, vista previa y estadísticas](docs/demo/capturas/01-editor-y-metricas.png)

▶️ [Video de demostración (45 s)](docs/demo/video-demo-motor-generador-lecciones-filosoficas-RAG.mp4)

## 🔍 Qué verifica

**Cada cita se compara con el texto de la fuente** y se informa con su firma:

![Informe de auditoría con citas verificadas contra las fuentes](docs/demo/capturas/02-auditoria-de-citas.png)

**Lo que no cumple se rechaza y se explica por qué:**

![Validación de formato rechazando una lección, con las infracciones detectadas](docs/demo/capturas/03-validacion-rechazada.png)

<details>
<summary>Más capturas: fuentes indexadas y modo lectura</summary>

![Catálogo de libros y videos indexados para el RAG](docs/demo/capturas/04-fuentes-rag.png)

![Lección en modo lectura](docs/demo/capturas/05-modo-lectura.png)

</details>

---

## 📊 Caso de estudio: antes y después

Proyecto de portfolio de ingeniería de IA: partir de un generador que «validaba» cualquier cosa, medirlo y corregirlo.

| Métrica (5 lecciones por corrida) | Antes | Después |
| :--- | ---: | ---: |
| Citas textuales del primer borrador presentes en el corpus | 28% (5 de 18) | 90% (9 de 10) |
| Texto final que no es prosa legible | 46% | 0% |
| Recuperación `hit@8` (34 consultas) | 0,29 | 0,53 |
| Tokens por lección | 115.198 | 77.353 |

Muestra pequeña, una ejecución por corrida y evaluaciones propias. Estas cifras son de la primera iteración; la segunda, centrada en la escritura, usa más llamadas y tokens. **Limitación abierta:** las lecciones cumplen las reglas, pero todavía les falta hilo narrativo para ser buenas clases magistrales.

Método, resultados y límites: [docs/CASO_DE_ESTUDIO.md](docs/CASO_DE_ESTUDIO.md) · [Ejemplos](docs/EJEMPLOS.md) · Próximos experimentos: [docs/PENDIENTES.md](docs/PENDIENTES.md)

---

## 🌟 Descripción General

**Cátedra-AI-Lesson-Engine** es un entorno interactivo y automatizado diseñado para redactar guiones magistrales de nivel doctorado (PhD). Cruza con rigor la metafísica clásica y cristiana (Sócrates, Platón, Aristóteles, Boecio, Mounier, Schopenhauer, Marco Aurelio) con la arquitectura computacional moderna (Transformers, Espacios Latentes, Funciones de Pérdida, Backpropagation, RLHF).

El sistema se apoya en un **arnés de validación (*Harness Engineering*)**: un linter de formato y una auditoría que compara cada cita y firma con las fuentes indexadas (PDFs y transcripciones de video con minutaje). Una lección que no supera ambas no se puede publicar.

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
2. **Agente Gestor de Conocimiento (`KnowledgeManager`):** Ingesta, limpia y vectoriza libros PDF (en fragmentos de unas 250 palabras) y transcripciones de YouTube (en bloques identificados por minuto), generando firmas de trazabilidad (ej. `[George Orwell_1984_Pag204]`, `[Karen Hao_AgendaOcultaChatGPT_Min05:12]`).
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

> La aplicación no tiene autenticación y acepta peticiones de cualquier origen: úsela solo en su equipo, no la exponga a Internet.

### 1. Prerrequisitos
* **Python 3.11** (también para descargar el modelo de embeddings si usa Docker)
* **Docker** con Compose, o **Node.js 18+** y **npm** para ejecutarla sin Docker
* Clave de API de [NVIDIA NIM](https://build.nvidia.com) y un modelo de chat disponible en su catálogo

### 2. Clonar, configurar y preparar

```bash
git clone https://github.com/pixelciosa/catedra-rag.git
cd catedra-rag

# Copiar variables de entorno
cp .env.example .env
```

Edite `.env` y coloque su clave de NVIDIA:
```ini
NVIDIA_API_KEY=nvapi-tuClaveAqui
# Cualquier modelo de chat del catálogo (Gemma 4 31B se retiró el 2026-11-24)
LLM_MODEL=nvidia/nemotron-3.5-super-vl-120b-a12b
```

Instale las dependencias y descargue el modelo de embeddings multilingüe (487 MB, una sola vez; queda en `~/.cache/catedra`):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
(cd backend && python -m scripts.download_embedding_model)
```

### 3a. Ejecutar con Docker

```bash
docker compose up -d --build
```

### 3b. Ejecutar sin Docker

Backend, desde la raíz del proyecto y con el entorno virtual activado:
```bash
PYTHONPATH=backend uvicorn app.main:app --port 8000 --reload
```

Frontend, en otra terminal:
```bash
cd frontend
npm install
npm run dev
```

En ambos casos, abra **[http://localhost:5173](http://localhost:5173)**.

El editor no guarda automáticamente: use **Guardar cambios** para escribir su texto en el borrador del tema. La aplicación pide confirmación antes de descartar cambios al cambiar de tema, regenerar o recargar.

### 4. Cargar las fuentes

El corpus (libros con derechos de autor) y el índice no se incluyen en el repositorio. Coloque sus PDFs en `knowledge_base/pdf/` (nombrados `Titulo-Autor.pdf`, de donde se deducen autor y obra), liste sus videos en `knowledge_base/transcripts/enlaces_youtube.txt` y, con el backend en marcha, ejecute la ingestión, que también regenera `SOURCES_CATALOG.md`:

```bash
curl -X POST http://localhost:8000/api/ingest
```

Las fichas de obras y personajes se editan en `config/works.json`.

Solo si ya tenía un índice creado con la versión anterior (MiniLM), re-indéxelo con `(cd backend && python -m scripts.reindex)`.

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
├── config/                  # Parámetros del arnés y fichas de obras (works.json)
├── docs/                    # Caso de estudio, pendientes y documentos históricos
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
├── SOURCES_CATALOG.md       # Catálogo de las fuentes indexadas
├── TEMARIO.md               # Plan de estudios integral de 16 temas
├── VALIDATION_RULES.md      # Heurísticas de validación y tolerancia cero
├── .gitignore               # Protección estricta de secretos y caches
└── README.md                # Documentación principal del repositorio
```

---

## 📄 Licencia

El **código** se publica bajo la [licencia MIT](LICENSE).

La licencia no cubre el temario ni el material del curso (incluidos los fragmentos de lecciones, las capturas y el video), que quedan con todos los derechos reservados. Las citas de libros y videos pertenecen a sus autores.

Este repositorio no incluye las fuentes, el índice, las lecciones del curso ni los textos generados en las evaluaciones; se publican sus métricas y [dos ejemplos](docs/EJEMPLOS.md).
