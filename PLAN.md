# PLAN MAESTRO: Cátedra-AI-Lesson-Engine

## 1. Visión General del Sistema
**Cátedra-AI-Lesson-Engine** es una plataforma web modular, autocontenida y dockerizada, diseñada para la asistencia en la investigación, redacción magistral, edición, control de cambios y validación fáctica rigurosa de las lecciones del curso universitario: *"Filosofía, Sociología y Ética de la Inteligencia Artificial"*.

El sistema opera bajo una arquitectura de **Harness Engineering** (arnés de orquestación, validación determinista y auto-corrección de agentes LLM), asegurando que el contenido generado mantenga la profundidad filosófica, el tono pedagógico socrático/PhD y la estricta adherencia a las normas de citación y restricciones de formato.

---

## 2. Pila Tecnológica Recomendada (Local & Docker-Ready)

### Backend (Motor de IA, RAG y Orquestación)
* **Lenguaje & Framework:** Python 3.11+ con **FastAPI** (asíncrono, tipado estricto con Pydantic v2, generación automática de OpenAPI docs).
* **Motor LLM:** Google Gemini API (`gemini-2.5-pro` para Catedrático y Fact-Checker; `gemini-2.5-flash` para Ingestión, Formateo y Versionado).
* **Pipeline RAG & Vector Store:** 
  * **ChromaDB** o **Qdrant Embedded / Docker** (persistencia en disco en `/knowledge_base/index/`).
  * **Embeddings:** `text-embedding-004` (Google Gemini) o modelos locales (`sentence-transformers/all-mpnet-base-v2` como fallback offline).
  * **Extracción de Documentos:** `PyPDF` / `pdfplumber` para PDFs; `youtube-transcript-api` y `yt-dlp` / Whisper local para transcripciones audiovisuales.
* **Harness Engine:** Bucle determinista de validación con hasta 3 reintentos (`workflow_harness.py`), AST / regex validators para formato markdown.

### Frontend (Interfaz de Usuario y Editor Markdown)
* **Framework:** **React 19 + Vite + TypeScript** o **Next.js**.
* **Estilizado:** Vanilla CSS con Variables de Diseño Modernas (Dark Mode universitario/filosófico, tipografía serif/sans de alto contraste: *Cinzel / Playfair Display* para títulos y *Inter / JetBrains Mono* para lectura/código).
* **Editor Markdown:** Editor split-screen enriquecido (basado en Monaco Editor o CodeMirror 6 + Markdown Preview interactivo con visor de citas, diffs de versiones e inspector de logs de agentes).
* **Comunicación en Tiempo Real:** Server-Sent Events (SSE) o WebSockets para streaming de la redacción del Agente Catedrático y traza en vivo del arnés de validación.

### Infraestructura y Despliegue
* **Docker & Docker Compose:**
  * `docker-compose.yml` con servicios aislados:
    * `backend`: API FastAPI, workers de ingestión, orquestador de agentes.
    * `frontend`: Servidor web Nginx / Vite SPA.
    * `volumes`: Mapeo directo de carpetas del host (`/knowledge_base`, `/lessons`, `/logs`, `/config`) para persistencia transparente de archivos Markdown y bases vectoriales.

---

## 3. Estructura de Documentación y Configuración Raíz

El proyecto se regirá por la siguiente matriz de especificaciones canónicas:

1. **`ARCHITECTURE.md`**: Definición de la topología de carpetas, contratos de interfaces (REST/SSE), modelo de datos y la Máquina de Estados Finitos (FSM) del ciclo de vida de una lección (`Draft` -> `Validating` -> `Refining` -> `Approved` -> `Archived`).
2. **`AGENTS.md`**: Especificación exhaustiva de los 5 agentes especializados + el Agente Orquestador:
   * **Agente Orquestador (Master Harness Dispatcher):** Coordinador general e interfaz directa con el usuario.
   * **a) Agente Gestor de Conocimiento e Ingestión:** ETL, chunking semántico, metadatos y catálogo de fuentes (`SOURCES_CATALOG.md`).
   * **b) Agente Catedrático:** Generación del guion magistral (90 min, tono PhD humanista/cristiano, contra-tecnocracia, socrático).
   * **c) Agente Editor Estilístico:** Formato H1/H2/H3, viñetas, listas, prohibición estricta de diagramas ASCII en bloques de código.
   * **d) Agente Fact-Checker / Validador:** Auditoría de citas contra `/knowledge_base/` y web, tolerancia cero a citas apócrifas.
   * **e) Agente Versionador:** Versionado semántico (vX.Y.Z), registro en `CHANGELOG.md` e historial de diferencias.
