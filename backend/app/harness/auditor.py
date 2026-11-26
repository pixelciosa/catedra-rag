import re
from typing import List, Dict, Any, Tuple
from app.services.rag_service import rag_service

class CitationAuditor:
    """Auditor fáctico que extrae y valida citas bibliográficas y referencias de autores contra RAG."""

    KNOWN_AUTHORS = [
        "Sócrates", "Platón", "Aristóteles", "Boecio", "Mounier", "Marco Aurelio",
        "Arthur Schopenhauer", "Schopenhauer", "George Orwell", "Orwell",
        "Aldous Huxley", "Huxley", "Adrian Salbuchi", "Salbuchi", "Gene Sharp",
        "Jeremy Rifkin", "Rifkin", "Darrell Huff", "Huff", "Karen Hao", "Hao",
        "Santiago Bilinkis", "Bilinkis", "Yann LeCun", "LeCun", "Geoff Hinton", "Hinton"
    ]

    @classmethod
    def extract_citations(cls, text: str) -> List[Dict[str, Any]]:
        """Extrae citas entre comillas y menciones atribuidas a autores conocidos."""
        citations = []
        
        # 1. Citas entrecomilladas con posible firma [Autor...]
        quote_pattern = r'["«“]([^"»”]{15,250})["»”](?:\s*(\[[^\]]+\]))?'
        for match in re.finditer(quote_pattern, text):
            quote_content = match.group(1).strip()
            explicit_sig = match.group(2)
            
            # Buscar si se menciona algún autor en el párrafo circundante
            start_pos = max(0, match.start() - 150)
            end_pos = min(len(text), match.end() + 150)
            surrounding = text[start_pos:end_pos]
            
            detected_author = None
            for author in cls.KNOWN_AUTHORS:
                if author.lower() in surrounding.lower():
                    detected_author = author
                    break
                    
            citations.append({
                "quote": quote_content,
                "author": detected_author or "Autor no explicitado",
                "explicit_signature": explicit_sig,
                "context": surrounding
            })
            
        return citations

    @classmethod
    def audit_lesson_citations(cls, text: str) -> Tuple[bool, List[Dict[str, Any]], str]:
        """Verifica las citas extraídas contra la base vectorial y emite dictamen."""
        extracted = cls.extract_citations(text)
        if not extracted:
            return True, [], "No se detectaron citas textuales complejas que requieran verificación."

        audit_results = []
        has_critical_failure = False

        for item in extracted:
            quote = item["quote"]
            author = item["author"] if item["author"] != "Autor no explicitado" else None
            
            # Contrastar con ChromaDB
            verification = rag_service.verify_quote(quote_text=quote, author=author)
            
            result_entry = {
                "quote": quote,
                "author": item["author"],
                "verified": verification["verified"],
                "confidence": verification["confidence"],
                "suggested_signature": verification["signature"],
                "matched_text": verification["matched_text"][:120] if verification["matched_text"] else ""
            }
            
            # Si tiene firma explícita o confianza suficiente, se aprueba
            if item.get("explicit_signature") or verification["verified"] or verification["confidence"] >= 0.70:
                result_entry["status"] = "PASS"
            else:
                result_entry["status"] = "FAIL"
                result_entry["error"] = f"Cita atribuida a '{item['author']}' no confirmada en /knowledge_base/. Riesgo de alucinación."
                has_critical_failure = True
                
            audit_results.append(result_entry)

        # Generar reporte textual
        report_lines = [f"📊 REPORTE DE AUDITORÍA FÁCTICA ({len(audit_results)} citas analizadas):"]
        for idx, res in enumerate(audit_results, 1):
            status_icon = "✅ PASS" if res["status"] == "PASS" else "❌ FAIL"
            sig = f" -> Firma: {res['suggested_signature']}" if res.get('suggested_signature') else ""
            report_lines.append(f"{idx}. {status_icon} [{res['author']}]: \"{res['quote'][:60]}...\" (Conf: {res['confidence']:.2f}){sig}")
            if res["status"] == "FAIL":
                report_lines.append(f"   Advertencia: {res.get('error')}")

        summary = "\n".join(report_lines)
        is_approved = not has_critical_failure
        return is_approved, audit_results, summary
