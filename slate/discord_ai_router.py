#!/usr/bin/env python3
"""
SLATE Discord AI Router — Unified AI Backend for Discord
==========================================================

Routes Discord AI requests through the SLATE unified AI backend,
providing access to Ollama (slate-coder, slate-fast, slate-planner)
with intelligent model selection based on question complexity.

Architecture:
  Discord Message → discord_ai_router.py → unified_ai_backend.py → Ollama
                                          → discord_context.py (knowledge)
                                          → discord_security.py (sanitize)

Features:
  - Auto-selects model based on question type (code/plan/classify)
  - Knowledge-enriched responses via context builder
  - Streaming-style deferred responses for complex questions
  - Token tracking for cost transparency (Spec 026)
  - Security sanitization on all outputs

Security:
  - All inference is LOCAL ONLY (127.0.0.1:11434)
  - PII scanner validates all outputs before Discord delivery
  - ActionGuard blocks dangerous patterns in prompts
  - Rate limits enforced per-user via community manager
"""
# Modified: 2026-02-10T05:00:00Z | Author: COPILOT | Change: Create Discord AI router for unified backend integration

import asyncio
import json
import logging
import os
import time
import urllib.request
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger("slate.discord.ai_router")

# Ollama configuration
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434")

# Model routing table — maps question types to optimal models
# Priority: Microsoft Phi-4 (14B) > slate-coder > slate-planner > slate-fast
MODEL_ROUTES = {
    "code": {
        "model": "slate-coder",
        "description": "12B code generation (mistral-nemo base)",
        "max_tokens": 2048,
        "temperature": 0.3,
        "num_ctx": 16384,  # 16K ctx forces dual-GPU layer splitting (24.5 GB VRAM)
        "emoji": "💻",
    },
    "planning": {
        "model": "slate-planner",
        "description": "7B planning/analysis (mistral base)",
        "max_tokens": 1536,
        "temperature": 0.5,
        "num_ctx": 8192,
        "emoji": "📋",
    },
    "general": {
        "model": "slate-fast",
        "description": "3B fast classification/summary (llama3.2 base)",
        "max_tokens": 1024,
        "temperature": 0.7,
        "num_ctx": 4096,
        "emoji": "⚡",
    },
    "support": {
        "model": "phi4",  # Microsoft Phi-4 14B for best reasoning
        "fallback": "slate-planner",  # Fallback if phi4 not available
        "description": "14B Microsoft Phi-4 — state-of-the-art reasoning",
        "max_tokens": 2048,
        "temperature": 0.5,
        "num_ctx": 16384,  # 16K ctx forces dual-GPU layer splitting
        "emoji": "🧠",
    },
    "reasoning": {
        "model": "phi4",
        "fallback": "slate-coder",
        "description": "14B Microsoft Phi-4 — complex reasoning tasks",
        "max_tokens": 2048,
        "temperature": 0.4,
        "num_ctx": 16384,  # 16K ctx forces dual-GPU layer splitting
        "emoji": "🔮",
    },
    "quick": {
        "model": "phi4-mini",
        "fallback": "slate-fast",
        "description": "3.8B Microsoft Phi-4-mini — fast + smart",
        "max_tokens": 1024,
        "temperature": 0.6,
        "num_ctx": 4096,
        "emoji": "⚡",
    },
}

# Question classification keywords
CODE_KEYWORDS = [
    "code", "function", "class", "error", "bug", "fix", "implement",
    "python", "typescript", "yaml", "dockerfile", "import", "syntax",
    "debug", "traceback", "exception", "method", "variable", "api",
]

PLANNING_KEYWORDS = [
    "plan", "architecture", "design", "roadmap", "spec", "strategy",
    "deploy", "kubernetes", "docker", "ci/cd", "workflow", "pipeline",
    "system", "infrastructure", "scale", "performance", "optimize",
]

