# Modified: 2026-02-10T12:30:00Z | Author: COPILOT | Change: Create one-shot detector for SLATE task execution optimization
"""
SLATE One-Shot Detector

Analyzes tasks to determine if they can be completed in a single pass (one-shot)
versus requiring multi-step iteration. One-shot tasks bypass the full
DIAGNOSE → ACT → VERIFY loop and execute directly, saving time and tokens.

Architecture:
  Task → OneShotDetector.classify() → OneShotResult
    ├─ ONE_SHOT    → Execute immediately, verify once
    ├─ FEW_SHOT    → Execute with 1-2 verification checkpoints
    └─ MULTI_STEP  → Full autonomous loop (discover → classify → execute → verify)

Integration Points:
  - slate_unified_autonomous.py  → execute_task() pre-check
  - P002-EXECUTE protocol        → DIAGNOSE step optimization
  - copilot-instructions.md      → Agent session behavior
  - @slate participant tools     → slate_executeWork one-shot mode
"""

import json
import re
import os
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


class ShotType(Enum):
    """Task execution complexity classification."""
    ONE_SHOT = "one_shot"       # Single pass — no iteration needed
    FEW_SHOT = "few_shot"       # 1-2 verification checkpoints
    MULTI_STEP = "multi_step"   # Full loop — multi-stage pipeline


@dataclass
class OneShotResult:
    """Result of one-shot detection analysis."""
    shot_type: ShotType
    confidence: float           # 0.0-1.0
    reason: str                 # Human-readable explanation
    estimated_steps: int        # Predicted number of execution steps
    can_parallelize: bool       # Whether sub-tasks can run in parallel
    skip_diagnose: bool         # Whether DIAGNOSE phase can be skipped
    skip_verify: bool           # Whether VERIFY phase can be skipped
    recommended_timeout: int    # Seconds — shorter for one-shot
    tags: list = field(default_factory=list)


# ─── Pattern Definitions ─────────────────────────────────────────────────────

# Tasks that are ALWAYS one-shot (single command, no iteration)
ONE_SHOT_PATTERNS = [
    # Status checks — read-only, instant
    (r'\b(status|health|check|info|version|show|list|get|display|print)\b', 0.95),
    # Configuration reads
    (r'\b(config|setting|env|environment)\s+(check|show|get|read|list)\b', 0.95),
    # Simple queries
    (r'\b(count|total|summary|overview)\b', 0.90),
    # Runner/service status
    (r'\brunner\s+(status|check|detect)\b', 0.95),
    (r'\b(service|pod|container)\s+status\b', 0.95),
    # Model status (no loading)
    (r'\bmodel\s+(status|list|check)\b', 0.90),
    # Quick benchmarks (pre-canned)
    (r'\bbenchmark\s+(quick|fast|status)\b', 0.85),
    # Git info (no mutations)
    (r'\bgit\s+(status|log|diff|branch)\b', 0.95),
    # Workflow status
    (r'\b(workflow|task)\s+(status|list|count|queue)\b', 0.95),
    # GPU info
    (r'\bgpu\s+(status|info|check|detect)\b', 0.90),
    # Cleanup (single-pass archive)
    (r'\b(cleanup|clean|archive)\s+(stale|old|deprecated)\b', 0.85),
    # Single file operations
    (r'\b(read|cat|view|show)\s+\S+\.(py|yml|yaml|json|md|toml)\b', 0.90),
    # Kill/stop operations
    (r'\b(stop|kill|terminate|cancel)\s+(runner|service|task|process)\b', 0.90),
    # Dispatch (fire-and-forget)
    (r'\bdispatch\s+(ci|cd|workflow|agentic)\b', 0.85),
]

# Tasks that are ALWAYS multi-step (require iteration, verification, multi-file)
MULTI_STEP_PATTERNS = [
    # Code implementation
    (r'\b(implement|build|create|develop|scaffold)\s.{10,}', 0.90),
    # Refactoring across files
    (r'\b(refactor|restructure|reorganize|migrate)\b', 0.90),
    # Full test runs with fixes
    (r'\b(fix|resolve)\s+.*\b(test|failure|error|bug)\b', 0.85),
    # Multi-file edits
    (r'\b(update|modify|change)\s+(all|every|each|multiple)\b', 0.90),
    # CI/CD pipeline (build → test → deploy → verify)
    (r'\b(deploy|release|publish)\s+.*\b(k8s|kubernetes|docker|production)\b', 0.90),
    # Complex analysis with recommendations
    (r'\b(analyze|audit|investigate)\s+.*\b(and|then)\s+(fix|implement|update)\b', 0.85),
    # Training/indexing (long-running)
    (r'\b(train|retrain|fine-tune|index|reindex|embed)\b', 0.85),
    # Full autonomous loop
    (r'\bautonomous\s+(loop|run|execute)\b', 0.95),
    # Spec creation + implementation
    (r'\bspec\s+.*\b(implement|build|create)\b', 0.90),
    # Multi-step instructions
    (r'\b(first|then|after|next|finally)\b.*\b(first|then|after|next|finally)\b', 0.85),
]