3. **`WORKFLOW_HARNESS.md`**: Protocolo de ejecución del arnés, bucles de reintento (máximo 3 intentos por etapa con retroalimentación correctiva directa), y barreras de contención contra alucinaciones.
4. **`VALIDATION_RULES.md`**: Heurísticas matemáticas y lógicas de validación documental, reglas sintácticas de formato Markdown y matrices de verificación cruzada.
5. **`MEMORIA.md`**: Registro vivo del contexto del curso, decisiones arquitectónicas, directrices de estilo consolidadas y técnicas de ahorro de tokens.
6. **`TODO.md`**: Backlog operativo de tareas agrupadas por fases de desarrollo.
7. **`QUESTIONS.md`**: Bitácora de dudas técnicas y requerimientos pendientes de confirmación con el usuario.

---

## 4. Arquitectura de Agentes y Flujo del Arnés (Harness Lifecycle)

```
 [Usuario] ──(Petición / Prompt)──> [Agente Orquestador]
                                          │
    ┌─────────────────────────────────────┴─────────────────────────────────────┐
    ▼                                                                           ▼
[1. Ingestión & RAG]                                                    [2. Redacción]
- Procesa PDFs y Transcripciones                                         - Consulta RAG
- Genera SOURCES_CATALOG.md                                              - Agente Catedrático
- Actualiza Vector Store                                                 - Guion 90 min (Tema 7+)
    │                                                                           │
    └─────────────────────────────┬─────────────────────────────────────────────┘
                                  ▼
                     [3. Validación de Formato] ◄──── (Retry Loop 1..3 si falla)
                     - Agente Editor Estilístico
                     - Verificación AST: Sólo H1, H2, H3, Viñetas, Negritas
                     - Rechazo absoluto de diagramas en bloques de código
                                  │ (Pasa formato)
                                  ▼
                     [4. Auditoría de Citas (Fact-Check)] ◄── (Retry Loop 1..3 si falla)
                     - Agente Fact-Checker
                     - Cotejo exacto contra /knowledge_base/ e Internet
                     - Aislamiento de fuentes y marcas de tiempo
                                  │ (Aprobado)
                                  ▼
                     [5. Versionado & Publicación]
                     - Agente Versionador
                     - Creación de vX.Y.Z en /lessons/
                     - Actualización de CHANGELOG.md y MEMORIA.md
                                  │
                                  ▼
                        [Salida al Usuario]
```

---

## 5. Módulos Funcionales Detallados

### Módulo 1: Agente Gestor de Conocimiento e Ingestión
* **Monitoreo de Directorios:** Escaneo de `/knowledge_base/pdf/` y `/knowledge_base/transcripts/`.
* **Procesador de Audio/Video:** Descarga de transcripciones de YouTube mediante URL, limpieza de ruido fonético, normalización de marcas de tiempo y segmentación por ponentes.
* **Chunking Semántico Consciente:** Fragmentación por ideas filosóficas completas (respetando párrafos lógicos y capítulos, tamaño aproximado 500-1000 tokens con overlap de 15%).
* **Firma de Trazabilidad Unificada:** Asignación de identificadores canónicos `[Autor_Obra_Cap/Pág]` o `[Autor_Video_MinMM:SS]`.
* **Catálogo Vivo (`SOURCES_CATALOG.md`):** Generación y mantenimiento automático del inventario de referencias disponibles.

