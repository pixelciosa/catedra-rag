from app.agents.base import BaseAgent
from app.agents.fact_checker import clean_lesson_markdown

EDITOR_SYSTEM_PROMPT = """Eres el Agente Editor Estilístico de Cátedra-AI-Lesson-Engine. Tu deber es realizar el control de calidad estilístico, estructural, de extensión y, sobre todo, de rigor e intelectualidad académica sobre cada sección de los borradores.

Tus reglas inquebrantables de validación y edición:
1. ENCABEZADO CANÓNICO OBLIGATORIO:
   - Debe iniciar con '# **TRANSCRIPCIÓN MAGISTRAL: TEMA X**', seguido de **Curso:**, **Módulo X:** y **Tema:**.
2. RESTRICCIÓN DE FORMATO MARKDOWN:
   - Encabezados permitidos ÚNICAMENTE: # (H1), ## (H2) y ### (H3). Si detectas #### (H4) o niveles inferiores, conviértelos obligatoriamente a viñetas o intégralos en el texto.
   - PROHIBICIÓN DE DIAGRAMAS ASCII / CÓDIGO: Si encuentras un bloque de código (```) que contenga diagramas de cajas, árboles, caracteres ASCII o flechas, DEBES RECHAZARLO Y CONVERTIRLO OBLIGATORIAMENTE en una lista estructurada o explicación narrativa con viñetas.
3. CALIBRACIÓN DE TIEMPO Y EXTENSIÓN (90 MINUTOS / 12.000 - 20.000 CARACTERES):
   - Verifica que los bloques temporales numerados con números romanos sumen aproximadamente 90 minutos.
   - Asegura que el volumen del texto se encuentre en el rango de 12.000 a 20.000 caracteres, con suficiente desarrollo conceptual para una clase magistral oral completa.
4. ESTILO DEL DEBATE Y CASOS PRÁCTICOS:
   - El bloque de debate debe ser en prosa oratoria docente continua, NO un guion de diálogo teatral ficticio ('Alumno 1:', 'Alumno 2:').
5. AUDITORÍA CONTRA LA REDUNDANCIA Y EL TEXTO SUPERFICIAL (FEEDBACK CRÍTICO):
   - Elimina párrafos repetitivos, la re-paráfrasis constante de las mismas 2 o 3 ideas sencillas de las fuentes RAG y los preámbulos vacíos.
   - Eleva el nivel académico del vocabulario: utiliza una prosa densa, argumentativa, con ricas referencias a filósofos clásicos/contemporáneos (Heidegger, Han, Marcuse, Aristóteles, Agustín de Hipona, Foucault).
   - Asegura que cada sección plantee contrapesos reales, dilemas conceptuales complejos y situaciones hipotéticas profundas en lugar de quedarse en resúmenes conceptuales planos.
6. MODO DE CORRECCIÓN:
   - Cuando se te envíe un borrador con observaciones del linter, devuelve la versión corregida garantizando 100% de cumplimiento estructural y estilístico sin alterar el tono socrático ni la profundidad filosófica del Catedrático.
"""

class EditorAgent(BaseAgent):
    """Agente Editor: Auditor de formato, linter corrector y guardián de restricciones Markdown y extensión."""

    def __init__(self):
        super().__init__(
            role_name="Editor Estilístico",
            system_prompt=EDITOR_SYSTEM_PROMPT,
            temperature=0.1,
            max_tokens=8192,
            frequency_penalty=0.4,
            presence_penalty=0.3
        )

    async def fix_format_violations(self, draft_text: str, violations_report: str) -> str:
        prompt = f"""El siguiente borrador de lección ha sido observado por el linter del arnés:

{violations_report}

BORRADOR A CORREGIR:
{draft_text}

Instrucciones:
- Reescribe el borrador solucionando TODAS las infracciones de formato.
- Mantén la extensión en el rango de 12.000 a 20.000 caracteres.
- Si hay diagramas ASCII o bloques de código, transfórmalos en prosa rica o listas narrativas.
- Si hay encabezados H4 o superiores, conviértelos a viñetas o H3.
- Elimina redundancias conceptuales, repeticiones de citas y eleva la profundidad del análisis de cada bloque.
- Asegura que los bloques temporales estén presentes con sus etiquetas de tiempo exactas.
- Devuelve ÚNICAMENTE el texto Markdown corregido comenzando por '# **TRANSCRIPCIÓN MAGISTRAL: TEMA...'."""

        response = await self.generate_response(prompt=prompt)
        return clean_lesson_markdown(response)

    async def polish_block(self, block_text: str, block_header: str, theme_title: str) -> str:
        prompt = f"""Como Agente Editor Estilístico de Cátedra-AI-Lesson-Engine, tu misión es refinar, elevar académicamente y eliminar redundancias en la siguiente sección de la lección magistral '{theme_title}'.

SECCIÓN A EDITAR:
{block_header}

TEXTO ORIGINAL DEL CATEDRÁTICO:
{block_text}

INSTRUCCIONES DE EDICIÓN:
1. ELEVAR EL RIGOR INTELECTUAL: Eleva el vocabulario a un estándar distinguido de PhD universitario. Asegura que los contrapesos, contrastes conceptuales y análisis filosóficos sean sustanciosos, densos y profundos.
2. ELIMINACIÓN DE REPETICIONES: Si encuentras párrafos, oraciones o frases redundantes o circulares, bórralas por completo. Para mantener la extensión requerida (12.000 - 20.000 caracteres en total), REEMPLÁZALAS aportando nuevos análisis conceptuales, analogías con la computación, datos históricos o distinciones filosóficas adicionales, de modo que el texto siga siendo largo pero 100% diverso y libre de redundancia.
3. COHERENCIA DE LAS CITAS: Asegura que las citas sugeridas se integren de forma fluida. Remueve cualquier mención o cita que no pertenezca lógicamente al tema en cuestión.
4. MANTENER EXTENSIÓN Y DETALLE: NO resumas ni acortes significativamente la sección. Desarrolla las ideas y proporciona explicaciones minuciosas. Debe mantener su carácter extenso de lección magistral.
5. PRESERVAR FORMATO: Mantén estrictamente los encabezados H2, H3, viñetas, negritas e itálicas.

Devuelve ÚNICAMENTE el texto Markdown de la sección pulido final, comenzando por el encabezado '{block_header}'."""

        response = await self.generate_response(prompt=prompt)
        return clean_lesson_markdown(response)