# Agent-based heuristics: some agents are inherently one-shot vs multi-step
AGENT_SHOT_MAP = {
    "GAMMA": ShotType.ONE_SHOT,      # Analysis/planning — usually read-only
    "COPILOT_CHAT": ShotType.ONE_SHOT,  # Interactive diagnostics
    "ALPHA": ShotType.FEW_SHOT,      # Coding — write + verify
    "BETA": ShotType.FEW_SHOT,       # Testing — run + check
    "DELTA": ShotType.FEW_SHOT,      # Integration — connect + verify
    "COPILOT": ShotType.MULTI_STEP,  # Full orchestration
    "ANTIGRAVITY": ShotType.MULTI_STEP,  # Complex architecture
}

# Task sources that hint at one-shot execution
ONE_SHOT_SOURCES = {
    "status_check", "health_check", "manual_status",
    "scheduled_prompt", "kanban_status",
}


class OneShotDetector:
    """Detects whether a task can be completed in one shot.
    
    The detector uses a 3-tier classification cascade:
    1. Pattern matching on title/description (fast, high confidence)
    2. Agent-based heuristics (medium confidence)
    3. Structural analysis of task metadata (lower confidence, fallback)
    
    One-shot tasks skip unnecessary DIAGNOSE/VERIFY phases in P002-EXECUTE,
    reducing execution time and token consumption.
    """

    def __init__(self):
        self._compiled_one_shot = [
            (re.compile(p, re.IGNORECASE), conf) for p, conf in ONE_SHOT_PATTERNS
        ]
        self._compiled_multi_step = [
            (re.compile(p, re.IGNORECASE), conf) for p, conf in MULTI_STEP_PATTERNS
        ]
        self._history: list[dict] = []

    def classify(self, task: dict) -> OneShotResult:
        """Classify a task's execution complexity.
        
        Args:
            task: Task dict with at least 'title'. Optional: 'description',
                  'assigned_to', 'source', 'priority', 'tags', 'files'.
        
        Returns:
            OneShotResult with classification and execution recommendations.
        """
        title = task.get("title", "").strip()
        description = task.get("description", "").strip()
        agent = task.get("assigned_to", "").upper()
        source = task.get("source", "")
        priority = task.get("priority", "medium")
        tags = task.get("tags", [])
        files = task.get("files", [])
        text = f"{title} {description}".lower()

        # ── Tier 1: Pattern matching ──────────────────────────────────────

        # Check one-shot patterns
        one_shot_score = 0.0
        one_shot_reason = ""
        for pattern, confidence in self._compiled_one_shot:
            if pattern.search(text):
                if confidence > one_shot_score:
                    one_shot_score = confidence
                    one_shot_reason = f"Matched one-shot pattern: {pattern.pattern}"

        # Check multi-step patterns
        multi_step_score = 0.0
        multi_step_reason = ""
        for pattern, confidence in self._compiled_multi_step:
            if pattern.search(text):
                if confidence > multi_step_score:
                    multi_step_score = confidence
                    multi_step_reason = f"Matched multi-step pattern: {pattern.pattern}"

        # ── Tier 2: Agent heuristics ──────────────────────────────────────

        agent_hint = AGENT_SHOT_MAP.get(agent)

        # ── Tier 3: Structural analysis ───────────────────────────────────

        # Multi-file tasks are usually multi-step
        file_count = len(files) if files else 0
        if file_count > 3:
            multi_step_score = max(multi_step_score, 0.80)
            if not multi_step_reason:
                multi_step_reason = f"Task involves {file_count} files"

        # Source-based detection
        if source in ONE_SHOT_SOURCES:
            one_shot_score = max(one_shot_score, 0.85)
            if not one_shot_reason:
                one_shot_reason = f"Source '{source}' is typically one-shot"

        # Critical priority tasks should always verify
        if priority == "critical":
            multi_step_score = max(multi_step_score, 0.70)

        # Short titles with action verbs are often one-shot commands
        words = title.split()
        if len(words) <= 4 and words and words[0].lower() in (
            "check", "show", "get", "list", "status", "stop", "kill",
            "restart", "dispatch", "cleanup", "info", "count",
        ):
            one_shot_score = max(one_shot_score, 0.90)
            if not one_shot_reason:
                one_shot_reason = f"Short command-style title: '{title}'"

        # ── Compound task detection ───────────────────────────────────────
        # Titles with conjunctions + multiple verbs are compound tasks
        conjunctions = len(re.findall(r'\b(and|then|after|before|next|finally|plus)\b', text))
        verb_count = len(re.findall(
            r'\b(deploy|implement|build|create|fix|refactor|test|verify|check|'
            r'update|migrate|analyze|configure|install|start|stop|run)\b', text
        ))
        if conjunctions >= 1 and verb_count >= 2:
            # Compound task — override one-shot with multi-step boost
            multi_step_score = max(multi_step_score, 0.85)
            if not multi_step_reason:
                multi_step_reason = f"Compound task: {conjunctions} conjunctions, {verb_count} verbs"
            # Reduce one-shot confidence for compound tasks
            one_shot_score = min(one_shot_score, 0.70)

        # Long titles (>8 words) with action verbs tend to be multi-step
        if len(words) > 8 and verb_count >= 2:
            multi_step_score = max(multi_step_score, 0.80)
            if not multi_step_reason:
                multi_step_reason = f"Long title with {verb_count} action verbs"

        # ── Decision ─────────────────────────────────────────────────────

        if one_shot_score > multi_step_score and one_shot_score >= 0.80:
            shot_type = ShotType.ONE_SHOT
            confidence = one_shot_score
            reason = one_shot_reason
            steps = 1
            skip_diagnose = True
            skip_verify = one_shot_score >= 0.90  # Very confident = skip verify too
            timeout = 30
        elif multi_step_score > one_shot_score and multi_step_score >= 0.80:
            shot_type = ShotType.MULTI_STEP
            confidence = multi_step_score
            reason = multi_step_reason
            steps = max(3, file_count + 2)
            skip_diagnose = False
            skip_verify = False
            timeout = 300
        else:
            # Ambiguous — use agent hint or default to few-shot
            if agent_hint == ShotType.ONE_SHOT and one_shot_score > 0.5:
                shot_type = ShotType.ONE_SHOT
                confidence = max(one_shot_score, 0.70)
                reason = f"Agent {agent} is typically one-shot + weak pattern match"
                steps = 1
                skip_diagnose = True
                skip_verify = False
                timeout = 60
            elif agent_hint == ShotType.MULTI_STEP:
                shot_type = ShotType.MULTI_STEP
                confidence = 0.70
                reason = f"Agent {agent} is typically multi-step"
                steps = 4
                skip_diagnose = False
                skip_verify = False
                timeout = 300
            else:
                shot_type = ShotType.FEW_SHOT
                confidence = max(one_shot_score, multi_step_score, 0.60)
                reason = "Ambiguous — defaulting to few-shot with verification"
                steps = 2
                skip_diagnose = False
                skip_verify = False
                timeout = 120

        result = OneShotResult(
            shot_type=shot_type,
            confidence=confidence,
            reason=reason,
            estimated_steps=steps,
            can_parallelize=file_count > 1 and shot_type != ShotType.ONE_SHOT,
            skip_diagnose=skip_diagnose,
            skip_verify=skip_verify,
            recommended_timeout=timeout,
            tags=tags if tags else [],
        )

        # Track history for analytics
        self._history.append({
            "task_title": title[:80],
            "shot_type": shot_type.value,
            "confidence": confidence,
            "reason": reason[:100],
        })

        return result

    def classify_batch(self, tasks: list[dict]) -> list[OneShotResult]:
        """Classify multiple tasks and return ordered results.
        
        One-shot tasks are returned first (execute immediately),
        followed by few-shot, then multi-step.
        """
        results = [(task, self.classify(task)) for task in tasks]
        # Sort: one-shot first, then few-shot, then multi-step
        order = {ShotType.ONE_SHOT: 0, ShotType.FEW_SHOT: 1, ShotType.MULTI_STEP: 2}
        results.sort(key=lambda x: (order[x[1].shot_type], -x[1].confidence))
        return results

    def get_stats(self) -> dict:
        """Get classification statistics from this session."""
        if not self._history:
            return {"total": 0, "one_shot": 0, "few_shot": 0, "multi_step": 0}
        counts = {}
        for entry in self._history:
            st = entry["shot_type"]
            counts[st] = counts.get(st, 0) + 1
        return {
            "total": len(self._history),
            "one_shot": counts.get("one_shot", 0),
            "few_shot": counts.get("few_shot", 0),
            "multi_step": counts.get("multi_step", 0),
            "one_shot_ratio": counts.get("one_shot", 0) / len(self._history),
        }

    def should_one_shot(self, task: dict) -> bool:
        """Quick boolean helper — should this task be one-shotted?"""
        result = self.classify(task)
        return result.shot_type == ShotType.ONE_SHOT

    def optimize_execution(self, task: dict) -> dict:
        """Return execution hints for a task, optimizing the P002-EXECUTE protocol.
        
        Returns a dict that can be merged into execute_task() context:
        {
            "one_shot": bool,
            "skip_diagnose": bool,
            "skip_verify": bool,
            "timeout": int,
            "shot_type": str,
            "confidence": float,
        }
        """
        result = self.classify(task)
        return {
            "one_shot": result.shot_type == ShotType.ONE_SHOT,
            "skip_diagnose": result.skip_diagnose,
            "skip_verify": result.skip_verify,
            "timeout": result.recommended_timeout,
            "shot_type": result.shot_type.value,
            "confidence": result.confidence,
            "estimated_steps": result.estimated_steps,
            "can_parallelize": result.can_parallelize,
        }


