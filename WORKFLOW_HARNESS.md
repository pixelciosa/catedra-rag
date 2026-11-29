# WORKFLOW_HARNESS.md: Arnés de Orquestación y Reglas de Reintento

## 1. Principio del Arnés de Ingeniería (Harness Engineering)

El arnés de **Cátedra-AI-Lesson-Engine** es un marco de control determinista que envuelve la ejecución de los modelos de lenguaje (LLM). Su propósito es garantizar que la creatividad y profundidad filosófica del Agente Catedrático queden confinadas de manera estricta dentro de los límites de formato, tiempo (90 min) y veracidad bibliográfica exigidos por el curso.

El arnés no confía ciegamente en la salida del LLM; somete cada producto intermedio a pruebas sintácticas (linter) y semánticas (fact-checking) antes de permitir la transición al siguiente estado.

---

## 2. Bucle de Orquestación y Flujo de Trabajo

El flujo se divide en etapas secuenciales con compuertas de validación (*Quality Gates*):

```mermaid
flowchart TD
    Start([Inicio: Solicitud de Lección]) --> IngestCheck{¿Nuevas Fuentes Pendientes?}
    IngestCheck -- Sí --> IngestStep[Agente Ingestión: Procesar PDFs / YouTube]
    IngestStep --> CatalogStep[Actualizar SOURCES_CATALOG.md & Vectores]
    CatalogStep --> DraftStep
    IngestCheck -- No --> DraftStep[Agente Catedrático: Redacción Guion 90m]
    
    DraftStep --> FormatGate{Compuerta 1: Linter Formato}
    
    FormatGate -- Pasa --> FactGate{Compuerta 2: Fact-Checker Citas}
    FormatGate -- Falla --> FormatRetryCheck{¿Intentos < 3?}
    
    FormatRetryCheck -- Sí --> EditorFix[Agente Editor: Corrección Dirigida]
    EditorFix --> FormatGate
    FormatRetryCheck -- No --> EscalateError1[ALERTA: Falla Irrecuperable Formato]
    
    FactGate -- Pasa --> UserGate{Compuerta 3: Aprobación Usuario}
    FactGate -- Falla --> FactRetryCheck{¿Intentos < 3?}
    
    FactRetryCheck -- Sí --> CatedraticoFix[Agente Catedrático: Enmienda de Citas]
    CatedraticoFix --> FormatGate
    FactRetryCheck -- No --> EscalateError2[ALERTA: Falla de Verificación Fáctica]
    
    UserGate -- Solicita Cambios --> ManualOrPrompt[Edición Manual / Prompt de Ajuste]
    ManualOrPrompt --> FormatGate
    UserGate -- Aprobado --> VersionStep[Agente Versionador: Archivo & CHANGELOG]
    VersionStep --> End([Lección Publicada en /lessons/published/])
```

---

## 3. Máquina de Estados del Ciclo de Vida

El sistema clasifica deterministamente cada tema de acuerdo a su progreso y validación:

```
  [ 1. PENDIENTE ]
         │
         ▼  (Generar / Crear Borrador)
  [ 2. EN CURSO ] ───► [ 3. EN REVISIÓN ] (Si el Fact-Checker detecta citas dudosas)
         │                       ▲
         │ (Auditoría 100% PASS) │
         ▼                       │
  [ 4. APROBADA ] ───────────────┘
         │
         ▼  (Confirmación explícita del Usuario: "Publicar Lección")
  [ 5. PUBLICADA ]
```

