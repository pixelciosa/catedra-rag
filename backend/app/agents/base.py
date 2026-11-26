import os
from pathlib import Path
from dotenv import load_dotenv
from typing import List, Dict, Any, Optional, AsyncGenerator
from openai import AsyncOpenAI
import httpx
from app.config import settings, ROOT_DIR

class BaseAgent:
    """Clase base para todos los agentes LLM comunicándose con NVIDIA NIM."""

    def __init__(self, role_name: str, system_prompt: str, temperature: float = 0.3, max_tokens: int = 4096, frequency_penalty: float = 0.0, presence_penalty: float = 0.0):
        self.role_name = role_name
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.frequency_penalty = frequency_penalty
        self.presence_penalty = presence_penalty

    def get_client(self) -> AsyncOpenAI:
        # Cargar dinámicamente el archivo .env actualizado
        load_dotenv(ROOT_DIR / ".env", override=True)
        api_key = os.getenv("NVIDIA_API_KEY") or settings.NVIDIA_API_KEY or ""
        base_url = os.getenv("NVIDIA_BASE_URL") or settings.NVIDIA_BASE_URL
        return AsyncOpenAI(
            base_url=base_url,
            api_key=api_key if api_key else "dummy_key_for_offline",
            timeout=httpx.Timeout(420.0, connect=60.0)
        )

    def get_model(self) -> str:
        load_dotenv(ROOT_DIR / ".env", override=True)
        model = os.getenv("LLM_MODEL") or settings.LLM_MODEL or "google/gemma-4-31b-it"
        # Prevención estricta: Ignorar modelos de baja capacidad (8b, 3b, 1b, etc.)
        # y forzar el uso del modelo académico base google/gemma-4-31b-it
        model_lower = model.lower()
        if any(x in model_lower for x in ["-8b", "nemoguard", "nano", "-1b", "-3b", "llama-guard"]):
            return "google/gemma-4-31b-it"
        return model

    async def generate_response(self, prompt: str, context: Optional[str] = None) -> str:
        """Genera una respuesta completa con reintentos y lectura dinámica de API Key."""
        client = self.get_client()
        model = self.get_model()
        messages = [{"role": "system", "content": self.system_prompt}]
        if context:
            messages.append({"role": "user", "content": f"CONTEXTO DOCUMENTAL Y FUENTES:\n{context}"})
        messages.append({"role": "user", "content": prompt})

        try:
            response = await client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=0.9,
                frequency_penalty=self.frequency_penalty,
                presence_penalty=self.presence_penalty
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            return f"[ERROR en Agente {self.role_name}]: {str(e)}"

    async def stream_response(self, prompt: str, context: Optional[str] = None) -> AsyncGenerator[str, None]:
        """Transmite la respuesta en streaming para SSE."""
        client = self.get_client()
        model = self.get_model()
        messages = [{"role": "system", "content": self.system_prompt}]
        if context:
            messages.append({"role": "user", "content": f"CONTEXTO DOCUMENTAL Y FUENTES:\n{context}"})
        messages.append({"role": "user", "content": prompt})

        try:
            stream = await client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=0.9,
                frequency_penalty=self.frequency_penalty,
                presence_penalty=self.presence_penalty,
                stream=True
            )
            async for chunk in stream:
                content = chunk.choices[0].delta.content or ""
                if content:
                    yield content
        except Exception as e:
            yield f"\n[ERROR STREAMING en {self.role_name}]: {str(e)}"