# ─── CLI Interface ────────────────────────────────────────────────────────────

def _print_status():
    """Show one-shot detector status and demo classification."""
    detector = OneShotDetector()

    print("=" * 60)
    print("  SLATE One-Shot Detector")
    print("=" * 60)
    print()
    print(f"  One-shot patterns:  {len(ONE_SHOT_PATTERNS)}")
    print(f"  Multi-step patterns: {len(MULTI_STEP_PATTERNS)}")
    print(f"  Agent mappings:      {len(AGENT_SHOT_MAP)}")
    print()

    # Demo classifications
    demo_tasks = [
        {"title": "check runner status"},
        {"title": "show GPU info"},
        {"title": "workflow status"},
        {"title": "cleanup stale tasks"},
        {"title": "dispatch ci workflow"},
        {"title": "implement new API endpoint for user authentication and add tests"},
        {"title": "refactor slate_unified_autonomous.py to extract classifier"},
        {"title": "deploy to kubernetes and verify health"},
        {"title": "fix test failures in test_slate_status.py"},
        {"title": "analyze codebase and then implement recommendations"},
    ]

    print("  Demo Classifications:")
    print("  " + "-" * 56)
    for task in demo_tasks:
        result = detector.classify(task)
        icon = {"one_shot": "⚡", "few_shot": "🔄", "multi_step": "🔧"}
        print(f"  {icon[result.shot_type.value]} [{result.shot_type.value:11s}] "
              f"({result.confidence:.0%}) {task['title'][:40]}")

    print()
    stats = detector.get_stats()
    print(f"  One-shot ratio: {stats['one_shot_ratio']:.0%} "
          f"({stats['one_shot']}/{stats['total']} tasks)")
    print()
    print("=" * 60)