| Estado | Insignia UI | Criterio Técnico Determinista | Significado Pedagógico |
| :--- | :--- | :--- | :--- |
| **`PENDIENTE`** | ⚪ `badge-pending` (Gris) | No existe archivo en `/lessons/drafts/` ni en `/lessons/published/`, ni en el archivo base. | El tema aún no ha sido redactado ni generado. |
| **`EN CURSO`** | 🟡 `badge-current` (Dorado) | Existe un archivo borrador en `lessons/drafts/tema_XX_borrador.md` pero aún no ha sido publicado oficialmente. | El Catedrático ha redactado el guion y está listo para lectura o ajustes. |
| **`EN REVISIÓN`** | 🟠 `badge-warning` (Ámbar) | Existe borrador o lección base, pero el Linter de Formato o el Fact-Checker reportan observaciones (`can_publish: false`). | Requiere intervención del Editor o ajuste de citas antes de poder publicarse. |
| **`APROBADA`** | 🟢 `badge-success` (Verde claro) | La lección cumple al 100% el linter sintáctico y la verificación fáctica (`can_publish: true`), a la espera de la orden de publicación del usuario. | Lección certificada por el arnés, lista para ser publicada. |
| **`PUBLICADA`** | 🏆 `badge-published` (Verde esmeralda) | Existe el archivo oficial en `lessons/published/tema_XX_nombre.vX.Y.Z.md` y está registrado en `CHANGELOG.md`. | Lección inmutable, versionada y archivada como material definitivo de la cátedra. |

---

## 4. Protocolo de Reintentos (Retry Loop hasta 3 Iteraciones)

Para evitar bucles infinitos y minimizar el consumo innecesario de tokens, el arnés aplica una política estricta de reintentos:

### Nivel 1: Reintentos de Formato (Agente Editor)
* **Condición de Disparo:** Detección de encabezados no permitidos (`####`, `#####`), bloques de código con diagramas ASCII o desviación estructural.
* **Mecanismo:** 
  1. El linter del arnés extrae el fragmento exacto que viola la norma y genera un reporte de violaciones.
  2. Se invoca al **Agente Editor Estilístico** inyectando las secciones problemáticas junto con la regla infringida.
  3. El editor devuelve el texto corregido; el arnés sustituye el fragmento y re-ejecuta el linter.
* **Límite:** Máximo **3 intentos**. Si al 3er intento no es conforme, se congela el flujo y se solicita intervención humana.
* **Excepciones:** Las infracciones de numeración o minutaje y el texto degenerado no se envían al Editor: el borrador queda sin certificar. Las citas mal reutilizadas (regla 2.3) se corrigen párrafo a párrafo después del Nivel 2, se vuelven a auditar las citas y el formato se valida sobre el texto final.

### Nivel 2: Reintentos de Veracidad y Citas (Agente Fact-Checker)
* **Condición de Disparo:** Detección de citas textuales inexistentes en `/knowledge_base/`, citas apócrifas o atribuciones erróneas.
* **Mecanismo:**
  1. El Fact-Checker genera un reporte detallando: cita detectada, autor atribuido y contexto auténtico sugerido del corpus.
  2. Se invoca al **Agente Catedrático / Fact-Checker** para reescribir los párrafos afectados con referencias verídicas del catálogo.
  3. El texto resultante vuelve a la auditoría de citas. El formato se valida de nuevo al publicar.
* **Límite:** Máximo **3 intentos**.

---

### Antes y durante la redacción
1. El código extrae de las fuentes un **banco de citas** con frases completas de hasta 60 palabras.
2. Un **guion previo** reparte entre los bloques tesis, conceptos, apartados y citas.
3. Los bloques largos se redactan **por partes** (unos 3.500 caracteres cada una).
4. Cada parte se **revisa** y se pide de nuevo si incumple: dos intentos, y un tercero solo si queda algo que impediría publicar. Se conserva la mejor versión.

---

## 5. Estrategias Anti-Desperdicio de Tokens y Anti-Deriva

1. **Fragmentos con firma de trazabilidad:** Toda fuente está pre-indexada con su minutaje o número de página (`[Autor_Obra_Pag]`, `[Autor_Video_Min]`), reduciendo el ruido de contexto.
2. **Generación Modular de Bloques:** La lección se redacta en secciones delimitadas que garantizan la profundidad requerida sin truncamiento de contexto.
3. **Persistencia Transaccional:** Cada paso exitoso del arnés se guarda en `/lessons/drafts/` para evitar re-ejecuciones costosas si ocurre una interrupción de red.
