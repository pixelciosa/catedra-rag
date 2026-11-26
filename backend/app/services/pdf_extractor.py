import re
from pathlib import Path
from typing import List, Dict, Any
from pypdf import PdfReader

class PDFExtractor:
    """Extrae texto, limpia y segmenta documentos PDF con firmas de trazabilidad."""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Limpia caracteres extraños, espacios múltiples y saltos de línea irregulares."""
        text = re.sub(r'\r\n', '\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    @classmethod
    def extract_and_chunk(
        cls, 
        pdf_path: Path, 
        author: str, 
        title_slug: str, 
        chunk_size_words: int = 250, 
        overlap_words: int = 35
    ) -> List[Dict[str, Any]]:
        """Extrae el texto de un PDF por páginas y lo segmenta con metadatos de trazabilidad."""
        reader = PdfReader(str(pdf_path))
        chunks = []
        
        for page_idx, page in enumerate(reader.pages):
            raw_text = page.extract_text() or ""
            cleaned_text = cls.clean_text(raw_text)
            if not cleaned_text or len(cleaned_text) < 50:
                continue
                
            words = cleaned_text.split()
            page_num = page_idx + 1
            
            if len(words) <= chunk_size_words:
                sig = f"[{author}_{title_slug}_Pag{page_num}]"
                chunks.append({
                    "text": cleaned_text,
                    "author": author,
                    "title": title_slug,
                    "page": page_num,
                    "signature": sig,
                    "source_file": pdf_path.name
                })
            else:
                # Chunking con ventana deslizante y overlap
                start = 0
                part = 1
                while start < len(words):
                    end = min(start + chunk_size_words, len(words))
                    chunk_text = " ".join(words[start:end])
                    sig = f"[{author}_{title_slug}_Pag{page_num}_P{part}]"
                    chunks.append({
                        "text": chunk_text,
                        "author": author,
                        "title": title_slug,
                        "page": page_num,
                        "signature": sig,
                        "source_file": pdf_path.name
                    })
                    if end == len(words):
                        break
                    start += (chunk_size_words - overlap_words)
                    part += 1
                    
        return chunks
