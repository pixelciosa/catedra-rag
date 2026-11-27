# VALIDATION_RULES.md: Heurísticas de Validación y Tolerancia Cero

Este documento establece las reglas canónicas, heurísticas y algoritmos de prueba que el motor del arnés (`harness/linter.py` y `harness/auditor.py`) aplica automáticamente a cada lección generada o editada.

---

## 1. Estructura y Reglas Sintácticas de Formato Markdown

### Regla 1.1: Encabezado Inicial Canónico y Jerarquía
* **Nivel 1 (`# `):** Permitido **exclusivamente una vez** al inicio del documento con el estándar unificado:
  ```markdown
  # **TRANSCRIPCIÓN MAGISTRAL: TEMA X**

  **Curso:** Introducción a la Filosofía y Pensamiento Crítico para IA

  **Módulo X:** [Nombre del Módulo según TEMARIO.md]

  **Tema:** [Título del Tema]
  ```
* **Nivel 2 (`## `):** Reservado para los **Bloques Temporales Temáticos** con numeración romana y minutaje.
* **Nivel 3 (`### `):** Permitido para subdivisiones conceptuales y análisis de fuentes dentro de cada bloque.
* **PROHIBICIÓN ESTRICTA:** Quedan absolutamente prohibidos los encabezados de nivel 4 o inferior (`####`, `#####`, `######`).
* **Acción de Rechazo:** Si se detecta `####` o superior, el linter genera una infracción `ERR_INVALID_HEADER_DEPTH` y fuerza la conversión a lista con viñetas.

---

### Regla 1.2: Estructura Modular Flexible con Números Romanos
La lección no está atada a 5 títulos rígidos; los bloques se adaptan a la materia y autores específicos del tema, cumpliendo la siguiente arquitectura pedagógica:
1. **Bloque Inicial Obligatorio:** `## I. INTRODUCCIÓN... (Minutos 0 - XX)` (Entrada teatral al aula, interpelación socrática y planteo del conflicto ontológico).
2. **Bloques Temáticos Centrales (Flexibles):** `## II.`, `## III.`, etc., adaptados al tema (Exégesis de textos, análisis técnico-filosófico y contrastes conceptuales).
3. **Bloque de Debate Obligatorio:** `## ... CASOS PRÁCTICOS Y DEBATE APLICADO...` (Dilemas éticos contemporáneos en prosa docente continua).
4. **Bloque de Cierre Obligatorio:** `## ... CONCLUSIÓN, SÍNTESIS Y TAREA DE PENSAMIENTO` (Advertencia humanista final, tarea para la próxima sesión y enlace al siguiente tema).
* **Cantidad de Bloques:** Adaptable (mínimo 4, comúnmente 5 o 6 bloques).
* **Numeración:** Todo `##` lleva un numeral romano, consecutivos desde `I`, sin repetidos ni saltos.
* **Minutajes:** Cada bloque declara `(Minutos X - Y)` con X menor que Y, sin superponerse con otro (pueden compartir el límite). No se comprueba que sumen 90.
* **Acción de Rechazo:** Estas infracciones no se envían al Agente Editor, que reescribiría la lección entera: el borrador queda sin certificar. Para evitarlas, al generar se descarta lo que el modelo escriba a partir de un `##` ajeno al bloque pedido.

---

