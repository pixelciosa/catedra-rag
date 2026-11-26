# QUESTIONS: Registro de Aclaraciones y Decisiones Técnicas

Este documento registra preguntas de diseño técnico y requerimientos validados con el usuario:

### 1. API Keys y Modelos de Lenguaje
* **Decisión:** Se utilizará el modelo `google/gemma-4-31b-it` a través del endpoint hosted de NVIDIA NIM (`https://integrate.api.nvidia.com/v1`) con autenticación mediante `NVIDIA_API_KEY` alojada en `.env`. La implementación usará la librería estándar OpenAI / httpx compatible con endpoints NIM.
* **Estado:** ✅ Aprobado y Configurado.

### 2. Fuente de Embeddings para RAG
* **Decisión:** Esquema híbrido. Vectorización con soporte para embeddings locales (`sentence-transformers/all-mpnet-base-v2` o `BAAI/bge-m3`) y/o embeddings de API (NVIDIA/Gemini), persistidos localmente en ChromaDB en `/knowledge_base/index/`.
* **Estado:** ✅ Aprobado.

### 3. Puertos Locales para Docker
* **Decisión:** Puerto `8000` para Backend FastAPI y Puerto `5173` para Frontend React/Vite.
* **Estado:** ✅ Aprobado.
