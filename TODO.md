# TODO: Registro de Tareas Pendientes

## Fase 0: Configuración y Documentación Base
- [x] Crear `ARCHITECTURE.md` con topología de carpetas y definición de la Máquina de Estados Finitos (FSM).
- [x] Crear `AGENTS.md` con definición formal de los 5 agentes especializados + Agente Orquestador.
- [x] Crear `WORKFLOW_HARNESS.md` con el protocolo de orquestación, reglas de reintentos (hasta 3) y manejo de fallos.
- [x] Crear `VALIDATION_RULES.md` con las heurísticas de contraste documental y linter sintáctico markdown.
- [x] Crear `PLAN.md`, `MEMORIA.md`, `QUESTIONS.md`, `.env.example`, `SOURCES_CATALOG.md` y `config/harness_config.json`.
- [x] Crear estructura de directorios (`/knowledge_base/pdf/`, `/knowledge_base/transcripts/`, `/knowledge_base/index/`, `/lessons/drafts/`, `/lessons/published/`, `/logs/`, `/config/`).

## Fase 1: Motor de Ingestión y RAG
- [x] Implementar módulo de procesamiento y limpieza de PDFs (`pdf_extractor.py`) y transcripciones de YouTube (`youtube_parser.py`).
- [x] Implementar chunker semántico con firmas de trazabilidad únicas (`[Autor_Obra_Pág]` / `[Autor_Video_Min]`).
- [x] Implementar generador y actualizador dinámico de `SOURCES_CATALOG.md` con 14 PDFs y 6 videos.
- [x] Configurar servicio RAG con ChromaDB y embeddings híbridos (`rag_service.py`).
- [x] Indexación completada: 3,892 fragmentos vectorizados en `knowledge_base/index/`.

## Fase 2: Arnés de Orquestación y Agentes
- [x] Implementar cliente base NVIDIA NIM / OpenAI para `google/gemma-4-31b-it` (`base.py`).
- [x] Implementar el Agente Orquestador (Master Harness Controller, `orchestrator.py`).
- [x] Implementar el Agente Gestor de Conocimiento (`knowledge_mgr.py`).
- [x] Implementar el Agente Catedrático con inyección de tono socrático/PhD y estructura de 90 minutos (`lecturer.py`).
- [x] Implementar el Agente Editor Estilístico con validador de formato H1/H2/H3 y filtro anti-código ASCII (`editor.py`).
- [x] Implementar el Agente Fact-Checker con búsqueda de citas en base de conocimiento e Internet (`fact_checker.py`).
- [x] Implementar el Agente Versionador con semver y actualizador de `CHANGELOG.md` (`versioner.py`).
- [x] Configurar el bucle de auto-corrección determinista (hasta 3 reintentos) en `harness/engine.py`.
- [x] Implementar extractor y auditor de lecciones pre-aprobadas (`preapproved_parser.py`).

## Fase 3: Backend FastAPI y Frontend Web Dockerizado
- [x] Crear backend FastAPI con endpoints REST (`main.py`). El streaming SSE no está implementado.
- [x] Crear frontend en React/Vite con modo oscuro universitario y editor Markdown dual interactivo (`App.tsx`, `index.css`).
- [x] Implementar interfaz de carga de fuentes y consola de auditoría del arnés en tiempo real.
- [x] Implementar prepopulación automática y navegación por Temas 1 a 6 con insignias y reportes de auditoría.
- [x] Añadir modos de lectura inmersiva (Split / Preview 100% / Editor) y paneles colapsables.
- [x] Configurar `Dockerfile` (Backend + Frontend) y `docker-compose.yml` para despliegue con un solo comando.

## Fase 4: Generación y Validación de Lecciones
- [ ] Ejecutar prueba de generación del **Tema 7: La Vigilancia Orwelliana y el Control del Pensamiento**.
- [ ] Validar lección generada contra el arnés (linter de formato + fact-checking).
- [ ] Publicar lección aprobada v1.0.0 en `/lessons/published/` y actualizar `CHANGELOG.md`.
