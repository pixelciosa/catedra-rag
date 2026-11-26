from typing import Dict, Any, List
from app.agents.base import BaseAgent
from app.agents.knowledge_mgr import KnowledgeManagerAgent
from app.agents.versioner import VersionerAgent
from app.harness.engine import harness_engine

ORCHESTRATOR_SYSTEM_PROMPT = """Eres el Agente Orquestador y Arquitecto Principal de Cátedra-AI-Lesson-Engine. Tu misión es gobernar el flujo de trabajo para la creación, edición, validación y versionado de las lecciones del curso de Filosofía, Sociología y Ética de la IA.

Tus responsabilidades:
1. Recibir y entender las solicitudes del usuario.
2. Coordinar a los 5 agentes especializados a través del arnés de ingeniería.
3. Supervisar el cumplimiento estricto de las reglas y reportar diagnósticos en tiempo real al usuario.
"""

class OrchestratorAgent(BaseAgent):
    """Agente Orquestador: Interfaz central y coordinador maestro del arnés."""

    def __init__(self):
        super().__init__(
            role_name="Orquestador Maestro",
            system_prompt=ORCHESTRATOR_SYSTEM_PROMPT,
            temperature=0.2,
            max_tokens=2048
        )
        self.knowledge_mgr = KnowledgeManagerAgent()
        self.versioner = VersionerAgent()
        self.harness = harness_engine

    def run_ingestion(self) -> Dict[str, Any]:
        """Ejecuta la ingestión documental completa."""
        return self.knowledge_mgr.ingest_all_sources()

    async def generate_lesson(self, theme_number: int, theme_title: str, subtopics: List[str], callback=None) -> Dict[str, Any]:
        """Ejecuta la redacción y validación de una lección a través del arnés."""
        return await self.harness.execute_lesson_lifecycle(
            theme_number=theme_number,
            theme_title=theme_title,
            subtopics=subtopics,
            status_callback=callback
        )

    def publish_approved_lesson(self, theme_number: int, theme_slug: str, content: str, version: str = "v1.0.0", summary: str = "Aprobado por el usuario"):
        """Publica y archiva la lección final."""
        return self.versioner.publish_lesson(
            theme_number=theme_number,
            theme_slug=theme_slug,
            content=content,
            version=version,
            change_summary=summary
        )

orchestrator = OrchestratorAgent()
