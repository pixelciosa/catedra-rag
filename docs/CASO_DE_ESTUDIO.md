# Caso de estudio: de «validado» a verificable

**Cátedra-AI-Lesson-Engine** genera clases universitarias de filosofía con un LLM y un RAG sobre 4.042 fragmentos de libros y transcripciones en español. Su promesa es que las citas están respaldadas por esas fuentes. Este documento cuenta qué se midió, qué estaba roto, qué se cambió y qué sigue sin resolver.

## Resumen

| Métrica (5 lecciones por corrida) | Antes | Después |
| :--- | ---: | ---: |
| Citas textuales del primer borrador presentes en el corpus | 28% (5 de 18) | 90% (9 de 10) |
| Citas textuales del texto final presentes en el corpus | 23% (3 de 13) | 100% (9 de 9) ¹ |
| Firmas inexistentes en el texto final | 47 de 98 | 0 de 22 ¹ |
| Texto final que no es prosa legible | 46% | 0% |
| Lecciones que aprueba la auditoría de citas del sistema | 1 de 5 ² | 4 de 5 |
| Llamadas truncadas por límite de tokens, por lección | 3,6 | 0 |
| Tokens por lección (entrada + salida) | 115.198 | 77.353 |
| Tiempo por lección | 305 s | 149 s |
| Recuperación `hit@8` (34 consultas) | 0,29 | 0,53 |
| Contexto que viene del libro del tema (7 temas) | 61% | 93% |

¹ Es en buena parte efecto del diseño: la auditoría rechaza y reescribe lo que su propio comparador no encuentra. La señal independiente es la fila del primer borrador.

² La única lección aprobada no tenía ninguna cita textual y su texto era ilegible en un 88%.

## Cómo se midió

* **Temas fijos:** 2 (Schopenhauer), 5 (Gödel, Turing y Polanyi: sin libro en el corpus, funciona como control), 7 (Orwell), 12 (Marco Aurelio) y 13 (Gene Sharp).
* **Modelo:** `nvidia/nemotron-3.5-super-vl-120b-a12b` en NVIDIA NIM, con el razonamiento desactivado, en todas las corridas.
* **Citas:** comparación léxica determinista (`app/services/citations.py`). Una cita cuenta si sus palabras aparecen en una fuente; se toleran guiones, tildes rotas y números de página del PDF, y como máximo una errata por cada 60 caracteres. Quitar un «no» la invalida. Se consideran citas los textos entrecomillados (o en cursiva con firma) de 6 palabras o más.
* **Mismo instrumento:** los textos guardados de todas las corridas se volvieron a puntuar con la versión final del evaluador (`evals/rescore.py`). Con el criterio inicial, más laxo, la línea base daba 50% (borrador) y 46% (final).
* **Texto legible:** fracción de ventanas de 60 palabras sin sintaxis española o con palabras pegadas. Los borradores anteriores del proyecto dan 0%.
* **Recuperación:** 34 consultas en español, cada una parafraseando una página concreta (`evals/retrieval_queries.json`).
* **Costo:** el sistema lo calcula si se configuran precios de referencia en `.env`. No se configuraron, así que se informan tokens.

## Qué estaba roto

1. **La validación de citas no validaba.** Aprobaba cualquier texto con una etiqueta entre corchetes, existiera o no la fuente, y aceptaba similitud 0,70 aunque la configuración decía 0,82. Una lección sin citas aprobaba.
2. **El «reparador» destruía la lección.** Reescribía el texto completo con un límite de 8.192 tokens: las 13 llamadas de la línea base se truncaron y el texto final perdió un 31% de sus caracteres.
3. **El prompt pedía lo contrario del objetivo.** Decía que las fuentes «de ninguna manera limitan» el discurso e incluía firmas de ejemplo que el modelo copiaba.
4. **Embeddings en inglés** sobre un corpus en español.
5. **Se podía publicar sin validar:** la API ignoraba `can_publish`.
6. **El texto degeneraba** en listas de palabras. No estaba en la auditoría previa y ningún control lo detectaba.
7. **El modelo configurado ya no existe** (Gemma 4 31B responde 410 desde el 2026-11-24). Además, el modelo actual devolvía la respuesta vacía con el razonamiento activado.

## Qué se cambió

| Problema | Cambio |
| :--- | :--- |
| Validación | Cada cita y firma se compara con el texto de la fuente. Las paráfrasis con firma las revisa un LLM, que rechaza si no hay veredicto. Se exige un mínimo de 3 verificadas. |
| Reparación | Solo se reescriben los párrafos rechazados; una firma equivocada se corrige sin LLM. |
| Prompt | Entre comillas solo va texto copiado del contexto, con su firma exacta. |
| Recuperación | `multilingual-e5-small` (ONNX), autor y obra antepuestos a cada fragmento, consultas por subtema. |
| Publicación | El servidor repite las validaciones y responde 422 si fallan. |
| Degeneración | Sin penalizaciones de repetición; los bloques ilegibles se regeneran y el linter los rechaza. |
| Observabilidad | Tokens, latencia, truncamientos y costo por llamada y por lección. |

## Tres corridas, y lo que enseñó la del medio