def _print_json():
    """Output detector config as JSON."""
    import json
    data = {
        "one_shot_patterns": len(ONE_SHOT_PATTERNS),
        "multi_step_patterns": len(MULTI_STEP_PATTERNS),
        "agent_mappings": {k: v.value for k, v in AGENT_SHOT_MAP.items()},
    }
    print(json.dumps(data, indent=2))


def _classify_task(title: str):
    """Classify a specific task from CLI."""
    detector = OneShotDetector()
    result = detector.classify({"title": title})
    print(f"Task: {title}")
    print(f"Type: {result.shot_type.value}")
    print(f"Confidence: {result.confidence:.0%}")
    print(f"Reason: {result.reason}")
    print(f"Steps: {result.estimated_steps}")
    print(f"Skip DIAGNOSE: {result.skip_diagnose}")
    print(f"Skip VERIFY: {result.skip_verify}")
    print(f"Timeout: {result.recommended_timeout}s")


def main():
    import sys
    args = sys.argv[1:]

    if not args or "--status" in args:
        _print_status()
    elif "--json" in args:
        _print_json()
    elif "--classify" in args:
        idx = args.index("--classify")
        title = " ".join(args[idx + 1:]) if idx + 1 < len(args) else "check status"
        _classify_task(title)
    elif "--help" in args:
        print("SLATE One-Shot Detector")
        print("  --status     Show detector status and demo")
        print("  --json       Output config as JSON")
        print("  --classify   Classify a task title")
        print("                 Example: --classify 'check runner status'")
    else:
        _print_status()


if __name__ == "__main__":
    main()
