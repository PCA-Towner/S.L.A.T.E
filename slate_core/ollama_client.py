"""
Shared Ollama Client for SLATE
================================
Single canonical Ollama API client used by all SLATE modules.

Replaces 4 independent OllamaClient implementations that were in:
logger = logging.getLogger(__name__)

- slate/ml_orchestrator.py
- slate/slate_ai_orchestrator.py
- slate/slate_ai_scheduler.py
- slate/slate_workflow_hub.py

Usage:
    from slate_core.ollama_client import OllamaClient

    client = OllamaClient()
    if client.is_running():
        models = client.list_models()
        result = client.generate("Hello", model="slate-fast")
"""

import logging
import json
import urllib.request
from typing import Optional

OLLAMA_DEFAULT_URL = "http://127.0.0.1:11434"


class OllamaClient:
    """Unified Ollama API client for SLATE.

    Provides: health checks, model listing, running model queries,
    text generation, and chat completion.
    """

    def __init__(self, base_url: str = OLLAMA_DEFAULT_URL):
        self.base_url = base_url.rstrip("/")

    def _request(
        self, path: str, data: Optional[dict] = None, timeout: int = 120
    ) -> dict:
        """Make a request to the Ollama API."""
        url = f"{self.base_url}{path}"
        if data:
            body = json.dumps(data).encode("utf-8")
            req = urllib.request.Request(
                url, data=body, headers={"Content-Type": "application/json"}
            )
        else:
            req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def is_running(self) -> bool:
        """Check if Ollama is available."""
        try:
            self._request("/api/tags", timeout=3)
            return True
        except Exception:
            return False

    def list_models(self) -> list[str]:
        """List available model names."""
        try:
            data = self._request("/api/tags", timeout=5)
            return [m.get("name", "") for m in data.get("models", [])]
        except Exception:
            return []

    def list_models_full(self) -> list[dict]:
        """List available models with full metadata."""
        try:
            data = self._request("/api/tags", timeout=5)
            return data.get("models", [])
        except Exception:
            return []

    def running_models(self) -> list[dict]:
        """List currently loaded/running models."""
        try:
            data = self._request("/api/ps", timeout=5)
            return data.get("models", [])
        except Exception:
            return []

    def generate(
        self,
        prompt: str,
        model: str = "slate-fast",
        max_tokens: int = 2048,
        temperature: float = 0.7,
        stream: bool = False,
        system: str = "",
        keep_alive: str = "24h",
        num_ctx: int = 8192,
        timeout: int = 600,
    ) -> dict:
        """Generate text via Ollama API.

        Returns raw Ollama response dict with keys:
        - response: generated text
        - eval_count: tokens generated
        - total_duration: time in nanoseconds
        """
        if not prompt or not isinstance(prompt, str):
            return {"error": "prompt must be a non-empty string"}
        if not model or not isinstance(model, str):
            return {"error": "model must be a non-empty string"}
        payload: dict = {
            "model": model,
            "prompt": prompt,
            "stream": stream,
            "keep_alive": keep_alive,
            "options": {
                "num_predict": max_tokens,
                "temperature": temperature,
                "num_gpu": 999,
                "num_ctx": num_ctx,
            },
        }
        if system:
            payload["system"] = system
        try:
            return self._request("/api/generate", data=payload, timeout=timeout)
        except Exception as e:
            logger.exception("Unhandled error")
            return {"response": "", "error": "Internal server error"}

    def chat(
        self,
        messages: list[dict],
        model: str = "slate-fast",
        max_tokens: int = 2048,
        temperature: float = 0.7,
        stream: bool = False,
        timeout: int = 600,
    ) -> dict:
        """Chat completion via Ollama API."""
        try:
            return self._request(
                "/api/chat",
                data={
                    "model": model,
                    "messages": messages,
                    "stream": stream,
                    "options": {
                        "num_predict": max_tokens,
                        "temperature": temperature,
                        "num_gpu": 999,
                    },
                },
                timeout=timeout,
            )
        except Exception as e:
            logger.exception("Unhandled error")
            return {"message": {"content": ""}, "error": "Internal server error"}

    def embed(self, text: str, model: str = "nomic-embed-text") -> list[float]:
        """Generate embeddings for text."""
        try:
            result = self._request(
                "/api/embed",
                data={"model": model, "input": text, "keep_alive": "24h", "options": {"num_gpu": 999}},
                timeout=60,
            )
            embeddings = result.get("embeddings", [[]])
            return embeddings[0] if embeddings else []
        except Exception:
            return []

    def pull(self, model: str, timeout: int = 600) -> bool:
        """Pull/download a model."""
        try:
            self._request("/api/pull", data={"name": model, "stream": False}, timeout=timeout)
            return True
        except Exception:
            return False
