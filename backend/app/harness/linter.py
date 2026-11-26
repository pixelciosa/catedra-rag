import re
from typing import List, Dict, Any, Tuple
from app.services.degeneration import MAX_DEGENERATE_SHARE, degenerate_share

class MarkdownLinter:
    """Validador sintáctico y de restricciones de formato para lecciones magistrales."""

    FORBIDDEN_ASCII_PATTERNS = [
        r'\+[-=+\|]{3,}\+',                  # Cajas tipo +----+
        r'\|[ \t]*[A-Za-z0-9_]{2,}[ \t]*\|', # Columnas o cajas ASCII
        r'[-=]{2,}>|<[-=]{2,}',               # Flechas de flujo --> o <--
        r'```(?:ascii|diagram|flowchart|box|tree|text|txt)',
        r'```[\s\S]*?(?:\+--|\-\->|\|)[\s\S]*?```' # Bloque de código con diagramas
    ]

    @classmethod
    def validate(cls, markdown_text: str) -> Tuple[bool, List[Dict[str, Any]]]:
        """Audita el texto markdown y devuelve (es_valido, lista_de_violaciones)."""
        violations = []
        lines = markdown_text.split('\n')

        # 1. Validación de Encabezados (Solo #, ##, ###)
        h1_count = 0
        for line_num, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith('#'):
                header_match = re.match(r'^(#{1,6})\s+(.+)$', stripped)
                if header_match:
                    level = len(header_match.group(1))
                    if level == 1:
                        h1_count += 1
                        if h1_count > 1:
                            violations.append({
                                "line": line_num,
                                "code": "ERR_MULTIPLE_H1",
                                "message": "Solo se permite un Encabezado H1 (#) para el título principal de la lección.",
                                "snippet": line
                            })
                    elif level > 3:
                        violations.append({
                            "line": line_num,
                            "code": "ERR_INVALID_HEADER_DEPTH",
                            "message": f"Encabezado de nivel H{level} ({'#'*level}) prohibido. Conviértalo a H3 (###) o lista con viñetas.",
                            "snippet": line
                        })

        # 2. Validación de Prohibición de Diagramas ASCII en Bloques de Código
        for pattern in cls.FORBIDDEN_ASCII_PATTERNS:
            for match in re.finditer(pattern, markdown_text, re.IGNORECASE):
                snippet = match.group(0)[:100]
                violations.append({
                    "line": 0,
                    "code": "ERR_FORBIDDEN_CODE_DIAGRAM",
                    "message": "PROHIBICIÓN ESTRICTA: Se detectó un bloque de código o diagrama ASCII. Debe transformarse en lista estructurada o prosa dialéctica.",
                    "snippet": snippet
                })

        # Texto degenerado (listas de palabras sin sintaxis o palabras pegadas)
        share = degenerate_share(markdown_text)
        if share > MAX_DEGENERATE_SHARE:
            violations.append({
                "line": 0,
                "code": "ERR_DEGENERATE_TEXT",
                "message": f"El {share:.0%} del texto no es prosa legible. Regenere la lección.",
                "snippet": ""
            })

        # 3. Validación de Bloques con Numeración Romana y Minutaje
        # Requisitos esenciales flexibles:
        # - Bloques H2 con números romanos (I., II., III., etc.) y minutajes
        # - Debe tener Introducción al inicio (Bloque I)
        # - Debe tener Debate con casos prácticos / aplicados / discusión
        # - Debe tener Cierre / Síntesis / Tarea
        h2_headers = [line.strip() for line in lines if line.strip().startswith('## ')]
        
        if not h2_headers:
            violations.append({
                "line": 0,
                "code": "ERR_NO_H2_BLOCKS",
                "message": "La lección debe contener bloques temporales '## ' con numeración romana y minutaje.",
                "snippet": "Faltan encabezados H2"
            })
        else:
            # Verificar Bloque I introductorio
            has_intro = any(re.search(r'##\s+[\*\s]*I[\.\s]+.*(introducci[oó]n|c[oó]digo\s+fuente)', h, re.IGNORECASE) for h in h2_headers)
            if not has_intro:
                violations.append({
                    "line": 0,
                    "code": "ERR_MISSING_INTRO_BLOCK",
                    "message": "El primer bloque debe ser introductorio con numeración romana: '## I. INTRODUCCIÓN... (Minutos 0 - XX)'.",
                    "snippet": h2_headers[0] if h2_headers else "## I."
                })

            # Verificar Bloque de Debate / Casos Prácticos
            has_debate = any(re.search(r'(debate|casos?\s+pr[aá]cticos?|casos?\s+reales?|discusi[oó]n\s+cr[ií]tica)', h, re.IGNORECASE) for h in h2_headers)
            if not has_debate:
                violations.append({
                    "line": 0,
                    "code": "ERR_MISSING_DEBATE_BLOCK",
                    "message": "La lección debe incluir un bloque de debate socrático / casos prácticos aplicados (ej. '## IV. DEBATE Y CASOS PRÁCTICOS...').",
                    "snippet": "Bloque de debate no encontrado"
                })

            # Verificar Bloque de Cierre / Síntesis / Tarea
            has_closure = any(re.search(r'(cierre|s[ií]ntesis|tarea|conclusi[oó]n)', h, re.IGNORECASE) for h in h2_headers)
            if not has_closure:
                violations.append({
                    "line": 0,
                    "code": "ERR_MISSING_CLOSURE_BLOCK",
                    "message": "La lección debe incluir un bloque final de Cierre, Síntesis y Tarea de pensamiento.",
                    "snippet": "Bloque de cierre no encontrado"
                })

        is_valid = len(violations) == 0
        return is_valid, violations

    @classmethod
    def get_summary_report(cls, violations: List[Dict[str, Any]]) -> str:
        if not violations:
            return "✅ Cumplimiento de formato y restricciones 100% certificado."
        report = ["❌ INFRACCIONES DE FORMATO DETECTADAS POR EL ARNÉS:"]
        for idx, v in enumerate(violations, 1):
            line_str = f" (Línea {v['line']})" if v['line'] > 0 else ""
            report.append(f"{idx}. [{v['code']}]{line_str}: {v['message']}")
            if v.get('snippet'):
                report.append(f"   Fragmento infractor: \"{v['snippet']}\"")
        return "\n".join(report)