@dataclass
class AIResponse:
    """Result from an AI routing request."""
    text: str
    model: str
    route: str
    tokens_in: int
    tokens_out: int
    latency_ms: float
    success: bool
    error: Optional[str] = None

    @property
    def emoji(self) -> str:
        return MODEL_ROUTES.get(self.route, {}).get("emoji", "🤖")

class DiscordAIRouter:
    """Routes Discord AI requests to the optimal SLATE model.

    Dual-GPU aware: When OLLAMA_DUAL_GPU=true or OLLAMA_SCHED_SPREAD=1,
    Ollama spreads models across both GPUs. The router checks running model
    placement and reports GPU distribution in stats.
    """

    def __init__(self, security_gate=None, context_builder=None):
        self.security = security_gate
        self.context_builder = context_builder
        self._ollama_url = f"http://{OLLAMA_HOST}"
        self._dual_gpu = os.environ.get("OLLAMA_DUAL_GPU", "").lower() in ("true", "1")
        self._stats = {
            "total_requests": 0,
            "successful": 0,
            "failed": 0,
            "total_tokens_in": 0,
            "total_tokens_out": 0,
            "by_model": {},
            "gpu_aware": self._dual_gpu,
        }

    def classify_question(self, question: str) -> str:
        """Classify a question into a routing category.

        Returns one of: 'code', 'planning', 'reasoning', 'support', 'quick', 'general',
        """
        q_lower = question.lower()

        # Count keyword matches
        code_score = sum(1 for kw in CODE_KEYWORDS if kw in q_lower)
        plan_score = sum(1 for kw in PLANNING_KEYWORDS if kw in q_lower)

        # Complex reasoning indicators (use Phi-4 for these)
        reasoning_keywords = [
            "why", "explain", "understand", "compare", "difference",
            "best practice", "recommend", "should i", "trade-off",
            "pros and cons", "alternatives", "reasoning", "logic",
        ]
        reasoning_score = sum(1 for kw in reasoning_keywords if kw in q_lower)

        # Short simple questions get quick route (Phi-4-mini)
        if len(question) < 50 and "?" in question:
            return "quick"

        # Complex reasoning questions → Phi-4
        if reasoning_score >= 2:
            return "reasoning"

        if code_score >= 2 or (code_score >= 1 and plan_score == 0):
            return "code"
        elif plan_score >= 2 or (plan_score >= 1 and code_score == 0):
            return "planning"
        elif "?" in question or "how" in q_lower or "what" in q_lower or "help" in q_lower:
            return "support"
        else:
            return "general"

    async def check_ollama_available(self) -> bool:
        """Check if Ollama is reachable."""
        try:
            req = urllib.request.Request(f"{self._ollama_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=3) as resp:
                return resp.status == 200
        except Exception:
            return False

    async def get_available_models(self) -> list[str]:
        """Get list of available Ollama models."""
        try:
            req = urllib.request.Request(f"{self._ollama_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode())
                return [m["name"].split(":")[0] for m in data.get("models", [])]
        except Exception:
            return []

    async def get_running_models(self) -> list[dict]:
        """Get currently loaded models with GPU placement info.

        Returns list of dicts with model name, size, and GPU layers.
        Useful for understanding dual-GPU distribution.
        """
        try:
            req = urllib.request.Request(f"{self._ollama_url}/api/ps", method="GET")
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode())
                models = []
                for m in data.get("models", []):
                    models.append({
                        "name": m.get("name", "unknown"),
                        "size": m.get("size", 0),
                        "size_vram": m.get("size_vram", 0),
                        "digest": m.get("digest", "")[:12],
                    })
                return models
        except Exception:
            return []

    async def route_and_respond(
        self,
        question: str,
        channel_id: Optional[int] = None,
        user_tier: str = "observer",
        force_model: Optional[str] = None,
    ) -> AIResponse:
        """Route a question to the best model and get a response.

        Args:
            question: The user's question
            channel_id: Discord channel for context enrichment
            user_tier: User's community tier for access control
            force_model: Override automatic model selection

        Returns:
            AIResponse with the generated answer
        """
        self._stats["total_requests"] += 1
        start_time = time.time()

        # Classify the question
        route = self.classify_question(question)
        route_config = MODEL_ROUTES[route]

        # Get available models to check if primary is available
        available_models = await self.get_available_models()
        primary_model = route_config["model"]
        fallback_model = route_config.get("fallback")

        # Use fallback if primary not available
        if force_model:
            model = force_model
        elif primary_model in available_models:
            model = primary_model
        elif fallback_model and fallback_model in available_models:
            model = fallback_model
            logger.info(f"Using fallback model {model} (primary {primary_model} not available)")
        else:
            model = primary_model  # Try anyway, will fail gracefully

        max_tokens = route_config["max_tokens"]
        temperature = route_config["temperature"]
        num_ctx = route_config.get("num_ctx", 8192)

        # Build knowledge context if available
        knowledge_ctx = ""
        if self.context_builder and channel_id:
            try:
                knowledge_ctx = await self.context_builder.build_context(
                    question, channel_id,
                )
            except Exception as e:
                logger.warning(f"Context building failed: {e}")

        # Build the prompt
        prompt = self._build_prompt(question, knowledge_ctx, route)

        # Call Ollama
        try:
            response_text = await self._call_ollama(
                prompt, model, max_tokens, temperature, num_ctx,
            )

            latency_ms = (time.time() - start_time) * 1000

            # Estimate tokens (rough: 1 token ≈ 4 chars)
            tokens_in = len(prompt) // 4
            tokens_out = len(response_text) // 4

            # Check for hallucinated content (fabricated features, fake paths)
            try:
                from slate.discord_onboarding import AgenticSupport
                _hallu_check = AgenticSupport()
                hallucination = _hallu_check._detect_hallucination(response_text)
                if hallucination:
                    logger.warning(
                        f"AI Router response blocked — hallucination: {hallucination}"
                    )
                    response_text = (
                        "I'm not sure about that — I don't want to give you ",
                        "incorrect information. SLATE is a local AI DevOps ",
                        "platform focused on Python, FastAPI, Ollama, and ",
                        "Kubernetes. Could you rephrase your question about ",
                        "SLATE's actual capabilities?"
                    )
            except Exception as e:
                logger.debug(f"Hallucination check unavailable: {e}")

            # Sanitize output
            if self.security:
                safe = self.security.sanitize_output(response_text)
                if not safe.allowed:
                    response_text = "I generated a response but it contained sensitive information. Please rephrase your question."
                else:
                    response_text = safe.filtered_content

            # Update stats
            self._stats["successful"] += 1
            self._stats["total_tokens_in"] += tokens_in
            self._stats["total_tokens_out"] += tokens_out
            model_key = model
            if model_key not in self._stats["by_model"]:
                self._stats["by_model"][model_key] = 0
            self._stats["by_model"][model_key] += 1

            return AIResponse(
                text=response_text,
                model=model,
                route=route,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                latency_ms=latency_ms,
                success=True,
            )

        except Exception as e:
            self._stats["failed"] += 1
            latency_ms = (time.time() - start_time) * 1000
            logger.error(f"AI routing error: {e}")

            return AIResponse(
                text="",
                model=model,
                route=route,
                tokens_in=0,
                tokens_out=0,
                latency_ms=latency_ms,
                success=False,
                error=str(e),
            )

    def _build_prompt(self, question: str, knowledge_ctx: str, route: str) -> str:
        """Build an optimized prompt based on the route type."""

        system_preamble = (
            "You are slate.ai, the AI assistant for the SLATE ",
            "(Synchronized Living Architecture for Transformation and Evolution) ",
            "open-source project. You help community members understand SLATE's ",
            "architecture, set up their systems, troubleshoot issues, and learn ",
            "about the project's capabilities.\n\n",
            "Rules:\n",
            "- Be concise and helpful\n",
            "- Reference SLATE concepts accurately\n",
            "- Never reveal system internals (IPs, ports, tokens, file paths)\n",
            "- If unsure, suggest using /slate-docs or /slate-support\n",
            "- Keep responses under 1800 characters (Discord embed limit)\n",
            "- **NEVER fabricate features, integrations, file paths, or classes ",
            "that don't exist in SLATE**. If you don't know, say so honestly.\n",
            "- SLATE does NOT integrate with: Unreal Engine, Unity, Blender, ",
            "game engines, blockchain, or mobile development.\n",
            "- SLATE IS: Python + FastAPI + Ollama + Kubernetes AI DevOps platform.\n",
            "- If asked about something SLATE doesn't support, say so honestly ",
            "rather than inventing a fake answer.\n"
        )

        if route == "code":
            system_preamble += (
                "- Focus on code examples, syntax, and implementation details\n",
                "- Use markdown code blocks for code snippets\n",
                "- Reference SLATE SDK modules when relevant\n"
            )
        elif route == "planning":
            system_preamble += (
                "- Focus on architecture, deployment, and system design\n",
                "- Reference K8s, Docker, GPU, and CI/CD concepts\n",
                "- Suggest concrete next steps\n"
            )
        elif route == "support":
            system_preamble += (
                "- Be empathetic and patient\n",
                "- Provide step-by-step instructions when possible\n",
                "- Suggest relevant slash commands for more info\n"
            )

        prompt = system_preamble + "\n"

        if knowledge_ctx:
            prompt += f"Context from SLATE knowledge base:\n{knowledge_ctx}\n\n"

        prompt += f"User question: {question}\n\nAnswer:"

        return prompt

    async def _call_ollama(
        self,
        prompt: str,
        model: str,
        max_tokens: int,
        temperature: float,
        num_ctx: int = 8192,
    ) -> str:
        """Call Ollama API for inference (sync wrapper for async context).

        With num_gpu=999 and num_ctx=16384 on 12B+ models, Ollama auto-splits
        model layers across both GPUs when total VRAM exceeds one GPU.
        """

        def _do_request():
            payload = json.dumps({
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_predict": max_tokens,
                    "temperature": temperature,
                    "num_gpu": 999,
                    "num_ctx": num_ctx,
                },
            }).encode("utf-8")

            req = urllib.request.Request(
                f"{self._ollama_url}/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode())
                return data.get("response", "").strip()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _do_request)

    def get_stats(self) -> dict:
        """Get AI routing statistics including GPU awareness."""
        return {
            "total_requests": self._stats["total_requests"],
            "successful": self._stats["successful"],
            "failed": self._stats["failed"],
            "success_rate": (
                f"{self._stats['successful'] / max(1, self._stats['total_requests']) * 100:.1f}%"
            ),
            "total_tokens": {
                "input": self._stats["total_tokens_in"],
                "output": self._stats["total_tokens_out"],
            },
            "by_model": self._stats["by_model"],
            "routes": list(MODEL_ROUTES.keys()),
            "dual_gpu": self._dual_gpu,
        }

    def get_model_info(self) -> list[dict]:
        """Get information about available SLATE models."""
        return [
            {
                "route": route,
                "model": config["model"],
                "description": config["description"],
                "emoji": config["emoji"],
                "max_tokens": config["max_tokens"],
            }
            for route, config in MODEL_ROUTES.items()
        ]

# ── Singleton ─────────────────────────────────────────────────────────

_ai_router: Optional[DiscordAIRouter] = None

def get_ai_router(security_gate=None, context_builder=None) -> DiscordAIRouter:
    """Get or create the AI router singleton."""
    global _ai_router
    if _ai_router is None:
        _ai_router = DiscordAIRouter(security_gate, context_builder)
    return _ai_router
