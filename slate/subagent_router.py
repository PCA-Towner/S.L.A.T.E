#!/usr/bin/env python3
"""SLATE Subagent Router — Dispatches tasks to local Ollama models with logging.
# Modified: 2026-02-11T06:10:00Z | Author: COPILOT | Change: Full SubagentRouter with Ollama dispatch, analytics logging, and training data capture

Routes tasks through the local SLATE model stack:
  slate-fast (3B)    → Classification, triage, summaries     ~300 tok/s
  slate-planner (7B) → Task decomposition, planning          ~150 tok/s
  slate-coder (12B)  → Code generation, review               ~100 tok/s

All dispatches are logged to data/subagent_dispatch_log.jsonl for training analytics.
"""

import logging
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
# Modified: 2026-02-11T09:00:00Z | Author: COPILOT | Change: Add concurrent.futures for parallel dispatch optimization


OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
WORKSPACE = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_PATH = WORKSPACE / "data" / "subagent_dispatch_log.jsonl"
BENCHMARK_PATH = WORKSPACE / "data" / "subagent_benchmarks.json"


@dataclass
class DispatchResult:
    """Result from a subagent dispatch."""
    model: str
    task_type: str
    prompt: str
    response: str
    tokens: int = 0
    elapsed_s: float = 0.0
    pure_tok_per_s: float = 0.0
    load_duration_s: float = 0.0
    prompt_eval_s: float = 0.0
    eval_duration_s: float = 0.0
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    caller: str = "copilot"


@dataclass
class ReductionResult:
    """Result from token-reduction middleware."""
    original: str
    compressed: str
    original_tokens: int
    compressed_tokens: int
    reduction_ratio: float  # compressed/original (lower = more compression)
    overhead_ms: float  # time spent on compression pass
    skipped: bool = False  # True if output was already short enough

    @property
    def tokens_saved(self) -> int:
        return self.original_tokens - self.compressed_tokens

    @property
    def savings_pct(self) -> float:
        if self.original_tokens == 0:
            return 0.0
        return round((1 - self.reduction_ratio) * 100, 1)