### Regla 1.3: Prohibición Total de Diagramas ASCII en Bloques de Código
* **Definición de Infracción:** El uso de bloques de código delimitados por triple tilde inversa (```` ``` ````) para dibujar diagramas de flujo, árboles de decisión o cajas de texto mediante caracteres ASCII (`+--+`, `|`, `-->`, `\--/`, `[ ]`, etc.).
* **Razón Pedagógica:** El curso prioriza la elocuencia dialéctica y el pensamiento conceptual expresado en prosa articulada, no el esquematismo reduccionista.
* **Acción de Rechazo:** Si se detecta cualquier bloque ` ``` `, el linter emite `ERR_FORBIDDEN_CODE_DIAGRAM` y exige al Agente Editor convertir el contenido a una lista descriptiva narrada con viñetas o texto analítico.

---

### Regla 1.4: Elementos Tipográficos Permitidos
* Texto en párrafos continuos y oratoria universitaria.
* Formato de énfasis: `**negrita**` e `*itálica*`.
* Listas no ordenadas con viñetas (`*` o `-`) y ordenadas numeradas (`1.`, `2.`, etc.).
* Acotaciones de dramatización socrática entre paréntesis (ej. `(Pausa reflexiva. Miro a los estudiantes de la primera fila)`).

---

## 2. Heurísticas de Validación Fáctica y Tolerancia Cero a Alucinaciones

### Regla 2.1: Verificación de Citas Directas
* Toda frase entrecomillada de 6 palabras o más, sea cual sea su autor, debe aparecer literalmente en alguna fuente de `/knowledge_base/` (se toleran artefactos de extracción de PDF y erratas mínimas).
* La firma que acompaña a una cita debe existir y corresponder a la página o minuto donde está el texto.
* Una firma sin comillas (paráfrasis) la evalúa un revisor LLM contra el texto de esa fuente; sin veredicto legible, se rechaza.
* La lección necesita al menos `MIN_VERIFIED_CITATIONS` citas o paráfrasis verificadas. No se consulta Internet.
* Los párrafos con citas rechazadas se reescriben (hasta 3 intentos). La publicación se bloquea si queda alguna.
* **Límites conocidos:** no se detectan atribuciones sin comillas ni firma, ni citas en cursiva o de menos de 6 palabras.

### Regla 2.2: Trazabilidad Obligatoria de Fuentes
* Cada concepto o cita extraída de la base documental debe llevar insertada su firma canónica estandarizada:
  * Formato Libros/PDF: `[Autor_TítuloAbreviado_CapX_PágY]` (ej. `[George Orwell_1984_Pag204]`).
  * Formato Audiovisual/YouTube: `[Autor_VideoSlug_MinMM:SS]` (ej. `[Karen Hao_AgendaOcultaChatGPT_Min05:12]`).

### Regla 2.3: Reutilización de Citas
Una cita textual (entre comillas, en cursiva con firma o en bloque `>` con firma), entera o en parte:
1. **Primera aparición:** se presenta como nueva. No puede decirse que ya se citó o leyó (`ERR_FALSE_RECALL`).
2. **Segunda aparición:** permitida si se retoma porque aporta algo, y el texto dice expresamente que vuelve sobre ella (*como ya citamos*, *volvamos a la cita de…*, *recuerden este pasaje*) (`ERR_REPEATED_CITATION` si no).
3. **Tercera o posterior:** prohibida (`ERR_CITATION_OVERUSED`).
* El arnés reescribe el párrafo afectado (hasta 3 intentos) y vuelve a auditar las citas. El Catedrático recibe cuántas veces se usó cada cita.
* **Límites conocidos:** los reconocimientos se detectan con listas de fórmulas; una redacción distinta puede rechazarse o pasar inadvertida. La utilidad de retomar la cita se pide en el prompt, pero no se valida. No cuentan las paráfrasis ni las frases propias repetidas, ni las citas sin firma de menos de 8 palabras (suelen ser títulos de obras). Tampoco se detecta un bloque redactado de más sin su propio encabezado.

### Regla 2.4: Integridad de la Fuente (impide publicar)
* **Texto copiado sin comillas** (`unquoted_source`): 15 o más palabras seguidas iguales a una fuente fuera de una cita marcada.
* **Cita demasiado larga** (`quote_too_long`): más de 60 palabras.
* **Cita cortada** (`quote_truncated`): empieza o termina a mitad de una frase de la fuente. `[...]` marca un corte intencionado.
* **Párrafo a medias** (`truncated_paragraph`): termina sin puntuación.
* El arnés reescribe el párrafo afectado y ofrece como reemplazo el banco de frases completas extraído de las fuentes.
* **Límites conocidos:** no detecta copias de menos de 15 palabras ni paráfrasis muy cercanas; con erratas de extracción del PDF puede no juzgar un corte.

### Regla 2.5: Estilo (solo avisa)
Al redactar, el bloque que incumple se vuelve a pedir; lo que no se logre aparece como aviso en el informe de formato.
* Lección de 35.000 a 42.000 caracteres, repartidos según los minutos de cada bloque.
* Párrafos de hasta 80 palabras; «debemos» una vez por bloque y cinco por lección.
* Frases propias de 8 palabras o más sin repetir.
* La primera mención de un personaje de novela dice que lo es (fichas en `config/works.json`).
* **Límite conocido:** la repetición de ideas con otras palabras no se valida; se reduce con el guion previo.

---

## 3. Matriz de Severidad de Fallos del Arnés

| Código de Error | Tipo | Severidad | Acción del Arnés |
| :--- | :--- | :--- | :--- |
| `ERR_FORBIDDEN_CODE_DIAGRAM` | Formato | CRÍTICA | Rechazo automático -> Agente Editor (Intento 1..3) |
| `ERR_INVALID_HEADER_DEPTH` | Formato | ALTA | Rechazo automático -> Agente Editor (Intento 1..3) |
| `ERR_MISSING_INTRO_BLOCK` | Estructura | ALTA | Rechazo automático -> Agente Editor / Catedrático |
| `ERR_MISSING_DEBATE_BLOCK` | Estructura | ALTA | Rechazo automático -> Agente Editor / Catedrático |
| `ERR_MISSING_CLOSURE_BLOCK` | Estructura | ALTA | Rechazo automático -> Agente Editor / Catedrático |
| `ERR_BLOCK_UNNUMBERED`, `ERR_DUPLICATE_BLOCK`, `ERR_BLOCK_ORDER` | Estructura | ALTA | Borrador sin certificar; publicación bloqueada |
| `ERR_BLOCK_MINUTES`, `ERR_BLOCK_OVERLAP` | Estructura | ALTA | Borrador sin certificar; publicación bloqueada |
| `ERR_REPEATED_CITATION`, `ERR_CITATION_OVERUSED`, `ERR_FALSE_RECALL` | Redacción | ALTA | Reescritura del párrafo (Intento 1..3) |
| `unquoted_source`, `quote_too_long`, `quote_truncated`, `truncated_paragraph` | Fáctico | CRÍTICA | Reescritura del párrafo; publicación bloqueada |
| `WARN_*` | Estilo | AVISO | Nueva versión del bloque al redactar; no bloquea |
| `ERR_UNVERIFIED_CITATION` | Fáctico | CRÍTICA | Rechazo automático -> Agente Catedrático (Intento 1..3) |
| `ERR_MISSING_TRACEABILITY` | Fáctico | MEDIA | Agente Gestor de Conocimiento inyecta firma canónica |

---

## 4. Máquina de Estados del Ciclo de Vida

El estado de cada tema se evalúa de forma dinámica y determinista según la presencia de archivos y el resultado de la auditoría:

```
  [ PENDIENTE ] ───► [ EN CURSO ] ───► [ EN REVISIÓN ] (Si hay observaciones de citas/formato)
                           │                  ▲
                           ▼                  │
                    [ APROBADA ] ─────────────┘
                           │
                           ▼ (Acción explícita del usuario: "Publicar Lección")
                    [ PUBLICADA ]
```

* **`PENDIENTE`:** Sin borrador generado ni archivo publicado.
* **`EN CURSO`:** Borrador generado en `lessons/drafts/` en proceso de desarrollo.
* **`EN REVISIÓN`:** Borrador generado pero con observaciones de formato o citas pendientes de solventar.
* **`APROBADA`:** Cumplimiento del 100% en linter sintáctico y verificación fáctica, lista para confirmación del usuario.
* **`PUBLICADA`:** Archivo oficial persistido en `lessons/published/tema_XX_*.md` y registrado en `CHANGELOG.md`.
