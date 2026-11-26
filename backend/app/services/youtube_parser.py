import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from youtube_transcript_api import YouTubeTranscriptApi

class YouTubeParser:
    """Extrae, limpia y segmenta transcripciones de YouTube con minutaje y firma de trazabilidad."""
    
    @staticmethod
    def extract_video_id(url: str) -> Optional[str]:
        """Obtiene el ID de video de YouTube a partir de diversas variantes de URL."""
        match = re.search(r'(?:v=|\/)([0-9A-Za-z_-]{11})', url)
        return match.group(1) if match else None

    @classmethod
    def fetch_and_clean_transcript(
        cls, 
        url: str, 
        author: str, 
        title_slug: str, 
        block_duration_sec: int = 120
    ) -> List[Dict[str, Any]]:
        """Descarga subtítulos/transcripción de YouTube y crea bloques temporales estructurados con firmas canónicas."""
        video_id = cls.extract_video_id(url)
        if not video_id:
            return []
            
        try:
            yt = YouTubeTranscriptApi()
            raw_entries = yt.fetch(video_id, languages=['es', 'es-419', 'es-ES', 'en'])
        except Exception:
            try:
                yt = YouTubeTranscriptApi()
                raw_entries = yt.fetch(video_id)
            except Exception:
                return []

        chunks = []
        current_block_entries = []
        current_block_start = 0.0

        for entry in raw_entries:
            # Compatibilidad con objeto Snippet o dict
            if hasattr(entry, 'text'):
                text = getattr(entry, 'text', '').replace('\n', ' ').strip()
                start = getattr(entry, 'start', 0.0)
            elif isinstance(entry, dict):
                text = entry.get('text', '').replace('\n', ' ').strip()
                start = entry.get('start', 0.0)
            else:
                continue
            
            if not text:
                continue
                
            if not current_block_entries:
                current_block_start = start
                
            current_block_entries.append(text)
            
            if (start - current_block_start) >= block_duration_sec:
                combined_text = " ".join(current_block_entries)
                minutes = int(current_block_start // 60)
                seconds = int(current_block_start % 60)
                timestamp_str = f"{minutes:02d}:{seconds:02d}"
                sig = f"[{author}_{title_slug}_Min{timestamp_str}]"
                
                chunks.append({
                    "text": combined_text,
                    "author": author,
                    "title": title_slug,
                    "timestamp": timestamp_str,
                    "start_sec": current_block_start,
                    "signature": sig,
                    "video_url": url
                })
                current_block_entries = []

        # Bloque remanente final
        if current_block_entries:
            combined_text = " ".join(current_block_entries)
            minutes = int(current_block_start // 60)
            seconds = int(current_block_start % 60)
            timestamp_str = f"{minutes:02d}:{seconds:02d}"
            sig = f"[{author}_{title_slug}_Min{timestamp_str}]"
            chunks.append({
                "text": combined_text,
                "author": author,
                "title": title_slug,
                "timestamp": timestamp_str,
                "start_sec": current_block_start,
                "signature": sig,
                "video_url": url
            })

        return chunks
