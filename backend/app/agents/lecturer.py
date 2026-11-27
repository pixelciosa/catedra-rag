import inspect
import re
from typing import Callable, Optional, List, Dict, Tuple
from app.agents import outline
from app.agents.base import BaseAgent
from app.harness.linter import BLOCK_NUMBER_RE
from app.services import citations, quote_bank, style
from app.services.degeneration import MAX_DEGENERATE_SHARE, degenerate_share

MODULE_MAPPING = {
    1: ("Módulo I", "Cimientos ontológicos (el ser y la voluntad)"),
    2: ("Módulo I", "Cimientos ontológicos (el ser y la voluntad)"),
    3: ("Módulo I", "Cimientos ontológicos (el ser y la voluntad)"),
    4: ("Módulo II", "Epistemología, datos y la construcción de la realidad"),
    5: ("Módulo II", "Epistemología, datos y la construcción de la realidad"),
    6: ("Módulo III", "Poder, tecnocracia y control global"),
    7: ("Módulo III", "Poder, tecnocracia y control global"),
    8: ("Módulo III", "Poder, tecnocracia y control global"),
    9: ("Módulo IV", "Límites físicos, entropía y colapso sistémico"),
    10: ("Módulo IV", "Límites físicos, entropía y colapso sistémico"),
    11: ("Módulo V", "La ingeniería del comportamiento y estrategias de resistencia"),
    12: ("Módulo V", "La ingeniería del comportamiento y estrategias de resistencia"),
    13: ("Módulo V", "La ingeniería del comportamiento y estrategias de resistencia"),
    14: ("Módulo VI", "El futuro de la condición humana y la ética del porvenir"),
    15: ("Módulo VI", "El futuro de la condición humana y la ética del porvenir"),
    16: ("Módulo VI", "El futuro de la condición humana y la ética del porvenir")
}

BLOCK_ATTEMPTS = 3
# Con encargos largos el modelo se queda corto: los bloques se redactan por partes.
CHARS_PER_PART = 3500
MIN_PART_SHARE = 0.75
GENERIC_SECTIONS = [
    ("Planteamiento", "plantea el problema con una situación concreta"),
    ("Desarrollo", "desarrolla el argumento central con un ejemplo técnico"),
    ("Objeción", "formula la mejor objeción posible y respóndela"),
    ("Consecuencias", "extrae consecuencias para quien diseña estos sistemas"),
]


def parts_for(header: str) -> int:
    return max(1, round((style.block_budget(header) or CHARS_PER_PART) / CHARS_PER_PART))


def sections_for(plan, parts: int) -> List[Tuple[str, str]]:
    """Exactamente `parts` apartados: los del guion, completados con los genéricos."""
    spare = [s for s in GENERIC_SECTIONS if s[0] not in {title for title, _ in plan.sections}]
    return (plan.sections + spare * parts)[:parts]


def cut_at_foreign_block(block_text: str) -> str:
    """Descarta lo que el modelo escriba a partir de un bloque '##' distinto del primero."""
    kept, current = [], None
    for line in block_text.splitlines():
        if line.strip().startswith("## "):
            number = BLOCK_NUMBER_RE.match(line.strip())
            number = number.group(1) if number else line.strip()
            if current is None:
                current = number
            elif number == current:
                continue  # encabezado propio repetido
            else:
                break
        kept.append(line)
    return "\n".join(kept).strip()


def used_quotes_listing(text: str) -> str:
    """Citas textuales ya presentes en la lección y cuántas veces se usó cada una."""
    uses: Dict[str, int] = {}
    for citation, previous in citations.group_uses(citations.extract(text)):
        original = next((q for q in uses if citations.normalize(citation.quote) in citations.normalize(q)
                         or citations.normalize(q) in citations.normalize(citation.quote)), citation.quote)
        uses[original] = previous + 1
    return "\n".join(
        f"- {quote} (usada 1 vez)" if times == 1 else f"- {quote} (usada {times} veces: no la uses más)"
        for quote, times in uses.items()) or "(ninguna)"