class SubagentRouter:
    """Routes tasks to specialized local Ollama subagents with full logging.

    Usage:
        router = SubagentRouter()
        category = router.classify("Fix the GPU manager endpoint")
        steps = router.plan("Add dual-GPU load balancing")
        code = router.generate("Write a health check function for Ollama")
        summary = router.summarize("Long text here...")
    """

    MODELS = {
        "classify": "slate-fast",
        "summarize": "slate-fast",
        "plan": "slate-planner",
        "code": "slate-coder",
        "review": "slate-coder",
    }

    # Modified: 2026-02-11T09:00:00Z | Author: COPILOT | Change: Add warm_models(), parallel chain, prompt compression
    # Modified: 2026-02-15T04:00:00Z | Author: COPILOT | Change: Auto-warm on first dispatch, classify cache, adaptive reduce thresholds
    def __init__(self, caller: str = "copilot", auto_warm: bool = True):
        self.caller = caller
        self._session_stats = {
            "dispatches": 0,
            "total_tokens": 0,
            "total_time_s": 0.0,
            "errors": 0,
        }
        self._warm_models_set: set[str] = set()
        self._auto_warm = auto_warm
        self._classify_cache: dict[str, str] = {}  # prompt_hash -> category
        self._reduce_stats = {"calls": 0, "skipped_net_loss": 0, "total_saved": 0}
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    def warm_models(self, models: list[str] | None = None) -> dict[str, float]:
        """Send keep-alive pings to pre-load models into GPU VRAM.
        
        Eliminates cold-start latency (~1-2s) on first dispatch.
        Returns dict of model -> load_time_s.
        """
        targets = models or list(set(self.MODELS.values()))
        times = {}
        for m in targets:
            if m in self._warm_models_set:
                times[m] = 0.0
                continue
            try:
                payload = json.dumps({
                    "model": m,
                    "prompt": "hi",
                    "stream": False,
                    "options": {"num_predict": 1}
                }).encode("utf-8")
                req = urllib.request.Request(
                    OLLAMA_URL, data=payload,
                    headers={"Content-Type": "application/json"}
                )
                start = time.perf_counter()
                urllib.request.urlopen(req, timeout=30)
                elapsed = time.perf_counter() - start
                times[m] = round(elapsed, 3)
                self._warm_models_set.add(m)
            except Exception:
                times[m] = -1.0
        return times

    def _dispatch(self, model: str, prompt: str, max_tokens: int = 300,
                  temperature: float = 0.2, task_type: str = "generic") -> DispatchResult:
        """Core dispatch to Ollama with timing and logging.
        
        Auto-warms the target model on first call to eliminate cold-start
        latency. Data shows classify cold-starts waste 25.46x (69s load
        for 2.7s generation). Auto-warm eliminates this.
        """
        # Modified: 2026-02-15T04:00:00Z | Author: COPILOT | Change: Auto-warm model on first dispatch to eliminate cold-start waste
        if self._auto_warm and model not in self._warm_models_set:
            self.warm_models([model])

        payload = json.dumps({
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"num_predict": max_tokens, "temperature": temperature}
        }).encode("utf-8")

        req = urllib.request.Request(
            OLLAMA_URL,
            data=payload,
            headers={"Content-Type": "application/json"}
        )

        start = time.perf_counter()
        try:
            resp = urllib.request.urlopen(req, timeout=120)
            raw = json.loads(resp.read().decode("utf-8"))
        except Exception:
            # Modified: 2026-02-14T02:15:00Z | Author: COPILOT | Change: Sanitize stack trace in error response
            result = DispatchResult(
                model=model, task_type=task_type, prompt=prompt[:500],
                response="", error="Internal server error", elapsed_s=time.perf_counter() - start,
                caller=self.caller
            )
            self._log(result)
            self._session_stats["errors"] += 1
            return result

        elapsed = time.perf_counter() - start
        eval_count = raw.get("eval_count", 0)
        eval_dur = raw.get("eval_duration", 0) / 1e9
        load_dur = raw.get("load_duration", 0) / 1e9
        prompt_eval = raw.get("prompt_eval_duration", 0) / 1e9

        result = DispatchResult(
            model=model,
            task_type=task_type,
            prompt=prompt[:500],
            response=raw.get("response", "").strip(),
            tokens=eval_count,
            elapsed_s=round(elapsed, 3),
            pure_tok_per_s=round(eval_count / eval_dur, 1) if eval_dur > 0 else 0,
            load_duration_s=round(load_dur, 3),
            prompt_eval_s=round(prompt_eval, 3),
            eval_duration_s=round(eval_dur, 3),
            caller=self.caller,
        )

        self._log(result)
        self._session_stats["dispatches"] += 1
        self._session_stats["total_tokens"] += eval_count
        self._session_stats["total_time_s"] += elapsed

        return result

    def _log(self, result: DispatchResult):
        """Append dispatch result to JSONL log for training analytics."""
        # Modified: 2026-02-11T06:04:00Z | Author: COPILOT | Change: Add quality validation to reject function-name mismatches and silent bug fixes from training data
        try:
            # Validate quality before logging
            if not self._validate_training_quality(result):
                return  # Skip low-quality pairs
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(asdict(result)) + "\n")
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    def _validate_training_quality(self, result: DispatchResult) -> bool:
        """Reject training pairs with known quality issues.

        # Modified: 2026-02-11T06:04:00Z | Author: COPILOT | Change: Prevent function-name mismatches and silent bug fixes from entering training data
        Returns True if pair is usable, False if it should be skipped.
        """
        import re as _re

        # Check 1: Function-name mismatch in code tasks
        if result.task_type == "code":
            match = _re.search(r'called\s+(\w+)', result.prompt)
            if match:
                expected_func = match.group(1)
                if f"def {expected_func}" not in result.response:
                    return False  # Response defines wrong function

        # Check 2: Review says "no bugs" but silently modifies code
        if result.task_type == "review":
            no_bugs_phrases = ["no bugs", "no issues found", "no security issues found"]
            if any(p in result.response.lower() for p in no_bugs_phrases):
                if "```" in result.response and "```" in result.prompt:
                    return False  # Likely silently fixed the code

        return True

    # ── Public API ─────────────────────────────────────────────

    # Modified: 2026-02-11T07:45:00Z | Author: COPILOT | Change: Fix classify with few-shot examples and fuzzy matching
    CLASSIFY_ALIASES = {
        "code": "code", "implement": "code", "build": "code", "create": "code",
        "add": "code", "write": "code", "develop": "code", "generate": "code",
        "test": "test", "validate": "test", "verify": "test", "check": "test",
        "plan": "plan", "analyze": "plan", "design": "plan", "research": "plan",
        "docs": "docs", "document": "docs", "documentation": "docs", "describe": "docs",
        "fix": "fix", "repair": "fix", "debug": "fix", "patch": "fix", "resolve": "fix",
        "bug": "fix", "broken": "fix", "error": "fix", "issue": "fix",
        "deploy": "deploy", "release": "deploy", "ship": "deploy", "publish": "deploy",
    }

    def classify(self, task_description: str) -> str:
        """Classify a task into: code/test/plan/docs/fix/deploy using slate-fast.
        
        Uses a session cache to skip redundant classify calls — data shows
        335 classify calls averaging 2 tokens each but with 0.25s cold-start
        overhead. Cache hit eliminates the network round-trip entirely.
        """
        # Modified: 2026-02-15T04:00:00Z | Author: COPILOT | Change: Add classify cache to eliminate redundant dispatches
        # 1. Check alias map first (zero-cost keyword match)
        task_lower = task_description.lower()
        for word in task_lower.replace(",", " ").replace(".", " ").split():
            word = word.strip("*`\"'")
            if word in self.CLASSIFY_ALIASES:
                return self.CLASSIFY_ALIASES[word]

        # 2. Check session cache (hash-based dedup)
        import hashlib
        cache_key = hashlib.md5(task_description.encode()).hexdigest()[:12]
        if cache_key in self._classify_cache:
            return self._classify_cache[cache_key]

        # 3. Dispatch to slate-fast only if no local match
        prompt = (
            "Classify the task below into exactly ONE category.\n",
            "Categories: code, test, plan, docs, fix, deploy\n\n",
            "Examples:\n",
            "Task: Write a health check endpoint -> code\n",
            "Task: Add unit tests for the router -> test\n",
            "Task: Design the authentication flow -> plan\n",
            "Task: Update the API reference docs -> docs\n",
            "Task: Fix the 403 error in the rate limiter -> fix\n",
            "Task: Deploy the dashboard to production -> deploy\n",
            "Task: Add retry logic when errors occur -> fix\n",
            "Task: Implement a new caching layer -> code\n\n"
            f"Task: {task_description}\n",
            "Category:"
        )
        result = self._dispatch("slate-fast", prompt, max_tokens=5, temperature=0.05,
                                task_type="classify")
        # Extract and normalize — try each word against alias map
        raw = result.response.strip().lower()
        for word in raw.replace(",", " ").replace(".", " ").split():
            word = word.strip("*`\"'")
            if word in self.CLASSIFY_ALIASES:
                self._classify_cache[cache_key] = self.CLASSIFY_ALIASES[word]
                return self.CLASSIFY_ALIASES[word]
        # Fallback: check if any alias keyword appears in the response
        for alias, category in self.CLASSIFY_ALIASES.items():
            if alias in raw:
                self._classify_cache[cache_key] = category
                return category
        self._classify_cache[cache_key] = "code"
        return "code"

    def plan(self, task_description: str, num_steps: int = 5) -> list[str]:
        """Break a task into implementation steps using slate-planner."""
        prompt = (
            f"Break this task into {num_steps} specific implementation steps. "
            f"For each step, write a single clear sentence. Number them 1-{num_steps}.\n\n"
            f"Task: {task_description}"
        )
        result = self._dispatch("slate-planner", prompt, max_tokens=300, temperature=0.3,
                                task_type="plan")
        # Parse numbered steps
        steps = []
        for line in result.response.split("\n"):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith("-")):
                # Strip numbering
                clean = line.lstrip("0123456789.-) ").strip()
                if clean:
                    steps.append(clean)
        return steps if steps else [result.response]

    def generate(self, code_prompt: str, max_tokens: int = 500) -> str:
        """Generate code using slate-coder."""
        result = self._dispatch("slate-coder", code_prompt, max_tokens=max_tokens,
                                temperature=0.2, task_type="code")
        return result.response

    def review(self, code: str, context: str = "") -> str:
        """Review code using slate-coder."""
        # Modified: 2026-02-11T07:45:00Z | Author: COPILOT | Change: Explicit instruction to LIST bugs, not silently fix them (Fix #10)
        prompt = (
            f"Review this code for bugs, security issues, and improvements. "
            f"LIST each issue found with its line/location and severity. "
            f"Do NOT rewrite the code — only describe the issues. "
            f"If no issues are found, say 'No issues found' and explain why the code is correct.\n\n"
            f"Context: {context}\n\n"
            f"Code:\n{code[:2000]}"
        )
        result = self._dispatch("slate-coder", prompt, max_tokens=400, temperature=0.3,
                                task_type="review")
        return result.response

    def summarize(self, text: str, max_sentences: int = 2) -> str:
        """Summarize text using slate-fast."""
        prompt = (
            f"Summarize the following in {max_sentences} sentences. "
            f"Be concise and factual.\n\n{text[:3000]}"
        )
        result = self._dispatch("slate-fast", prompt, max_tokens=100, temperature=0.3,
                                task_type="summarize")
        return result.response

    def chain(self, task_description: str, parallel: bool = True) -> dict:
        """Full chain: classify + plan (parallel) → generate.
        
        When parallel=True, classify and plan run concurrently since
        plan does not depend on the classification result. This cuts
        ~1-2s off chain latency.
        """
        # Modified: 2026-02-11T09:00:00Z | Author: COPILOT | Change: Parallel classify+plan dispatch
        if parallel:
            with ThreadPoolExecutor(max_workers=2) as pool:
                fut_classify = pool.submit(self.classify, task_description)
                fut_plan = pool.submit(self.plan, task_description)
                category = fut_classify.result(timeout=30)
                steps = fut_plan.result(timeout=60)
        else:
            category = self.classify(task_description)
            steps = self.plan(task_description)

        results = {
            "task": task_description,
            "category": category,
            "steps": steps,
            "code": None,
        }

        # If coding task, generate code for step 1
        if category in ("code", "fix"):
            code_prompt = f"Implement this: {steps[0] if steps else task_description}"
            results["code"] = self.generate(code_prompt)

        return results

    def batch_classify(self, tasks: list[str]) -> list[str]:
        """Classify multiple tasks in parallel.
        
        Up to 4 concurrent classifications — uses both GPUs.
        """
        # Modified: 2026-02-11T09:00:00Z | Author: COPILOT | Change: Batch classify for pipeline optimization
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(self.classify, t): i for i, t in enumerate(tasks)}
            results = [""] * len(tasks)
            for fut in as_completed(futures):
                idx = futures[fut]
                try:
                    results[idx] = fut.result(timeout=30)
                except Exception:
                    results[idx] = "code"  # safe fallback
        return results

    # ── Token Reduction Middleware ────────────────────────────────

    def reduce(self, verbose_output: str, task_type: str = "generic",
               max_sentences: int = 3) -> "ReductionResult":
        """Compress verbose GPU output using slate-fast before returning to Claude.

        This is the core token-reduction middleware. Takes long output from
        slate-coder (12B) and compresses it through slate-fast (3B) which
        is ~3x faster and produces Claude-ready compressed summaries.

        Adaptive threshold: Data shows reduce() has 6.11x waste ratio
        (42s load for 6.9s generation over 17 calls). We skip reduction
        when the overhead would exceed the token savings — specifically
        when the output is under 100 tokens (compression overhead ~3s
        vs ~0.5s time saved from fewer Claude input tokens).

        Returns ReductionResult with original/compressed token counts and ratio.
        """
        # Modified: 2026-02-15T04:00:00Z | Author: COPILOT | Change: Adaptive reduce threshold based on empirical data — skip when overhead > savings
        original_tokens = len(verbose_output.split())

        # Skip reduction for already-short outputs (raised from 50 to 100
        # based on data showing reduce cold-start waste at 6.11x for small outputs)
        if original_tokens <= 100:
            self._reduce_stats["calls"] += 1
            self._reduce_stats["skipped_net_loss"] += 1
            return ReductionResult(
                original=verbose_output,
                compressed=verbose_output,
                original_tokens=original_tokens,
                compressed_tokens=original_tokens,
                reduction_ratio=1.0,
                overhead_ms=0.0,
                skipped=True,
            )

        reduction_prompts = {
            "review": (
                "Extract ONLY actionable findings from this code review. ",
                "For each finding: one line with severity (HIGH/MED/LOW), ",
                "the issue, and the fix. Skip praise and filler.\n\n"
            ),
            "plan": (
                "Compress this plan into a numbered list of concrete actions. ",
                "One line per step. Remove all explanation and justification.\n\n"
            ),
            "code": (
                "Extract ONLY the code from this output. Remove all explanation, ",
                "comments about what the code does, and preamble. Return raw code only.\n\n"
            ),
            "summarize": (
                f"Re-summarize this in {max_sentences} sentences max. ",
                "Remove all filler words and hedging.\n\n"
            ),
            "generic": (
                f"Compress this to {max_sentences} sentences. Keep only facts, ",
                "findings, and actionable items. Remove all filler.\n\n"
            ),
        }

        prompt_prefix = reduction_prompts.get(task_type, reduction_prompts["generic"])
        prompt = prompt_prefix + verbose_output[:3000]

        start = time.perf_counter()
        result = self._dispatch(
            "slate-fast", prompt,
            max_tokens=150, temperature=0.1,
            task_type="reduce"
        )
        overhead_ms = (time.perf_counter() - start) * 1000

        compressed = result.response if result.response else verbose_output
        compressed_tokens = len(compressed.split())

        return ReductionResult(
            original=verbose_output,
            compressed=compressed,
            original_tokens=original_tokens,
            compressed_tokens=compressed_tokens,
            reduction_ratio=round(compressed_tokens / original_tokens, 3) if original_tokens > 0 else 1.0,
            overhead_ms=round(overhead_ms, 1),
            skipped=False,
        )

    def dispatch_reduced(self, task_type: str, prompt: str,
                         max_tokens: int = 500) -> tuple["DispatchResult", "ReductionResult | None"]:
        """Dispatch to the best model for task_type, then compress via reduce().

        Returns (original_result, reduction_result). If the output is short
        enough, reduction_result.skipped will be True.

        Use this instead of generate/review/plan when you want Claude to
        receive compressed output.
        """
        model_map = {
            "code": ("slate-coder", 500),
            "review": ("slate-coder", 400),
            "plan": ("slate-planner", 300),
            "summarize": ("slate-fast", 100),
            "classify": ("slate-fast", 5),
        }
        model, default_max = model_map.get(task_type, ("slate-coder", 300))
        max_tok = max_tokens if max_tokens != 500 else default_max

        result = self._dispatch(model, prompt, max_tokens=max_tok,
                                temperature=0.2, task_type=task_type)

        if result.error:
            return result, None

        reduction = self.reduce(result.response, task_type=task_type)
        return result, reduction

    def session_stats(self) -> dict:
        """Return session statistics including reduce optimization data."""
        stats = dict(self._session_stats)
        if stats["total_time_s"] > 0:
            stats["avg_tok_per_s"] = round(
                stats["total_tokens"] / stats["total_time_s"], 1
            )
        else:
            stats["avg_tok_per_s"] = 0
        stats["cost_usd"] = 0.00
        stats["classify_cache_hits"] = len(self._classify_cache)
        stats["reduce_skipped_net_loss"] = self._reduce_stats["skipped_net_loss"]
        stats["auto_warm"] = self._auto_warm
        return stats

    # Modified: 2026-02-11T07:45:00Z | Author: COPILOT | Change: Task-type-aware training pair quality assessment
    @staticmethod
    def _is_usable_pair(entry: dict) -> bool:
        """Check if a dispatch log entry is a usable training pair.
        
        Task-type-aware: classification responses are 1-2 words (valid),
        code/plan responses need 20+ chars.
        """
        if entry.get("error"):
            return False
        resp = entry.get("response", "").strip()
        prompt = entry.get("prompt", "").strip()
        task_type = entry.get("task_type", "generic")
        
        if not prompt or not resp:
            return False
        
        # Classification: 1-word answer is valid if it's a real category
        if task_type == "classify":
            valid_categories = {"code", "test", "plan", "docs", "fix", "deploy"}
            words = resp.lower().replace(",", " ").replace(".", " ").split()
            return any(w.strip("*`\"'") in valid_categories for w in words)
        
        # Summarize: needs at least 10 chars
        if task_type == "summarize":
            return len(resp) >= 10
        
        # Code/plan/review: needs substantial output
        return len(resp) >= 20 and len(prompt) >= 10

    @staticmethod
    def get_log_stats() -> dict:
        """Analyze the dispatch log for training insights."""
        if not LOG_PATH.exists():
            return {"total_dispatches": 0}

        entries = []
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass

        if not entries:
            return {"total_dispatches": 0}

        by_model: dict[str, dict[str, Any]] = {}
        by_type: dict[str, int] = {}
        total_tokens = 0
        total_time = 0.0
        errors = 0
        usable_pairs = 0

        for e in entries:
            model = e.get("model", "unknown")
            task_type = e.get("task_type", "unknown")

            by_model.setdefault(model, {"count": 0, "tokens": 0, "time_s": 0.0})
            by_model[model]["count"] += 1
            by_model[model]["tokens"] += e.get("tokens", 0)
            by_model[model]["time_s"] += e.get("elapsed_s", 0)

            by_type.setdefault(task_type, 0)
            by_type[task_type] += 1

            total_tokens += e.get("tokens", 0)
            total_time += e.get("elapsed_s", 0)
            if e.get("error"):
                errors += 1
            if SubagentRouter._is_usable_pair(e):
                usable_pairs += 1

        return {
            "total_dispatches": len(entries),
            "total_tokens": total_tokens,
            "total_time_s": round(total_time, 2),
            "avg_tok_per_s": round(total_tokens / total_time, 1) if total_time > 0 else 0,
            "errors": errors,
            "usable_training_pairs": usable_pairs,
            "usable_ratio": round(usable_pairs / len(entries), 2) if entries else 0,
            "by_model": by_model,
            "by_type": by_type,
            "cost_usd": 0.00,
        }


