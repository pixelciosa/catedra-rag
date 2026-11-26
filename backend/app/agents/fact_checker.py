import re
from typing import Dict, Any, List
from app.agents.base import BaseAgent

FACT_CHECKER_SYSTEM_PROMPT = """Eres el Agente Fact-Checker y Auditor de Veracidad de Cátedra-AI-Lesson-Engine. Tu función es contrastar con precisión quirúrgica cada cita, paráfrasis, fecha o atribución a autores (Sócrates, Platón, Aristóteles, Boecio, Mounier, Marco Aurelio, Orwell, Salbuchi, Huxley, Schopenhauer, Gene Sharp, Jeremy Rifkin, Darrell Huff, Karen Hao, Geoff Hinton, Santiago Bilinkis, Yann LeCun, etc.).

Tu procedimiento de verificación y corrección:
1. Extraer todas las citas entrecomilladas y referencias atribuidas a autores específicos en el borrador.
2. Contrastar cada una contra el repositorio documental provisto en el contexto RAG y SOURCES_CATALOG.md.
3. TOLERANCIA CERO A ALUCINACIONES:
   - Si una cita es apócrifa, deformada o atribuida al autor incorrecto, corrígela reemplazándola por la cita o paráfrasis canónica auténtica e inserta su firma de trazabilidad canónica (ej. [Aldous Huxley_Un mundo feliz_Pag169] o [Salbuchi_Bienvenidos a la Jungla_Pag19_P3]).
   - Si la cita es fidedigna y verificable, asegúrate de que conserve su firma canónica.
4. FORMATO DE SALIDA ESTRICTO:
   - Devuelve ÚNICAMENTE el texto íntegro de la lección en Markdown, comenzando directamente con '# **TRANSCRIPCIÓN MAGISTRAL: TEMA X**'.
   - PROHIBIDO incluir introducciones, preámbulos, encabezados de reporte o notas conversacionales al inicio o al final."""

def remove_verbatim_repetitions(text: str) -> str:
    """Elimina frases u oraciones consecutivas o muy cercanas en el texto que sean idénticas (más de 6 palabras)."""
    paragraphs = text.split("\n\n")
    cleaned_paragraphs = []
    seen_sentences_global = set()
    
    for para in paragraphs:
        para_stripped = para.strip()
        if not para_stripped:
            cleaned_paragraphs.append("")
            continue
            
        # Si es encabezado o metadato inicial, conservarlo tal cual sin filtrar
        if (para_stripped.startswith("#") or 
            para_stripped.startswith("**Curso:") or 
            para_stripped.startswith("**Módulo:") or 
            para_stripped.startswith("**Tema:") or
            para_stripped.startswith("Curso:") or
            para_stripped.startswith("Tema:")):
            cleaned_paragraphs.append(para_stripped)
            continue
            
        # Separar el párrafo en oraciones respetando puntos
        sentences = re.split(r'(?<=[.!?])\s+', para_stripped)
        cleaned_sentences = []
        for sent in sentences:
            sent_stripped = sent.strip()
            if not sent_stripped:
                continue
                
            # Formatear la oración para comparación: quitar mayúsculas y caracteres no alfanuméricos
            sent_clean = sent_stripped.lower()
            sent_clean = re.sub(r'[^a-zA-Z0-9áéíóúüñ]', '', sent_clean)
            
            words = sent_stripped.split()
            # Si tiene más de 6 palabras y ya la vimos, omitir duplicado verbatim
            if len(words) > 6 and sent_clean in seen_sentences_global:
                continue
                
            if len(words) > 6:
                seen_sentences_global.add(sent_clean)
            cleaned_sentences.append(sent_stripped)
            
        if cleaned_sentences:
            cleaned_paragraphs.append(" ".join(cleaned_sentences))
            
    result = "\n\n".join(cleaned_paragraphs)
    return re.sub(r'\n{3,}', '\n\n', result).strip()

def clean_lesson_markdown(response_text: str) -> str:
    """Extrae el texto limpio de la lección eliminando fenced code blocks, preámbulos y repeticiones verbatim."""
    cleaned = response_text.strip()
    # Quitar envolturas de código markdown
    if cleaned.startswith("```"):
        cleaned = re.sub(r'^```(?:markdown)?\s*', '', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\s*```$', '', cleaned)
    
    # Encontrar la primera línea que comience con # o contenga el titular
    lines = cleaned.splitlines()
    target_start_idx = None
    for idx, line in enumerate(lines):
        if line.strip().startswith("#") and "TRANSCRIPCIÓN" in line:
            target_start_idx = idx
            break
            
    if target_start_idx is not None:
        cleaned = "\n".join(lines[target_start_idx:]).strip()
    elif cleaned.startswith("**TRANSCRIPCIÓN"):
        cleaned = f"# {cleaned}"
        
    return remove_verbatim_repetitions(cleaned)

class FactCheckerAgent(BaseAgent):
    """Agente Fact-Checker: Auditor fáctico de citas y referencias."""

    def __init__(self):
        super().__init__(
            role_name="Fact-Checker",
            system_prompt=FACT_CHECKER_SYSTEM_PROMPT,
            temperature=0.05,
            max_tokens=8192
        )

    async def audit_and_suggest_fixes(self, draft_text: str, rag_context: str, audit_summary: str) -> str:
        prompt = f"""Audita y corrige las citas del siguiente borrador magistral de 90 minutos:

DIAGNÓSTICO DEL LINTER Y AUDITOR VECTORIAL:
{audit_summary}

GUION A AUDITAR:
{draft_text}

INSTRUCCIONES OBLIGATORIAS:
1. Corrige cualquier cita dudosa o deformada, integrando la formulación canónica respaldada por los textos en el contexto RAG.
2. Añade las firmas de trazabilidad [Autor_Obra_Ref] donde corresponda.
3. Mantén intacta la extensión completa (12.000 a 20.000 caracteres) y la estructura de bloques temporales (## I a ## V).
4. Devuelve ÚNICAMENTE el texto completo en Markdown comenzando por el título '# **TRANSCRIPCIÓN MAGISTRAL: TEMA...'."""

        response = await self.generate_response(prompt=prompt, context=rag_context)
        return clean_lesson_markdown(response)
