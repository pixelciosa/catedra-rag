import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Tuple
from app.config import settings
from app.agents.base import BaseAgent

VERSIONER_SYSTEM_PROMPT = """Eres el Agente Versionador de Cátedra-AI-Lesson-Engine. Eres responsable de la integridad del historial de lecciones, la aplicación estricta de Versionado Semántico (SemVer) y el mantenimiento de CHANGELOG.md.

Tus funciones:
1. Determinar el incremento de versión:
   - MAJOR (vX.0.0): Creación inicial o reestructuración completa de una lección.
   - MINOR (v1.X.0): Incorporación de nuevos módulos temáticos, lecturas o casos de estudio.
   - PATCH (v1.0.X): Corrección de formato, ajuste de citas bibliográficas o pulido de redacción.
2. Archivar la lección aprobada en /lessons/published/ siguiendo el estándar: tema_XX_nombre_del_tema.vX.Y.Z.md.
3. Generar una entrada descriptiva en CHANGELOG.md detallando fecha, autor del cambio, estado de validación y resumen de modificaciones.
"""

class VersionerAgent(BaseAgent):
    """Agente Versionador: Gestiona SemVer, archivo de lecciones y registro en CHANGELOG.md."""

    def __init__(self):
        super().__init__(
            role_name="Versionador",
            system_prompt=VERSIONER_SYSTEM_PROMPT,
            temperature=0.1,
            max_tokens=2048
        )

    def publish_lesson(self, theme_number: int, theme_slug: str, content: str, version: str = "v1.0.0", change_summary: str = "Creación y certificación inicial") -> Path:
        """Guarda la lección en /lessons/published/ y actualiza CHANGELOG.md."""
        file_name = f"tema_{theme_number:02d}_{theme_slug}.{version}.md"
        published_path = settings.PUBLISHED_DIR / file_name
        
        # Guardar archivo
        with open(published_path, "w", encoding="utf-8") as f:
            f.write(content)
            
        # Actualizar CHANGELOG.md
        changelog_path = settings.BASE_DIR / "CHANGELOG.md"
        today = datetime.now().strftime("%Y-%m-%d")
        entry = f"""
## [{version}] - {today} - Tema {theme_number}
### Publicado: `{file_name}`
- **Estado:** Aprobado por Arnés de Validación (Linter + Fact-Checker) y Usuario.
- **Resumen:** {change_summary}.
"""
        if changelog_path.exists():
            with open(changelog_path, "r", encoding="utf-8") as f:
                old_content = f.read()
            # Insertar tras [Unreleased]
            if "## [Unreleased]" in old_content:
                parts = old_content.split("## [Unreleased]", 1)
                new_changelog = parts[0] + "## [Unreleased]" + entry + parts[1]
            else:
                new_changelog = old_content + entry
            with open(changelog_path, "w", encoding="utf-8") as f:
                f.write(new_changelog)
                
        return published_path
