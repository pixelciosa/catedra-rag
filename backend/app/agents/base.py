import os
import time
from pathlib import Path
from dotenv import load_dotenv
from typing import List, Dict, Any, Optional, AsyncGenerator
from openai import AsyncOpenAI
import httpx
from app.config import settings, ROOT_DIR
from app.services import telemetry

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
        """Modelo configurado en .env (LLM_MODEL); config.py aporta el valor por defecto."""
        load_dotenv(ROOT_DIR / ".env", override=True)
        return os.getenv("LLM_MODEL") or settings.LLM_MODEL

    def _thinking_args(self) -> Dict[str, Any]:
        if settings.LLM_ENABLE_THINKING is None:
            return {}
        return {"extra_body": {"chat_template_kwargs": {"enable_thinking": settings.LLM_ENABLE_THINKING}}}

    async def generate_response(self, prompt: str, context: Optional[str] = None) -> str:
        """Genera una respuesta completa y registra tokens y latencia de la llamada."""
        client = self.get_client()
        model = self.get_model()
        messages = [{"role": "system", "content": self.system_prompt}]
        if context:
            messages.append({"role": "user", "content": f"CONTEXTO DOCUMENTAL Y FUENTES:\n{context}"})
        messages.append({"role": "user", "content": prompt})

        call: Dict[str, Any] = {"agent": self.role_name, "model": model, "ok": False}
        started = time.perf_counter()
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=0.9,
                frequency_penalty=self.frequency_penalty,
                presence_penalty=self.presence_penalty,
                **self._thinking_args()
            )
            usage = getattr(response, "usage", None)
            if usage:
                call["prompt_tokens"] = usage.prompt_tokens or 0
                call["completion_tokens"] = usage.completion_tokens or 0
                details = getattr(usage, "completion_tokens_details", None)
                call["reasoning_tokens"] = getattr(details, "reasoning_tokens", 0) or 0
            choice = response.choices[0]
            call["finish_reason"] = choice.finish_reason
            content = choice.message.content or ""
            if not content.strip():
                call["error"] = "respuesta vacía"
                return f"[ERROR en Agente {self.role_name}]: el modelo devolvió una respuesta vacía (finish_reason={choice.finish_reason})."
            call["ok"] = True
            return content
        except Exception as e:
            call["error"] = str(e)[:300]
            return f"[ERROR en Agente {self.role_name}]: {str(e)}"
        finally:
            call["latency_s"] = round(time.perf_counter() - started, 3)
            telemetry.record_call(call)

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
                stream=True,
                **self._thinking_args()
            )
            async for chunk in stream:
                content = chunk.choices[0].delta.content or ""
                if content:
                    yield content
        except Exception as e:
            yield f"\n[ERROR STREAMING en {self.role_name}]: {str(e)}"