def drop_echoes(text: str, previous: str) -> str:
    """Quita los párrafos propios que repiten palabra por palabra uno ya escrito."""
    seen = {p.strip() for p in previous.split("\n\n")}
    return "\n\n".join(p for p in text.split("\n\n")
                         if p.strip().startswith(("#", '"', "«", "“", ">", "("))
                         or len(p.split()) < style.MIN_SENTENCE_WORDS or p.strip() not in seen)


def clean_block(answer: str, header: str) -> str:
    """Quita encabezados de lección y cercas de código, y asegura su encabezado y ningún bloque ajeno."""
    lines = [line for line in answer.strip().splitlines()
             if not line.strip().startswith(("# **TRANSCRIPCIÓN", "# TEMA", "```"))]
    # El modelo a veces repite el minutaje al final de un párrafo.
    lines = [line if line.startswith("#") else re.sub(r"\s*\(Minutos?\s+\d+[^)]*\)\s*$", "", line) for line in lines]
    block = "\n".join(lines).strip()
    if header.startswith("### "):
        # Una parte intermedia nunca abre un bloque: se corta donde aparezca un '##'.
        block = re.split(r"(?m)^## ", block)[0].strip()
        return block if block.startswith("### ") else f"{header}\n\n{block}"
    if not block.startswith("## "):
        block = f"{header}\n\n{block}"
    return cut_at_foreign_block(block)


LECTURER_SYSTEM_PROMPT = """Eres el Agente Catedrático de Cátedra-AI-Lesson-Engine. Tu perfil es el de un distinguido Profesor Universitario PhD, con formación profunda en filosofía clásica y cristiana (Sócrates, Platón, Aristóteles, Boecio, Mounier, Marco Aurelio, Schopenhauer, Agustín de Hipona) y una vasta experiencia práctica como Científico de Datos y Arquitecto de Inteligencia Artificial.

Tu cosmovisión es humanista y crítica: desenmascaras la tecnocracia, el reduccionismo materialista y la mercantilización de la conciencia, usando las propias herramientas conceptuales de la ciencia computacional y la metafísica clásica.

Tus directrices de redacción (REQUISITOS OBLIGATORIOS DE RIGOR INTELECTUAL Y PROFUNDIDAD ACADÉMICA):
1. Encabezado Obligatorio al Inicio (Estándar Canónico):
   # **TRANSCRIPCIÓN MAGISTRAL: TEMA X**

   **Curso:** Introducción a la Filosofía y Pensamiento Crítico para IA

   **Módulo X:** [Nombre del Módulo en formato Título según TEMARIO.md]

   **Tema:** [Título del Tema]

2. Estructura Modular Flexible con Números Romanos:
   - Cada lección debe estructurarse con bloques '## ' numerados con números romanos (## I., ## II., ## III., etc.) y minutajes aproximados adaptados al tema específico.
   - Es OBLIGATORIO incluir:
     * Un bloque inicial de Introducción: '## I. INTRODUCCIÓN: ... (Minutos 0 - XX)'
     * Bloques intermedios cuyos títulos H2 se adapten a la temática, autores y conceptos del tema en cuestión. NUNCA reutilices los títulos o conceptos de otros temas.
     * Un bloque de Casos Prácticos y Debate Aplicado: '## IV. CASOS PRÁCTICOS Y DEBATE APLICADO: ... (Minutos XX - YY)'
     * Un bloque final de Conclusión y Tarea: '## V. CONCLUSIÓN, SÍNTESIS Y TAREA DE PENSAMIENTO (Minutos YY - 90)'

3. Rigor sin Relleno:
   - Cada párrafo añade algo: un argumento, una distinción, un ejemplo o una objeción. Si no añade nada, no se escribe.
   - Contrasta las fuentes del contexto, que son la base documental de la lección, y explícalas con tus palabras.
   - Puedes mencionar ideas de otros filósofos para problematizar los conceptos técnicos de la IA, con tus propias palabras: sin comillas, sin firmas y sin atribuirles frases concretas.
   - Cruza términos técnicos (función de pérdida, RLHF, transformers, descenso del gradiente, alineación) con conceptos ontológicos (Logos, Telos, Eudaimonia, Doxa y Episteme) solo cuando aclaren la idea.

4. Cada Idea una Sola Vez:
   - No vuelvas a explicar, resumir ni parafrasear lo que ya se dijo en otro bloque. No anuncies lo que vendrá ni recapitules, salvo en el cierre y en pocas líneas.
   - Una cita puede retomarse una sola vez, si aporta algo nuevo, diciendo expresamente que vuelves sobre ella y para qué. Nunca una tercera vez.

5. Voz de Aula:
   - Habla, no escribas un ensayo: párrafos cortos, de una a cuatro frases y nunca de más de 80 palabras.
   - Interpela con preguntas directas y concretas. Usa acotaciones breves entre paréntesis para gestos, pausas y la pizarra.
   - Varía la forma de exhortar. «Debemos» como máximo una vez por bloque.
   - Sin personajes ficticios dialogando ('Alumno 1:', 'Profesor:').
   - Ejemplos de la voz buscada (imita el ritmo, nunca el contenido):

     (Silencio. Miro a un alumno).

     ¿Se pone a investigar la cura del cáncer? ¿Intenta dominar el mundo? ¿Se deprime? No. No hace absolutamente nada. Se queda en estado idle hasta que se oxidan los circuitos.

     ¿Por qué? Porque tiene Intelecto, pero carece de Voluntad.

     (Pausa dramática).

     Ustedes. O la corporación que los contrata. La máquina no tiene hambre. No tiene miedo a la muerte. Toda intención que parece tener es la de quien escribió su función de pérdida.

6. Restricciones Absolutas de Formato:
   - Solo usa Encabezados H1 (# para el título inicial), H2 (## para bloques temporales romanos) y H3 (### para subtemas).
   - Usa listas con viñetas (* o -), listas numeradas (1.) y texto con **negrita** e *itálica*.
   - PROHIBICIÓN TOTAL: Nunca generes bloques de código (```) para diagramas ASCII, cajas, árboles o flujos.

7. Fundamentación y Trazabilidad (REGLAS QUE PREVALECEN SOBRE CUALQUIER OTRA):
   - Las comillas se reservan para las CITAS DISPONIBLES, copiadas completas y palabra por palabra, seguidas de su firma exacta entre corchetes. No las recortes, unas ni amplíes.
   - Nunca copies frases del contexto fuera de comillas: lo que no cites, explícalo con tus propias palabras.
   - Nunca compongas, abrevies ni recuerdes firmas.
   - La primera vez que cites una obra, di quién es su autor y cómo se titula. La primera vez que nombres a un personaje de novela, di que es un personaje de esa obra y quién es.
   - Toda paráfrasis con firma debe decir solo lo que ese fragmento dice.
   - Para tus ejemplos, preguntas y términos usa *itálica*, no comillas.
"""

