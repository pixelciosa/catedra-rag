# MEMORIA.md: Contexto Operativo y Registro de Decisiones

## 1. Perfil y Filosofía del Curso
* **Nombre del Curso:** *Filosofía, Sociología y Ética de la Inteligencia Artificial*.
* **Voz y Tono del Catedrático:** 
  * Perfil: PhD Humanista con cosmovisión clásica/cristiana, científico de datos y crítico mordaz de la tecnocracia y el reduccionismo materialista.
  * Dinámica Pedagógica: Diálogo socrático intenso, interpelación directa a los alumnos de ingeniería, metáforas computacionales cruzadas con metafísica clásica (Logos, Telos, Eudaimonia, Doxa vs Episteme, Prius vs Posterius).
  * Duración estándar de cada clase: 90 minutos estructurados en bloques con números romanos (I. Introducción, bloques centrales temáticos, debate con casos prácticos, cierre/síntesis/tarea de pensamiento).
  * Extensión calibrada: 35.000 a 42.000 caracteres (guion casi completo), en párrafos cortos y con voz de aula.

---

## 2. Decisiones de Formato Inmutables
* **Jerarquía de Encabezados:** Únicamente `#` (H1), `##` (H2 con números romanos) y `###` (H3).
* **Encabezado Inicial Canónico:**
  ```markdown
  # **TRANSCRIPCIÓN MAGISTRAL: TEMA X**

  **Curso:** Introducción a la Filosofía y Pensamiento Crítico para IA

  **Módulo X:** [Nombre del Módulo según TEMARIO.md]

  **Tema:** [Título del Tema]
  ```
* **Tipografía y Estilo:** Texto continuo con uso de `**negrita**`, `*itálica*`, viñetas (`*` / `-`) y listas numeradas (`1.`).
* **Regla de Cero Diagramas en Código:** Queda terminantemente PROHIBIDO el uso de bloques de código (fenced code blocks triple backticks ` ``` `) para diagramas ASCII, árboles de decisión, cajas de texto o flujos. El linter del arnés rechaza automáticamente cualquier texto con estas estructuras.

---

## 3. Infraestructura de Modelos y Proveedores
* **Modelo Principal:** `nvidia/nemotron-3.5-super-vl-120b-a12b` vía endpoint NVIDIA NIM (`https://integrate.api.nvidia.com/v1`).
* **Autenticación:** `NVIDIA_API_KEY` almacenada de forma segura en archivo `.env`.
* **Motor Vectorial:** ChromaDB con 4.042 fragmentos vectorizados (13 libros PDF + 6 transcripciones de YouTube con minutaje).

---

## 4. Estrategias de Optimización de Tokens y Eficiencia de Flujo
* **Generación Modular por Bloques:** El Agente Catedrático redacta de manera secuencial los bloques temporales para garantizar la densidad pedagógica requerida.
* **Bucle de Validación Determinista:** MarkdownLinter -> EditorAgent (hasta 3 intentos) -> CitationAuditor -> FactCheckerAgent (hasta 3 intentos).
* **Confirmación de Usuario:** El paso a estado *Publicado* (SemVer en `/lessons/published/`) requiere aprobación y confirmación explícita del usuario.

---

## 5. Estado Actual del Temario
* **Lecciones Pre-Aprobadas:** Temas 1 a 6 (parseadas y auditadas desde `WIP Lecciones pre aprobadas.md`).
* **Lección en Curso:** **Tema 7: La Vigilancia Orwelliana y el Control del Pensamiento** (Borrador en `lessons/drafts/tema_07_borrador.md` en revisión del usuario).
* **Siguiente Lección en Cola:** **Tema 8: El Hedonismo de Huxley como Herramienta de Dominio** (*Un mundo feliz*, Hipnopedia, Soma moderno / dopamina algorítmica).
