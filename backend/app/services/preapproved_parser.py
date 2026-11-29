import re
from pathlib import Path
from typing import Dict, Any, List, Tuple
from app.config import settings
from app.harness.linter import MarkdownLinter
from app.harness.auditor import CitationAuditor

class PreapprovedLessonsParser:
    """Parsea, extrae y audita las lecciones 1 a 6 de 'WIP Lecciones pre aprobadas.md'."""
    
    _cached_lessons: Dict[int, Dict[str, Any]] = {}

    @classmethod
    def parse_all(cls, force_reload: bool = False) -> Dict[int, Dict[str, Any]]:
        if cls._cached_lessons and not force_reload:
            return cls._cached_lessons

        file_path = settings.BASE_DIR / "WIP Lecciones pre aprobadas.md"
        if not file_path.exists():
            raise FileNotFoundError(f"No se encontró el archivo: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        patterns = [
            (1, r'(?:^|\n)(?:#\s*)?(?:\*\*)?TEMA 1\b', r'(?:^|\n)(?:#\s*)?(?:\*\*)?TEMA 2\b'),
            (2, r'(?:^|\n)(?:#\s*)?(?:\*\*)?TEMA 2\b', r'(?:^|\n)(?:#\s*)?(?:\*\*)?(?:TRANSCRIPCIÓN MAGISTRAL:\s*)?TEMA 3\b'),
            (3, r'(?:^|\n)(?:#\s*)?(?:\*\*)?(?:TRANSCRIPCIÓN MAGISTRAL:\s*)?TEMA 3\b', r'(?:^|\n)(?:#\s*)?(?:\*\*)?(?:TRANSCRIPCIÓN MAGISTRAL:\s*)?TEMA 4\b'),
            (4, r'(?:^|\n)(?:#\s*)?(?:\*\*)?(?:TRANSCRIPCIÓN MAGISTRAL:\s*)?TEMA 4\b', r'(?:^|\n)(?:#\s*)?(?:\*\*)?(?:TRANSCRIPCIÓN MAGISTRAL:\s*)?TEMA 5\b'),
            (5, r'(?:^|\n)(?:#\s*)?(?:\*\*)?(?:TRANSCRIPCIÓN MAGISTRAL:\s*)?TEMA 5\b', r'(?:^|\n)(?:#\s*)?(?:\*\*)?(?:TRANSCRIPCIÓN MAGISTRAL:\s*)?TEMA 6\b'),
            (6, r'(?:^|\n)(?:#\s*)?(?:\*\*)?(?:TRANSCRIPCIÓN MAGISTRAL:\s*)?TEMA 6\b', r'$')
        ]

        extracted_lessons = {}
        
        for topic_num, start_pat, end_pat in patterns:
            start_match = re.search(start_pat, content)
            if not start_match:
                continue
                
            start_idx = start_match.start()
            
            if end_pat == '$':
                end_idx = len(content)
            else:
                end_match = re.search(end_pat, content[start_idx + 1:])
                if end_match:
                    end_idx = start_idx + 1 + end_match.start()
                else:
                    end_idx = len(content)
                    
            raw_text = content[start_idx:end_idx].strip()
            
            # Normalizar H1 inicial si no tiene '#'
            normalized_text = raw_text
            first_line = raw_text.split('\n')[0]
            if not first_line.strip().startswith('#'):
                normalized_text = f"# {raw_text}"

            # Auditar formato con el Linter determinista
            format_valid, format_violations = MarkdownLinter.validate(normalized_text)
            
            # Auditoría rápida fáctica
            fact_valid, citation_results, fact_summary = CitationAuditor.audit_lesson_citations(normalized_text)
            
            # Guardar en drafts, con sus metadatos de validación, solo si no existe
            draft_file = settings.DRAFTS_DIR / f"tema_{topic_num:02d}_borrador.md"
            if not draft_file.exists():
                with open(draft_file, "w", encoding="utf-8") as df:
                    df.write(normalized_text)
                from app.services.metadata import save_topic_metadata
                save_topic_metadata(topic_num, format_valid, fact_valid)
                
            extracted_lessons[topic_num] = {
                "topic_number": topic_num,
                "raw_text": normalized_text,
                "char_count": len(normalized_text),
                "line_count": len(normalized_text.split('\n')),
                "format_valid": format_valid,
                "format_violations": format_violations,
                "format_summary": MarkdownLinter.get_summary_report(format_violations),
                "fact_valid": fact_valid,
                "citation_results": citation_results,
                "fact_summary": fact_summary,
                "draft_path": str(draft_file)
            }

        cls._cached_lessons = extracted_lessons
        return extracted_lessons
