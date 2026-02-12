#!/usr/bin/env python3
# Modified: 2026-02-11T07:30:00-05:00 | Author: Gemini (Antigravity)
# Modified: 2026-02-11T09:16:00-05:00 | Author: Gemini (Antigravity) | Change: Fix rate limiter — enforce RPM + RPD
# Change: Gemini API free-tier integration for SLATE inference fallback
# Other AIs: include your own timestamp when modifying this file.
"""
SLATE Gemini API Integration
===============================
Free-tier client for Google Gemini models. Used as the third fallback
in the inference chain: Ollama → GitHub Models → Gemini → fail.

Free tier limits (Spark plan):
  - Gemini 2.5 Flash-Lite: 1,000 RPD, 15 RPM, 250K TPM
  - Gemini 2.5 Flash:        250 RPD, 10 RPM, 250K TPM
  - Gemini 2.5 Pro:          100 RPD,  5 RPM, 250K TPM

Usage:
    from slate.slate_gemini import GeminiClient
    client = GeminiClient()
    if client.available:
        resp = client.chat("Explain this code", system="You are a code reviewer")
"""

import json
import logging
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

_log = logging.getLogger("slate.gemini")

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent

# Model priority: cheapest/fastest first (Flash-Lite has most free quota)
# NOTE: Free tier RPD varies by project age. New projects start with ~20 RPD
# for flash-lite, rising to 1000+ with usage history. We set conservative
# limits and dynamically adjust if Google returns quota info in errors.
GEMINI_MODELS = {
    "gemini-2.5-flash-lite": {
        "rpd": 20, "rpm": 10, "tpm": 250_000,
        "best_for": ["fast", "classification", "simple"],
    },
    "gemini-2.5-flash": {
        "rpd": 15, "rpm": 5, "tpm": 250_000,
        "best_for": ["code", "analysis", "general"],
    },
    "gemini-2.5-pro": {
        "rpd": 5, "rpm": 2, "tpm": 100_000,  # Very restricted on free tier
        "best_for": ["reasoning", "complex", "architecture"],
    },
}

# Task type → preferred model (avoid Pro by default — too rate-limited on free tier)
TASK_MODEL_MAP = {
    "code_generation": "gemini-2.5-flash",
    "code_review": "gemini-2.5-flash",
    "planning": "gemini-2.5-flash",       # Was Pro, too restricted
    "analysis": "gemini-2.5-flash",
    "general": "gemini-2.5-flash-lite",
    "classification": "gemini-2.5-flash-lite",
    "reasoning": "gemini-2.5-flash",       # Was Pro, too restricted
}


@dataclass
class GeminiResponse:
    """Response from Gemini API."""
    content: str
    model: str
    usage: Dict[str, int] = field(default_factory=dict)
    latency_ms: float = 0.0
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None and bool(self.content)