# ── CLI Interface ──────────────────────────────────────────────

def main():
    import sys

    router = SubagentRouter(caller="cli")

    if len(sys.argv) < 2:
        print("Usage: subagent_router.py <command> [args...]")
        print("Commands: classify, plan, generate, review, summarize, chain, stats")
        sys.exit(1)

    cmd = sys.argv[1]
    args = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else ""

    if cmd == "classify":
        category = router.classify(args or "Add unit tests for the router")
        print(f"Category: {category}")

    elif cmd == "plan":
        steps = router.plan(args or "Implement subagent dispatch")
        print("Steps:")
        for i, s in enumerate(steps, 1):
            print(f"  {i}. {s}")

    elif cmd == "generate":
        code = router.generate(args or "Write a Python health check function")
        print(code)

    elif cmd == "review":
        code = sys.stdin.read() if not sys.stdin.isatty() else "def foo(): pass"
        review = router.review(code, context=args)
        print(review)

    elif cmd == "summarize":
        text = sys.stdin.read() if not sys.stdin.isatty() else args
        summary = router.summarize(text)
        print(summary)

    elif cmd == "chain":
        result = router.chain(args or "Add error handling to GPU manager")
        print(json.dumps(result, indent=2))

    elif cmd == "stats":
        stats = SubagentRouter.get_log_stats()
        print(json.dumps(stats, indent=2))

    elif cmd == "reduce":
        text = sys.stdin.read() if not sys.stdin.isatty() else args
        reduction = router.reduce(text, task_type="generic")
        print(f"Original: {reduction.original_tokens} tokens")
        print(f"Compressed: {reduction.compressed_tokens} tokens")
        print(f"Savings: {reduction.savings_pct}% ({reduction.tokens_saved} tokens saved)")
        print(f"Overhead: {reduction.overhead_ms:.0f}ms")
        print(f"\n{reduction.compressed}")

    elif cmd == "benchmark-reduce":
        print("=== Token Reduction Benchmark ===\n")
        # Generate verbose output, then compress it
        test_tasks = [
            ("review", "Review this function:\ndef calculate(data):\n    total = 0\n    for item in data:\n        if item > 0:\n            total += item * 2\n        else:\n            total -= abs(item)\n    return total"),
            ("plan", "Design a caching layer for the SLATE dashboard API"),
            ("code", "Write a Python function that monitors GPU memory usage"),
        ]
        total_saved = 0
        total_original = 0
        for task_type, prompt in test_tasks:
            print(f"--- {task_type.upper()} ---")
            result, reduction = router.dispatch_reduced(task_type, prompt)
            if reduction and not reduction.skipped:
                print(f"  Original:   {reduction.original_tokens} tokens")
                print(f"  Compressed: {reduction.compressed_tokens} tokens")
                print(f"  Savings:    {reduction.savings_pct}% ({reduction.tokens_saved} saved)")
                print(f"  Overhead:   {reduction.overhead_ms:.0f}ms")
                total_saved += reduction.tokens_saved
                total_original += reduction.original_tokens
            elif reduction and reduction.skipped:
                print(f"  Skipped (output already short: {reduction.original_tokens} tokens)")
                total_original += reduction.original_tokens
            else:
                print(f"  Error: {result.error}")
            print()

        if total_original > 0:
            print(f"=== TOTAL: {total_saved}/{total_original} tokens saved "
                  f"({round(total_saved/total_original*100, 1)}%) ===")

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)

    # Print session stats
    s = router.session_stats()
    if s["dispatches"] > 0:
        print(f"\n--- Session: {s['dispatches']} dispatches, "
              f"{s['total_tokens']} tokens, {s['total_time_s']:.1f}s, "
              f"{s['avg_tok_per_s']:.0f} tok/s avg, $0.00 ---")


if __name__ == "__main__":
    main()