| Corrida | Citas en corpus (borrador) | Texto ilegible | Aprobadas |
| :--- | ---: | ---: | ---: |
| `baseline` | 28% (5/18) | 46% | 1/5 |
| `despues` (validación, prompt y RAG) | 71% (25/35) | 47% | 5/5 |
| `despues_v2` (además, sin penalizaciones) | 90% (9/10) | 0% | 4/5 |

La corrida `despues` aprobaba las cinco lecciones y casi la mitad del texto era ilegible. **Una compuerta que solo mira citas puede dar verde a un producto inservible.** Se detectó leyendo la salida, no las métricas.

En `despues_v2` ningún bloque necesitó regenerarse (25 llamadas para 25 bloques), así que la mejora de legibilidad viene de quitar `frequency_penalty=0,5` y `presence_penalty=0,4`.

La misma lectura manual reveló que el revisor de paráfrasis rechazaba afirmaciones válidas porque el modelo devolvía JSON mal formado. Al leer solo el campo del veredicto, las afirmaciones fieles aceptadas subieron de 24 a 32 de 34.

## Evaluación del revisor de paráfrasis

| Casos | Aceptados |
| :--- | ---: |
| 34 afirmaciones fieles a una página | 32 |
| 16 afirmaciones falsas o inventadas | 1 |

El error grave fue aceptar una afirmación que invertía la tesis de Aristóteles sobre leyes y jueces, con un motivo que decía lo contrario del veredicto.

## Segunda iteración: que además se pueda dar en clase

Una lección aprobada resultó, al leerla, circular y con un fragmento del libro pegado sin comillas. Se añadieron controles de integridad, un banco de frases completas, un guion previo, redacción por partes y revisión de cada parte. La extensión objetivo pasó a 35.000-42.000 caracteres.

| Tema 8 | Antes | Después |
| :--- | ---: | ---: |
| Caracteres | 53.803 | 38.173 |
| «Debemos» | 29 | 0 |
| Párrafos de más de 80 palabras | 59 | 11 |
| Frases propias repetidas | 21 | 0 |
| Personajes sin presentar | 1 | 1 |
| Llamadas al modelo | 7 | 23 |
| Tokens (entrada + salida) | 84.177 | 200.265 |
| Tiempo | 124 s | 259 s |

* «Antes» es `tema8_reuso`; «después», `voz_aula_v2`. Una sola ejecución de cada uno.
* En `voz_aula_final` (temas 8, 7 y 2) las tres lecciones quedaron en rango, pero ninguna era publicable: citas del banco copiadas sin comillas (temas 8 y 2) y un reconocimiento de repetición que el detector no entendía (tema 7). Tras corregirlo, los textos guardados de 8 y 7 pasan y el 2 conservaba un párrafo; solo el tema 8 se volvió a generar.
* Los detectores se ajustaron mirando estas mismas salidas: no hay conjunto de prueba independiente.
* El tema 2 tardó 590 s (51 llamadas), al borde del límite de 600 s del proxy.

## Limitaciones

* **No está listo como creador de clases magistrales:** al leer lecciones generadas desde la interfaz (temas 1 y 2), el ritmo resulta repetitivo y falta un hilo narrativo que haga avanzar la clase. Ninguna métrica lo detecta; las hipótesis y próximos experimentos están en [PENDIENTES.md](PENDIENTES.md).
* **Muestra pequeña:** 5 lecciones y una sola ejecución por corrida, con temperatura 0,75. No hay estimación de varianza.
* **Se cita menos:** de 13 citas textuales finales en la línea base a 9, y una lección no tiene ninguna (se sostiene en paráfrasis). La precisión mejoró; la densidad de citas no.
* **El tema 13 no aprueba:** solo 1 cita verificada de las 3 exigidas.
* **Sin cobertura:** atribuciones sin comillas ni firma, y citas de menos de 6 palabras.
* **Extensión:** en estas corridas las lecciones medían unos 45.000 caracteres frente a los 12.000-20.000 de la especificación de entonces.
* **Evaluaciones propias:** las consultas y los casos del revisor los redactó el mismo asistente de IA que hizo los cambios, sin revisión independiente.
* **Decisión tomada mirando el conjunto de prueba:** anteponer autor y obra se decidió tras ver los resultados. Sin ese cambio, `hit@8` era 0,56 (frente a 0,53) y el contexto del libro correcto 55% (frente a 93%).
* **Lecciones previas:** las 6 lecciones previas del curso (no incluidas aquí) no superan la nueva auditoría.
* **Estructura no medida:** estas corridas no controlaban el orden de los bloques. La lección del tema 13 de `despues_v2` repite los bloques IV y V. La regla que hoy lo rechaza se añadió después y las mediciones no se repitieron.
* **La línea base no es el sistema original:** Gemma 4 ya no está disponible.

## Reproducir

```bash
cd backend
../.venv/bin/python -m scripts.download_embedding_model
../.venv/bin/python -m scripts.reindex
../.venv/bin/python -m evals.eval_retrieval mi_corrida
../.venv/bin/python -m evals.run_lessons mi_corrida
../.venv/bin/python -m evals.eval_judge juez
```

Las métricas de cada corrida están en `backend/evals/results/`, y hay dos casos concretos en [EJEMPLOS.md](EJEMPLOS.md). Los textos generados y las lecciones del curso no se incluyen en este repositorio, así que `evals/rescore.py` y `evals/reaudit.py` solo funcionan sobre corridas propias.
