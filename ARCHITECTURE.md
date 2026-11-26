# ARCHITECTURE.md: Arquitectura del Sistema Cátedra-AI-Lesson-Engine

## 1. Topología del Proyecto y Directorios

El sistema está estructurado para operar de manera desacoplada, reproducible y contenerizada mediante Docker, persistiendo datos y fuentes en el host local:

```
.
├── ARCHITECTURE.md                # Definición arquitectónica y Máquina de Estados (FSM)
├── AGENTS.md                      # Especificación de roles, prompts y configuración de los 5 agentes + Orquestador
├── WORKFLOW_HARNESS.md            # Protocolo del arnés, bucle de orquestación y reintentos (hasta 3)
├── VALIDATION_RULES.md            # Heurísticas de contraste documental y linter sintáctico de formato
├── PLAN.md                        # Plan maestro de implementación del sistema
├── MEMORIA.md                     # Registro vivo de contexto, optimización de tokens y directrices
├── TODO.md                        # Backlog de tareas por fases
├── QUESTIONS.md                   # Bitácora de decisiones y acuerdos técnicos
├── TEMARIO.md                     # Programa integral oficial del curso (16 Temas)
├── SOURCES_CATALOG.md             # Catálogo unificado de fuentes indexadas con firmas de metadatos
├── CHANGELOG.md                   # Historial de versiones y auditoría de cambios
├── .env                           # Variables de entorno secretas (NVIDIA_API_KEY, etc.)
├── .env.example                   # Plantilla de configuración
├── docker-compose.yml             # Orquestación de contenedores (Frontend + Backend + Volúmenes)
│
├── knowledge_base/                # Repositorio documental para RAG
│   ├── pdf/                       # Libros, ensayos y papers en formato PDF
│   ├── transcripts/               # Transcripciones y síntesis estructuradas de videos y audios
│   └── index/                     # Base de datos vectorial persistente (ChromaDB)
│
├── lessons/                       # Repositorio de lecciones versionadas (.md)
│   ├── drafts/                    # Borradores en proceso de edición y validación
│   └── published/                 # Lecciones finales aprobadas (ej. tema_07_v1.0.0.md)
│
├── logs/                          # Registros de auditoría, trazas del arnés y métricas
│   ├── harness_runs.log           # Bitácora de ejecuciones y reintentos del arnés
│   ├── llm_calls.jsonl            # Tokens, latencia y costo de cada llamada al LLM
│   └── harness_metrics.jsonl      # Totales por lección
│
├── config/                        # Archivos de configuración runtime
│   └── harness_config.json        # Configuración de referencia (el código usa .env y config.py)
│
├── backend/                       # Motor FastAPI, Ingestión, RAG y Agentes
│   ├── app/
│   │   ├── main.py                # Servidor FastAPI y endpoints REST
│   │   ├── config.py              # Gestión de configuraciones y .env
│   │   ├── agents/                # Implementación de los 5 agentes + Orquestador
│   │   │   ├── base.py            # Clase base abstracta de agente y cliente NVIDIA NIM
│   │   │   ├── orchestrator.py    # Agente Orquestador (Master Dispatcher)
│   │   │   ├── knowledge_mgr.py   # Agente Gestor de Conocimiento e Ingestión
│   │   │   ├── lecturer.py        # Agente Catedrático (PhD, 90 min, socrático)
│   │   │   ├── editor.py          # Agente Editor Estilístico (H1/H2/H3, anti-código ASCII)
│   │   │   ├── fact_checker.py    # Agente Fact-Checker / Validador
│   │   │   └── versioner.py       # Agente Versionador (publicación, CHANGELOG)
│   │   ├── harness/               # Motor de validación y control de bucles
│   │   │   ├── engine.py          # Bucle de validación determinista (Retry Loop 1..3)
│   │   │   ├── linter.py          # Validador de formato y restricciones Markdown
│   │   │   ├── auditor.py         # Verificación de citas y paráfrasis contra el corpus
│   │   │   └── repair.py          # Reescritura de los párrafos con citas rechazadas
│   │   └── services/              # Servicios auxiliares
│   │       ├── rag_service.py     # Cliente ChromaDB y búsqueda semántica
│   │       ├── embeddings.py      # e5 multilingüe (ONNX) o MiniLM
│   │       ├── citations.py       # Extracción y comparación léxica de citas
│   │       ├── telemetry.py       # Registro de tokens, latencia y costo
│   │       ├── youtube_parser.py  # Extracción y limpieza de subtítulos de YouTube
│   │       └── pdf_extractor.py   # Extracción de texto y metadatos de PDFs
│   ├── Dockerfile                 # Contenedor backend Python 3.11
│   └── requirements.txt           # Dependencias de backend
│
└── frontend/                      # Aplicación Web React + Vite + TypeScript
    ├── src/                       # Aplicación React (App.tsx, main.tsx, index.css)
    ├── Dockerfile                 # Contenedor frontend Nginx / Vite SPA
    └── package.json               # Dependencias de frontend
```

