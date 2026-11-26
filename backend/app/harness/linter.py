import re
from typing import List, Dict, Any, Tuple
from app.services.citations import citation_reuse_problems
from app.services.degeneration import MAX_DEGENERATE_SHARE, degenerate_share

BLOCK_NUMBER_RE = re.compile(r'^##\s+[\*_\s]*([IVXL]+)\\?\s*[\.\):\-]')
MINUTES_RE = re.compile(r'minutos?\s+(\d+)\s*(?:\\?[-–—]|a)\s*(\d+)', re.IGNORECASE)
ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50}


def _roman_to_int(numeral: str) -> int:
    values = [ROMAN_VALUES[c] for c in numeral]
    return sum(-v if v < nxt else v for v, nxt in zip(values, values[1:] + [0]))

class MarkdownLinter:
    """Validador sintáctico y de restricciones de formato para lecciones magistrales."""

    FORBIDDEN_ASCII_PATTERNS = [
        r'\+[-=+\|]{3,}\+',                  # Cajas tipo +----+
        r'\|[ \t]*[A-Za-z0-9_]{2,}[ \t]*\|', # Columnas o cajas ASCII
        r'[-=]{2,}>|<[-=]{2,}',               # Flechas de flujo --> o <--
        r'```(?:ascii|diagram|flowchart|box|tree|text|txt)',
        r'```[\s\S]*?(?:\+--|\-\->|\|)[\s\S]*?```' # Bloque de código con diagramas
    ]

    # Infracciones que el Editor no puede arreglar reescribiendo la lección entera.
    STRUCTURE_CODES = {
        "ERR_BLOCK_UNNUMBERED", "ERR_DUPLICATE_BLOCK", "ERR_BLOCK_ORDER",
        "ERR_BLOCK_MINUTES", "ERR_BLOCK_OVERLAP",
    }

    # Uso indebido de citas: código y explicación según el problema.
    REUSE_ERRORS = {
        "unacknowledged": ("ERR_REPEATED_CITATION",
                           "Cita repetida: diga expresamente que vuelve sobre ella y para qué, o elimínela."),
        "overused": ("ERR_CITATION_OVERUSED", "Una cita solo puede usarse dos veces: elimine esta aparición."),
        "false_recall": ("ERR_FALSE_RECALL", "Se presenta como ya vista una cita que aparece por primera vez."),
    }
    REUSE_CODES = {code for code, _ in REUSE_ERRORS.values()}

    @staticmethod
    def _check_blocks(lines: List[str]) -> List[Dict[str, Any]]:
        """Numerales romanos consecutivos desde I, sin repetidos, y minutajes sin superposición."""
        violations: List[Dict[str, Any]] = []
        seen: Dict[int, int] = {}
        ranges: List[Tuple[int, int, int]] = []

        def report(code: str, line_num: int, message: str):
            violations.append({"line": line_num, "code": code, "message": message,
                               "snippet": lines[line_num - 1].strip()})

        for line_num, line in enumerate(lines, 1):
            header = line.strip()
            if not header.startswith("## "):
                continue
            number = BLOCK_NUMBER_RE.match(header)
            if not number:
                report("ERR_BLOCK_UNNUMBERED", line_num, "Cada bloque '##' debe empezar con un numeral romano.")
            else:
                value = _roman_to_int(number.group(1))
                if value in seen:
                    report("ERR_DUPLICATE_BLOCK", line_num,
                           f"El bloque {number.group(1)} ya apareció en la línea {seen[value]}.")
                elif value != max(seen, default=0) + 1:
                    report("ERR_BLOCK_ORDER", line_num,
                           f"Bloque {number.group(1)} fuera de orden: se esperaba el número {max(seen, default=0) + 1}.")
                seen.setdefault(value, line_num)

            minutes = MINUTES_RE.search(header)
            if not minutes or int(minutes.group(1)) >= int(minutes.group(2)):
                report("ERR_BLOCK_MINUTES", line_num,
                       "Cada bloque necesita un minutaje válido: '(Minutos X - Y)' con X menor que Y.")
                continue
            start, end = int(minutes.group(1)), int(minutes.group(2))
            clash = next((r for r in ranges if start < r[1] and r[0] < end), None)
            if clash:
                report("ERR_BLOCK_OVERLAP", line_num,
                       f"Los minutos {start}-{end} se superponen con {clash[0]}-{clash[1]} (línea {clash[2]}).")
            ranges.append((start, end, line_num))
        return violations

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

        violations.extend(cls._check_blocks(lines))

        # 4. Citas textuales repetidas
        for citation in citation_reuse_problems(markdown_text):
            code, message = cls.REUSE_ERRORS[citation.problem]
            violations.append({
                "line": markdown_text[:citation.start].count("\n") + 1,
                "code": code,
                "message": message,
                "snippet": citation.quote[:100]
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