### Módulo 2: Agente Catedrático & Motor de Generación
* **Lectura del Temario:** Inicio con el **Tema 7: La Vigilancia Orwelliana y el Control del Pensamiento** (Neolengua, Doble Pensar, Panóptico Digital, scoring social vs dignidad del hombre).
* **Estructura Pedagógica de 90 Minutos:**
  1. *Introducción y Contexto Dramático (Minutos 0 - 15)*: Captura de atención socrática, apertura del dilema existencial.
  2. *Desarrollo Teórico y Conceptual (Minutos 15 - 45)*: Exégesis filosófica profunda, conceptos en griego/latín/alemán cuando aplique, analogías de ciencia de datos/sistemas.
  3. *Análisis Documental y Crítica Tecnocrática (Minutos 45 - 70)*: Confrontación de textos fuente, preguntas socráticas a los alumnos.
  4. *Debate Aplicado y Sistemas de Control (Minutos 70 - 80)*: Casos del mundo real (algoritmos predictivos, IA generativa, vigilancia masiva).
  5. *Cierre, Síntesis y Tarea Ascética (Minutos 80 - 90)*: Reflexión moral y lecturas para la siguiente sesión.
* **Tono y Voz:** PhD humanista, cristiano, experto en ciencia de datos, implacable contra la deshumanización tecnocrática, riguroso y elocuente.

### Módulo 3: Arnés de Validación y Agente Editor
* **Linter Sintáctico Determinista:**
  * Regex y parser Markdown que detecta y rechaza inmediatamente cualquier bloque ` ``` ` con diagramas ASCII, árboles de caracteres o cajas.
  * Validador de jerarquía: solo `#` (H1 para título general), `##` (H2 para bloques de tiempo), `###` (H3 para subsecciones).
  * Admisión única de listas viñeteadas (`*` o `-`), listas numeradas (`1.`), párrafos en texto regular, negritas (`**`) e itálicas (`*`).
* **Protocolo de Corrección Automática:** Si el linter falla, el error exacto se inyecta en el prompt del Agente Editor para reescribir la sección sin necesidad de regenerar todo el guion desde cero.

### Módulo 4: Agente Fact-Checker y Tolerancia Cero a Alucinaciones
* **Extracción de Aserciones:** Parseo de todas las citas entrecomilladas, referencias de autor (Sócrates, Platón, Orwell, Huxley, Salbuchi, Rifkin, Huff, Hao, LeCun, etc.) e interpretaciones doctrinales.
* **Cotejo Vectorial y Booleano:** Búsqueda en el índice de `/knowledge_base/index/` del fragmento citado.
* **Regla de Tres Vías:**
  * *Verificada en Knowledge Base*: Pasa con su etiqueta de trazabilidad.
  * *Verificada en Web Confiable*: Se documenta la referencia externa si no estaba en el repositorio local.
  * *No Encontrada / Alucinada*: Se activa rechazo obligatorio en el arnés para reformular la cita o eliminar la aseveración espuria.

### Módulo 5: Interfaz Web y Editor Integrado
* **Dashboard de Cátedra:** Selector de temas del `TEMARIO.md`, visor de progreso de lecciones.
* **Centro de Ingestión:** Carga drag-and-drop de PDFs y caja de ingreso de enlaces de YouTube con log de indexación en tiempo real.
* **Editor Dual:** Vista lado a lado (Markdown crudo con linter de reglas en vivo + vista previa renderizada).
* **Historial & Changelog:** Visor interactivo de versiones con diff visual (líneas añadidas/eliminadas) y rollback seguro.

---

## 6. Fases de Implementación Propuestas

1. **Fase 0: Cimientos de Configuración & Documentación** (Crear `ARCHITECTURE.md`, `AGENTS.md`, `WORKFLOW_HARNESS.md`, `VALIDATION_RULES.md`, `MEMORIA.md`, `TODO.md`, `QUESTIONS.md`).
2. **Fase 1: Motor de Ingestión, Procesamiento y RAG** (Parsers de PDF/YouTube, segmentador semántico, base vectorial ChromaDB y generador de `SOURCES_CATALOG.md`).
3. **Fase 2: Arnés de Orquestación & Agentes Especializados** (Implementación de los 5 agentes en Python con FastAPI y el bucle de validación de 3 reintentos).
4. **Fase 3: Aplicación Web & Entorno Dockerizado** (Frontend en React/Vite, editor Markdown interactivo, API REST/SSE, `Dockerfile` y `docker-compose.yml`).
5. **Fase 4: Generación Piloto y Validación del Tema 7** (Ejecución del flujo completo con "La Vigilancia Orwelliana y el Control del Pensamiento", auditoría de citas y publicación de v1.0.0).

---
*Documento preparado por el Arquitecto de Harness Engineering e Ingeniero Senior de Sistemas de IA.*