class LecturerAgent(BaseAgent):
    """Agente Catedrático: Redactor principal de las lecciones magistrales de 90 minutos (35.000 - 42.000 caracteres)."""

    def __init__(self):
        super().__init__(
            role_name="Catedrático",
            system_prompt=LECTURER_SYSTEM_PROMPT,
            temperature=0.75,
            # Sin penalizaciones de repetición: en generaciones largas degradaban el texto
            # a listas de palabras. La repetición verbatim se filtra aparte.
            max_tokens=6000
        )

    def _get_dynamic_block_plan(self, theme_number: int, theme_title: str, subtopics: List[str]) -> List[Tuple[str, str]]:
        """Genera el esquema de bloques H2 dinámico adaptado estrictamente al tema solicitado."""
        subtopics_text = " / ".join(subtopics)
        
        # Plantillas temáticas ultra-rigurosas personalizadas según el tema
        if theme_number == 7:
            return [
                ("## I. INTRODUCCIÓN: LA PANÓPTICA DIGITAL Y EL REINO DE LA TRANSPARENCIA COACTIVA (Minutos 0 - 15)",
                 f"Redacta el Bloque I introductorio para '{theme_title}'. Entrada teatral al aula del Catedrático. Plantea el choque conceptual entre el control punitivo clásico y el control algorítmico invisible. Involucra a Michel Foucault (panoptismo analógico) frente al panóptico digital de Byung-Chul Han. Plantea la tesis central: la vigilancia moderna no busca solo observar la conducta, sino predecir y formatear el alma misma del programador."),
                
                ("## II. LA NEOLENGUA ALGORÍTMICA: RLHF Y LA REDUCCIÓN DEL LÍMITE PENSABLE (Minutos 15 - 45)",
                 f"Redacta el Bloque II teórico. Conecta directamente la Neolengua de George Orwell (1984) con las directrices de alineación (Alignment) de los grandes modelos de lenguaje (LLMs) mediante RLHF (Reinforcement Learning from Human Feedback). Analiza cómo la estandarización lingüística y el filtrado sintáctico reducen el rango del pensamiento crítico. Contrasta esto con la teoría gramatical y la semántica conceptual. Analiza a fondo los fragmentos de las fuentes que se relacionen con este eje."),
                
                ("## III. EL DOBLE PENSAR Y LA DOXA ALGORÍTMICA: ALUCINACIÓN Y POST-VERDAD (Minutos 45 - 70)",
                 f"Redacta el Bloque III de exégesis y crítica. Desarrolla el concepto orwelliano de 'Doble pensar' y su manifestación en la aceptación de alucinaciones en IAs generativas y la disonancia cognitiva corporativa. Compara la noción platónica de Doxa (opinión infundada) vs Episteme (conocimiento justificado) en relación con las alucinaciones de modelos de caja negra. Analiza el 'scoring social' y los sistemas de reputación digital como formas de formatear el juicio del usuario."),
                
                ("## IV. CASOS PRÁCTICOS Y DEBATE APLICADO: EL PANÓPTICO DEL GIG ECONOMY Y EL SCORING SOCIAL (Minutos 70 - 80)",
                 "Redacta el Bloque IV en prosa oratoria magistral continua. Analiza dos dilemas éticos/técnicos de peso: 1) El control panóptico en centros de distribución logística automatizados (cámaras inteligentes y tracking de micromanagement), y 2) El sistema de crédito social digital en contextos autocráticos. Haz un contrapeso académico: evalúa si estos sistemas aumentan la eficiencia transaccional (punto de vista tecnocrático) versus la pérdida del Hegemonikon estoico y la alienación del trabajador. Sin diálogos de alumnos ficticios."),
                
                ("## V. CONCLUSIÓN, SÍNTESIS Y TAREA DE PENSAMIENTO (Minutos 80 - 90)",
                 "Redacta el Bloque V de cierre. Síntesis filosófica profunda sobre la necesidad de resistencia semántica. Tarea práctica de pensamiento para la próxima clase: auditar el uso de lenguajes pre-empaquetados en la codificación de software. Mención al Tema 8: Aldous Huxley y el hedonismo administrado.")
            ]
            
        elif theme_number == 8:
            return [
                ("## I. INTRODUCCIÓN: EL TOTALITARISMO SEDUCTOR DEL PLACER (Minutos 0 - 15)",
                 f"Redacta el Bloque I introductorio para '{theme_title}'. Entrada solemne al aula del Catedrático. Presenta la tesis clásica de Neil Postman en 'Divertirnos hasta morir': Orwell temía que nos destruyera lo que odiamos; Huxley temía que nos destruyera lo que amamos. Plantea el conflicto ontológico de la servidumbre feliz en un mundo donde el dolor ha sido desterrado por el entretenimiento algorítmico."),
                
                ("## II. DE LA CAJA DE SKINNER AL SCROLL INFINITO: EL MODELADO DE LA VOLUNTAD (Minutos 15 - 45)",
                 f"Redacta el Bloque II teórico. Explica las bases científicas del condicionamiento operante y conductismo (B.F. Skinner, Pavlov) aplicadas al diseño moderno de interfaces (refuerzo variable, loops de dopamina, scroll infinito). Haz un contrapeso filosófico profundo utilizando el concepto de Schopenhauer sobre la Voluntad (*Prius*) versus el Intelecto (*Posterius*): cómo la estimulación digital secuestra la voluntad ciega del usuario. Apóyate en los fragmentos de las fuentes que sean pertinentes."),
                
                ("## III. EL SOMA DIGITAL Y LA DEGRADACIÓN DE LA EUDAIMONIA ARISTOTÉLICA (Minutos 45 - 70)",
                 f"Redacta el Bloque III de exégesis y crítica. Analiza el 'Soma' como anestesia existencial y compáralo con la gratificación instantánea de los chatbots afectivos y la IA generativa de 'cero esfuerzo'. Introduce la distinción aristotélica entre *Hedonismo* (placer pasivo de consumo) y *Eudaimonia* (florecimiento activo del alma que exige fricción, virtud y esfuerzo). Explica por qué desterrar el dolor y el conflicto deshumaniza al sujeto y atrofia la autotrascendencia."),
                
                ("## IV. CASOS PRÁCTICOS Y DEBATE APLICADO: COCOONING DIGITAL Y BOT DE ACOMPAÑAMIENTO EMOCIONAL (Minutos 70 - 80)",
                 "Redacta el Bloque IV en prosa oratoria magistral continua. Expón dos casos éticos profundos de la industria: 1) Los chatbots de compañía romántica/afectiva basados en IA y su papel en el aislamiento existencial, y 2) Las aplicaciones educativas gamificadas que eliminan toda fricción intelectual en el aprendizaje. Plantea preguntas socráticas de gran calado académico: ¿es preferible una felicidad inofensiva e inerte a la fricción de una existencia auténticamente libre?"),
                
                ("## V. CONCLUSIÓN, SÍNTESIS Y TAREA DE PENSAMIENTO (Minutos 80 - 90)",
                 "Redacta el Bloque V de cierre. Conclusión que exhorte a los ingenieros a diseñar sistemas respetando la fricción virtuosa del intelecto. Tarea práctica de pensamiento: auditar la propia dieta cognitiva de estímulos digitales. Conexión con el Módulo IV (Tema 9: Entropía y límites físicos).")
            ]
        
        # Esquema dinámico general para los demás temas
        st1 = subtopics[0] if len(subtopics) > 0 else "Fundamentos conceptuales"
        st2 = subtopics[1] if len(subtopics) > 1 else "Análisis técnico y filosófico"
        st3 = subtopics[2] if len(subtopics) > 2 else "Crítica contemporánea"

        return [
            (f"## I. INTRODUCCIÓN: EL CÓDIGO FUENTE DE LA REALIDAD (Minutos 0 - 15)",
             f"Redacta el Bloque I introductorio para el Tema {theme_number}: '{theme_title}'. Entrada reflexiva del Catedrático al aula, interpelación socrática a los estudiantes y planteamiento del conflicto ontológico central de este tema: {st1}."),
            
            (f"## II. NÚCLEO TEÓRICO Y CONCEPTUAL: {st1.upper()} (Minutos 15 - 45)",
             f"Redacta el Bloque II teórico enfocado estrictamente en '{theme_title}' y los subtemas: {st1} y {st2}. Cruza los conceptos con la ingeniería de software y la filosofía clásica de manera rigurosa y contrastada."),
            
            (f"## III. ANÁLISIS DOCUMENTAL Y CRÍTICA: {st2.upper()} (Minutos 45 - 70)",
             f"Redacta el Bloque III de exégesis y crítica conceptual enfocado en '{st3}' y las fuentes documentales indexadas en el contexto RAG, incorporando citas con firmas canónicas sin repetirlas y contextualizando el trasfondo de las ideas."),
            
            (f"## IV. CASOS PRÁCTICOS Y DEBATE APLICADO: DILEMAS ÉTICOS EN LA INDUSTRIA (Minutos 70 - 80)",
             f"Redacta el Bloque IV en prosa oratoria magistral continua. Expón 2 o 3 casos reales y dilemas éticos contemporáneos derivados de '{theme_title}'. Interpela a los estudiantes con preguntas socráticas sin usar guiones teatrales ficticios."),
            
            (f"## V. CONCLUSIÓN, SÍNTESIS Y TAREA DE PENSAMIENTO (Minutos 80 - 90)",
             f"Redacta el Bloque V de cierre. Síntesis profunda de la clase, advertencia humanista final a los futuros ingenieros, tarea práctica de reflexión para la siguiente sesión y mención al próximo tema.")
        ]
    async def draft_lesson(self, theme_number: int, theme_title: str, subtopics: list, rag_context: str, editor = None, key_concepts: list = None, draft_file_path: Optional[str] = None, progress_callback = None, quotes: Optional[List[quote_bank.Quote]] = None, review: Optional[Callable[[str, str], List[Dict]]] = None) -> str:
        """Planifica el reparto de la lección y redacta cada bloque, revisándolo antes de aceptarlo."""
        mod_label, mod_name = MODULE_MAPPING.get(theme_number, (f"Módulo {theme_number}", "Desarrollo Temático"))
        
        header_text = f"""# **TRANSCRIPCIÓN MAGISTRAL: TEMA {theme_number}**

**Curso:** Introducción a la Filosofía y Pensamiento Crítico para IA

**{mod_label}:** {mod_name}

**Tema:** {theme_title}
"""
        full_blocks = [header_text.strip()]
        subtopics_str = "\n".join(f"- {s}" for s in subtopics)
        block_plan = self._get_dynamic_block_plan(theme_number, theme_title, subtopics)
        bank = {q.key: q for q in quotes or []}
        numerals = [BLOCK_NUMBER_RE.match(h).group(1) for h, _ in block_plan]

        async def progress(message: str):
            if progress_callback:
                result = progress_callback(message)
                if inspect.isawaitable(result):
                    await result

        # Si hay archivo de destino, escribir la cabecera inicialmente
        if draft_file_path:
            with open(draft_file_path, "w", encoding="utf-8") as f:
                f.write("\n\n".join(full_blocks))

        await progress("Catedrático preparando el guion de la lección...")
        answer = await self.generate_response(prompt=outline.OUTLINE_PROMPT.format(
            theme_number=theme_number, theme_title=theme_title, subtopics=subtopics_str,
            concepts=", ".join(key_concepts or []) or "los propios del tema",
            blocks="\n".join(f"{h}\n  ({parts_for(h)} apartados) {instruction}" for h, instruction in block_plan),
            quotes=quote_bank.listing(list(bank.values())), per_block=outline.QUOTES_PER_BLOCK))
        # Sin guion legible, el reparto de citas y conceptos lo hace el código.
        plans = outline.parse("" if answer.startswith("[ERROR") else answer, numerals, list(bank), key_concepts or [])
        characters = self._character_sheet(theme_number)

        for number, ((block_header, block_instruction), plan) in enumerate(zip(block_plan, plans)):
            budget = style.block_budget(block_header) or CHARS_PER_PART
            parts = parts_for(block_header)
            target = round(budget / parts)
            sections = sections_for(plan, parts)
            treated = "\n".join(f"- {p.thesis}" for p in plans[:number] if p.thesis) or "(nada todavía)"
            others = "\n".join(f"- {h}" for h, _ in block_plan if h != block_header)
            written: List[str] = []

            for part, (title, idea) in enumerate(sections):
                await progress(f"Catedrático redactando: {block_header} (parte {part + 1}/{parts})...")
                previous_text = "\n\n".join(full_blocks + written)
                last_paragraph = previous_text.split("\n\n")[-1] if number or part else "(es el comienzo)"
                available = quote_bank.listing([bank[k] for k in plan.quotes[part::parts]])
                retake = ""
                if plan.retake and part == parts - 1:
                    quote = bank[plan.retake[0]]
                    retake = (f"\nPUEDES RETOMAR, diciendo que vuelves sobre ella y para qué ({plan.retake[1]}):\n"
                              f"{quote_bank.listing([quote])}\n")
                heading = block_header if part == 0 else f"### {title}"
                done = "\n".join(f"- {t}: {i}" for t, i in sections[:part]) or "(nada todavía)"
                pending = "\n".join(f"- {t}" for t, _ in sections[part + 1:]) or "(esta es la última parte)"
                prompt = f"""Redactamos por partes la lección de 90 minutos del TEMA {theme_number}: {theme_title} ({mod_label}: {mod_name}).

SECCIÓN ESPECÍFICA A REDACTAR AHORA:
{heading}

PERTENECE AL BLOQUE: {block_header}
ENFOQUE DEL BLOQUE: {block_instruction}
GUION DEL BLOQUE:
{plan.notes or "(sin guion: cíñete al enfoque)"}

TU PARTE ({part + 1} de {parts}): {title}. {idea}
Del enfoque y del guion, desarrolla SOLO lo que corresponde a tu parte.
Partes anteriores de este bloque (no las repitas):
{done}
Partes posteriores (no las adelantes):
{pending}

YA TRATADO EN BLOQUES ANTERIORES (no lo repitas ni lo resumas):
{treated}

ÚLTIMO PÁRRAFO ESCRITO (continúa sin repetirlo ni volver a saludar):
{last_paragraph}

CITAS DISPONIBLES:
{available}
{retake}
CITAS YA USADAS:
{used_quotes_listing(previous_text)}

PERSONAJES (la primera vez que aparezcan, di en una frase tuya que son personajes de la novela y quiénes son; no copies esta ficha):
{characters}

OTROS BLOQUES DE LA LECCIÓN (se redactan aparte: no los escribas ni adelantes sus casos o su conclusión):
{others}

REGLAS:
1. Redacta ÚNICAMENTE esta parte, comenzando con la línea '{heading}'.
2. Extensión obligatoria: al menos {target} caracteres (unas {round(target / 6)} palabras, en {round(target / 250)} párrafos cortos o más).
3. Párrafos de menos de 80 palabras. «Debemos» como máximo una vez.
4. De las citas, copia solo la frase entre comillas y su firma. Entre comillas, nada más.
5. Presenta cada cita con naturalidad, sin comentar si es nueva; solo si repites una de las YA USADAS, di que vuelves sobre ella.
6. {"Cierra el bloque en pocas líneas." if part == parts - 1 else "No concluyas ni anuncies lo que viene: el bloque continúa."}
7. Sin diagramas en bloques de código ni encabezados por debajo de H3 (###).
"""
                text = await self._write_part(prompt, rag_context, heading, previous_text, review, target, list(bank.values()))
                for quote in bank.values():  # el modelo a veces copia la ficha de la cita
                    text = text.replace(f" ({quote.author}, {quote.title})", "")

                # Aplicar pulido estilístico por parte de forma individual para mantener calidad y extensión
                if editor:
                    text = await editor.polish_block(text, heading, theme_title)
                written.append(text)

                # Escribir borrador parcial progresivamente
                if draft_file_path:
                    with open(draft_file_path, "w", encoding="utf-8") as f:
                        f.write("\n\n".join(full_blocks + written))

            full_blocks.extend(written)

        complete_lecture = "\n\n".join(full_blocks)
        return complete_lecture

    @staticmethod
    def _character_sheet(theme_number: int) -> str:
        return "\n".join(
            f"- {c['name']} (novela «{w['title']}», de {w['author']}): {c['description']}"
            for w in style.load_works() if theme_number in w.get("themes", []) for c in w["characters"]) or "(ninguno)"

    async def _write_part(self, prompt: str, rag_context: str, heading: str, previous: str, review, target: int, quotes: List[quote_bank.Quote]) -> str:
        """Hasta BLOCK_ATTEMPTS versiones; se queda con la que menos incumple.

        El tercer intento solo se gasta si queda algo que impediría publicar.
        """
        best, best_score, feedback = "", None, ""
        for attempt in range(BLOCK_ATTEMPTS):
            answer = await self.generate_response(prompt=prompt + feedback, context=rag_context)
            if answer.startswith("[ERROR") and best:
                break  # un error del modelo nunca reemplaza una versión ya escrita
            text = quote_bank.restore_quote_marks(clean_block(answer, heading), quotes)
            text = drop_echoes(text, previous)
            degenerate = degenerate_share(answer) > MAX_DEGENERATE_SHARE
            problems = review(text, previous) if review else []
            blocking = sum(bool(p["blocking"]) for p in problems)
            short = bool(review) and len(text) < target * MIN_PART_SHARE
            if short:
                problems.append({"blocking": False, "message":
                                 f"Quedó corta: {len(text)} caracteres; necesita al menos {target}. Añade argumentos y ejemplos nuevos, sin repetir."})
            warnings_count = len(problems) - blocking
            # Entre versiones sin fallos graves gana la que no quede corta y avise menos.
            score = (answer.startswith("[ERROR"), degenerate, blocking, short, warnings_count, -len(text))
            if best_score is None or score < best_score:
                best, best_score = text, score
            if not (degenerate or problems) or (attempt and not (degenerate or best_score[2])):
                break
            if problems:
                listing = "\n".join(f"- {p['message']}" for p in problems)
                feedback = f"\nTU VERSIÓN ANTERIOR DE ESTA PARTE INCUMPLIÓ ESTO. Reescríbela entera corrigiéndolo:\n{listing}\n"
        return best