---

## 2. Máquina de Estados Finitos (FSM) del Ciclo de Vida de una Lección

Cada lección transita por un ciclo de vida estrictamente gobernado por el arnés:

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> INGESTING : Carga de Nuevas Fuentes
    INGESTING --> KNOWLEDGE_READY : Indexación y Catalogación Completa
    
    KNOWLEDGE_READY --> DRAFTING : Solicitud de Tema (Orquestador -> Catedrático)
    DRAFTING --> FORMAT_AUDITING : Guion 90 min Generado
    
    FORMAT_AUDITING --> FORMAT_FIXING : Falla Formato (H4+, ASCII diagrams, código)
    FORMAT_FIXING --> FORMAT_AUDITING : Reintento Editor (Hasta 3 veces)
    FORMAT_FIXING --> ESCALATED_ERROR : 3 Reintentos Fallidos
    
    FORMAT_AUDITING --> FACT_CHECKING : Formato Aprobado
    
    FACT_CHECKING --> CITATION_FIXING : Cita No Verificada / Alucinación
    CITATION_FIXING --> FACT_CHECKING : Reintento Catedrático/Fact-Checker (Hasta 3 veces)
    CITATION_FIXING --> ESCALATED_ERROR : 3 Reintentos Fallidos
    
    FACT_CHECKING --> USER_REVIEW : Validación Fáctica Exitosa (100% Citas Validadas)
    
    USER_REVIEW --> EDITING_MANUAL : Usuario solicita ajustes o edita en Markdown
    EDITING_MANUAL --> FORMAT_AUDITING : Re-validación del arnés
    
    USER_REVIEW --> APPROVED_VERSIONING : Usuario Aprueba Lección
    APPROVED_VERSIONING --> PUBLISHED : Agente Versionador genera vX.Y.Z & CHANGELOG.md
    PUBLISHED --> [*]
```

### Definición de Estados:
1. **`IDLE`**: Sistema en espera de comandos del usuario o ingestión de fuentes.
2. **`INGESTING`**: Procesamiento de PDFs, transcripciones de YouTube, chunking semántico y generación de metadatos en `SOURCES_CATALOG.md`.
3. **`KNOWLEDGE_READY`**: Corpus vectorial actualizado y accesible para RAG.
4. **`DRAFTING`**: El Agente Catedrático redacta el guion completo de 90 minutos usando RAG y directrices pedagógicas.
5. **`FORMAT_AUDITING`**: El validador sintáctico del arnés comprueba el cumplimiento estricto de encabezados `#`, `##`, `###`, listas y ausencia de diagramas en bloques de código.
6. **`FORMAT_FIXING`**: El Agente Editor Estilístico corrige las secciones no conformes (bucle de hasta 3 iteraciones).
7. **`FACT_CHECKING`**: El arnés compara cada cita textual y firma con el texto de `/knowledge_base/` y un revisor LLM evalúa las paráfrasis con firma. No se consulta Internet.
8. **`CITATION_FIXING`**: Corrección de citas apócrifas o sin sustento documental (bucle de hasta 3 iteraciones).
9. **`USER_REVIEW`**: El usuario inspecciona el borrador en la interfaz web con el visor de citas y panel de diffs.
10. **`APPROVED_VERSIONING`**: El Agente Versionador calcula el incremento semántico (`v1.0.0`, `v1.1.0`), genera el archivo en `/lessons/published/` y actualiza `CHANGELOG.md` y `MEMORIA.md`.
11. **`ESCALATED_ERROR`**: Si se superan los 3 reintentos en cualquier fase, el arnés congela el proceso y emite una alerta detallada al usuario con el diagnóstico exacto.

---

## 3. Modelo de Comunicación y Contratos de Datos

### Comunicación Inter-Agentes y Orquestación:
* **Entrada Principal:** Petición en lenguaje natural desde la interfaz de usuario dirigida al **Agente Orquestador**.
* **Protocolo Interno:** Invocación modular asíncrona mediante mensajes tipados con esquemas Pydantic (`LessonDraft`, `FormatAuditResult`, `FactCheckReport`, `VersionMetadata`).
* **Generación:** `/api/lessons/generate` responde cuando la lección termina. No hay streaming hacia el frontend.