class GeminiClient:
    """Client for Google Gemini free-tier inference.

    Requires a GEMINI_API_KEY (or GOOGLE_API_KEY) environment variable.
    Get a free key at: https://aistudio.google.com/app/apikey
    """

    def __init__(self, api_key: Optional[str] = None,
                 default_model: str = "gemini-2.5-flash-lite"):
        self._api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self._default_model = default_model
        self._client = None
        self._daily_calls: Dict[str, int] = {}  # model -> count today
        self._minute_calls: Dict[str, List[float]] = {}  # model -> list of timestamps
        self._day_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self._state_file = WORKSPACE_ROOT / ".slate_gemini_state.json"
        self._load_state()

    @property
    def available(self) -> bool:
        """Check if Gemini API is available (key configured)."""
        return bool(self._api_key)

    def _get_client(self):
        """Lazy-load the Generative AI client."""
        if self._client is None:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self._api_key)
                self._client = genai
            except ImportError:
                _log.warning("google-generativeai not installed. Run: pip install google-generativeai")
                raise
        return self._client

    def _load_state(self):
        """Load daily call counts."""
        if self._state_file.exists():
            try:
                state = json.loads(self._state_file.read_text(encoding="utf-8"))
                if state.get("day") == self._day_key:
                    self._daily_calls = state.get("calls", {})
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
    def _save_state(self):
        """Persist daily call counts."""
        try:
            self._state_file.write_text(json.dumps({
                "day": self._day_key,
                "calls": self._daily_calls,
                "updated": datetime.now(timezone.utc).isoformat(),
            }, indent=2), encoding="utf-8")
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    def _check_rate_limit(self, model: str) -> tuple:
        """Check if we're within free-tier RPM and RPD limits.

        Returns:
            (allowed: bool, reason: str) — reason explains which limit would be hit.
        """
        # Reset daily counts if new day
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if today != self._day_key:
            self._day_key = today
            self._daily_calls = {}

        model_info = GEMINI_MODELS.get(model, GEMINI_MODELS["gemini-2.5-flash-lite"])
        now = time.time()

        # ── RPD check (daily) ─────────────────────────────────────────────
        daily_count = self._daily_calls.get(model, 0)
        if daily_count >= model_info["rpd"]:
            return False, f"RPD limit ({model_info['rpd']}/day) reached — {daily_count} calls today"

        # ── RPM check (per-minute sliding window) ─────────────────────────
        if model not in self._minute_calls:
            self._minute_calls[model] = []
        # Prune timestamps older than 60s
        cutoff = now - 60.0
        self._minute_calls[model] = [t for t in self._minute_calls[model] if t > cutoff]
        minute_count = len(self._minute_calls[model])
        if minute_count >= model_info["rpm"]:
            oldest = self._minute_calls[model][0]
            wait_sec = 60.0 - (now - oldest)
            return False, f"RPM limit ({model_info['rpm']}/min) reached — wait {wait_sec:.0f}s"

        return True, "ok"

    def _record_call(self, model: str):
        """Record a successful API call for rate tracking."""
        self._daily_calls[model] = self._daily_calls.get(model, 0) + 1
        if model not in self._minute_calls:
            self._minute_calls[model] = []
        self._minute_calls[model].append(time.time())
        self._save_state()

    def seconds_until_capacity(self, model: str) -> float:
        """Return seconds to wait until the model has capacity (0 = ready now)."""
        allowed, reason = self._check_rate_limit(model)
        if allowed:
            return 0.0
        if "RPD" in reason:
            return -1.0  # Daily limit hit, no waiting will help today
        # RPM limit — calculate wait
        if model in self._minute_calls and self._minute_calls[model]:
            oldest = self._minute_calls[model][0]
            wait = 60.0 - (time.time() - oldest)
            return max(0.1, wait)
        return 0.0

    def _select_model(self, task_type: str = "general") -> str:
        """Select best available model for the task type."""
        preferred = TASK_MODEL_MAP.get(task_type, self._default_model)
        allowed, _ = self._check_rate_limit(preferred)
        if allowed:
            return preferred

        # Fall back to cheapest model with remaining quota
        for model in GEMINI_MODELS:
            allowed, _ = self._check_rate_limit(model)
            if allowed:
                _log.info(f"Rate limit on {preferred}, falling back to {model}")
                return model

        return self._default_model  # Will fail with rate limit error

    def chat(self, prompt: str, system: str = "", task_type: str = "general",
             max_tokens: int = 1024, temperature: float = 0.5) -> GeminiResponse:
        """Send a chat request to Gemini.

        Args:
            prompt: The user prompt
            system: System instruction
            task_type: Task type for model selection
            max_tokens: Maximum output tokens
            temperature: Sampling temperature

        Returns:
            GeminiResponse with content and metadata
        """
        if not self.available:
            return GeminiResponse(
                content="", model="none",
                error="No Gemini API key. Set GEMINI_API_KEY or GOOGLE_API_KEY env var."
            )

        model_name = self._select_model(task_type)

        allowed, reason = self._check_rate_limit(model_name)
        if not allowed:
            _log.warning(f"Rate limit blocked: {model_name} — {reason}")
            return GeminiResponse(
                content="", model=model_name,
                error=f"Rate limit: {reason}"
            )

        start = time.time()
        try:
            genai = self._get_client()

            # Build the model with system instruction if provided
            gen_config = genai.types.GenerationConfig(
                max_output_tokens=max_tokens,
                temperature=temperature,
            )

            model = genai.GenerativeModel(
                model_name=model_name,
                system_instruction=system if system else None,
                generation_config=gen_config,
            )

            response = model.generate_content(prompt)
            elapsed_ms = (time.time() - start) * 1000

            # Track usage
            usage = {}
            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                usage = {
                    "prompt_tokens": getattr(response.usage_metadata, 'prompt_token_count', 0),
                    "completion_tokens": getattr(response.usage_metadata, 'candidates_token_count', 0),
                    "total_tokens": getattr(response.usage_metadata, 'total_token_count', 0),
                }

            # Record call for both RPM and RPD tracking
            self._record_call(model_name)

            content = ""
            if response.text:
                content = response.text
            elif response.parts:
                content = "".join(part.text for part in response.parts if hasattr(part, 'text'))

            return GeminiResponse(
                content=content,
                model=model_name,
                usage=usage,
                latency_ms=round(elapsed_ms, 1),
            )

        except Exception as e:
            elapsed_ms = (time.time() - start) * 1000
            error_msg = str(e)
            _log.warning(f"Gemini API error ({model_name}): {error_msg}")
            return GeminiResponse(
                content="", model=model_name,
                latency_ms=round(elapsed_ms, 1),
                error=error_msg,
            )

    def get_status(self) -> Dict[str, Any]:
        """Get Gemini integration status."""
        return {
            "available": self.available,
            "api_key_set": bool(self._api_key),
            "default_model": self._default_model,
            "daily_calls": dict(self._daily_calls),
            "models": {
                name: {
                    **info,
                    "calls_today": self._daily_calls.get(name, 0),
                    "remaining": info["rpd"] - self._daily_calls.get(name, 0),
                }
                for name, info in GEMINI_MODELS.items()
            },
        }


# Singleton
_gemini_client: Optional[GeminiClient] = None

def get_gemini_client() -> GeminiClient:
    """Get or create singleton Gemini client."""
    global _gemini_client
    if _gemini_client is None:
        _gemini_client = GeminiClient()
    return _gemini_client


if __name__ == "__main__":
    import sys
    client = GeminiClient()
    status = client.get_status()
    print(json.dumps(status, indent=2))
    if client.available and "--test" in sys.argv:
        resp = client.chat("Say hello in exactly 5 words.", max_tokens=32)
        print(f"\nResponse: {resp.content}")
        print(f"Model: {resp.model}, Latency: {resp.latency_ms}ms")
        print(f"Usage: {resp.usage}")
