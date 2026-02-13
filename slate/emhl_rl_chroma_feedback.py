#!/usr/bin/env python3
# Modified: 2026-02-12T19:30:00Z | Author: COPILOT | Change: EMHL RL↔Chroma feedback — persists RL confidence dynamics through ChromaDB, bridges RLFeedbackEngine with EMHLChromaMemory
"""
EMHL RL → Chroma Feedback Integration
========================================
Bridges the RLFeedbackEngine (emmht_rl_feedback.py) with
EMHLChromaMemory (emhl_chroma_mcp.py) so that:

1. Every RL confidence update is persisted as a feedback record in Chroma
2. Domain confidence deltas propagate to stored knowledge documents
3. Convergence state is checkpointed for cross-session continuity
4. Allocation efficiency metrics are tracked in Chroma metadata

Architecture:
    RL Feedback Update (η·(acc−θ))
        ↓
    EMHLRLChromaFeedback.update()
        ├── RLFeedbackEngine.update() → new confidence
        ├── EMHLChromaMemory.store_feedback() → persistent record
        ├── EMHLChromaMemory.update_confidence() → propagate to stored docs
        └── Checkpoint convergence state → Chroma emhl_feedback collection

    Retrieval-Augmented RL:
        When computing confidence for a new domain/query, the RL engine
        can consult Chroma for prior feedback history → warm-start θ.

MCP Tools Exposed:
    emhl_rl_feedback_update  — Process a new feedback signal
    emhl_rl_feedback_status  — Get RL engine + Chroma state
    emhl_rl_convergence      — Check convergence for a domain

Usage:
    from slate.emhl_rl_chroma_feedback import EMHLRLChromaFeedback
    fb = EMHLRLChromaFeedback()
    result = fb.update("cold-start", handoff_id="run_001",
                       accuracy=0.92, was_correct=True)
    status = fb.get_status("cold-start")

CLI:
    python slate/emhl_rl_chroma_feedback.py --update --domain cold-start --accuracy 0.92
    python slate/emhl_rl_chroma_feedback.py --status --domain cold-start
    python slate/emhl_rl_chroma_feedback.py --convergence --domain cold-start
    python slate/emhl_rl_chroma_feedback.py --history --domain cold-start --k 20
    python slate/emhl_rl_chroma_feedback.py --warm-start --domain cold-start
"""

import json
import logging
import math
import os
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
# Modified: 2026-02-12T22:00:00Z | Author: COPILOT | Change: Remove unused Optional import

WORKSPACE = Path(os.environ.get("SLATE_WORKSPACE",
                                Path(__file__).parent.parent))
ANALYTICS_DIR = WORKSPACE / ".slate_analytics"

logger = logging.getLogger("slate.emhl.rl_chroma")


# ═══════════════════════════════════════════════════════════════════════════════
# Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class RLChromaUpdateResult:
    """Result from a single RL→Chroma feedback update."""
    domain: str
    handoff_id: str
    conf_before: float
    conf_after: float
    delta: float
    accuracy: float
    alloc_eff: float
    eta_effective: float  # Robbins-Monro η_t
    feedback_doc_id: str  # Chroma doc ID for the feedback record
    docs_updated: int     # Number of domain docs with updated confidence
    convergence: dict     # Convergence state from RL engine
    timestamp: str


@dataclass
class ConvergenceReport:
    """Convergence analysis for a domain's RL learning."""
    domain: str
    converged: bool
    steps: int
    window_mean_delta: float
    threshold: float
    history_in_chroma: int
    mean_accuracy: float
    mean_alloc_eff: float
    recommendation: str  # "continue" | "converged" | "diverging"


# ═══════════════════════════════════════════════════════════════════════════════
# EMHL RL ↔ Chroma Feedback
# ═══════════════════════════════════════════════════════════════════════════════

class EMHLRLChromaFeedback:
    """Bridges RL feedback engine with Chroma persistent memory.

    Every RL update is:
      1. Computed by RLFeedbackEngine (η-scheduled, Robbins-Monro)
      2. Persisted in Chroma emhl_feedback collection
      3. Propagated to domain knowledge docs (confidence update)
      4. Checkpointed for convergence tracking

    This ensures RL learning persists across sessions, and stored
    knowledge quality reflects accumulated feedback.
    """

    # RL parameters (matching emmht_rl_feedback.py)
    LAMBDA = 0.5
    ETA_BASE = 0.1
    THETA = 0.7
    TAU = 15.0
    CONVERGENCE_WINDOW = 10
    CONVERGENCE_THRESHOLD = 0.005

    def __init__(self):
        self._rl_engine = None
        self._chroma_mem = None
        self._step_counts: dict[str, int] = {}

    @property
    def rl_engine(self):
        """Lazy-init RLFeedbackEngine."""
        if self._rl_engine is None:
            from slate.emmht_rl_feedback import RLFeedbackEngine
            self._rl_engine = RLFeedbackEngine()
        return self._rl_engine

    @property
    def chroma_mem(self):
        """Lazy-init EMHLChromaMemory."""
        if self._chroma_mem is None:
            from slate.emhl_chroma_mcp import EMHLChromaMemory
            self._chroma_mem = EMHLChromaMemory()
        return self._chroma_mem

    def _get_step(self, domain: str) -> int:
        """Get current step count for Robbins-Monro scheduling."""
        if domain not in self._step_counts:
            # Warm-start from Chroma feedback history
            self._step_counts[domain] = self._count_feedback_history(domain)
        return self._step_counts[domain]

    def _compute_eta(self, step: int) -> float:
        """Robbins-Monro η-scheduling: η_t = η₀ / (1 + t/τ)."""
        return self.ETA_BASE / (1.0 + step / self.TAU)

    def _compute_alloc_eff(self, alloc_steps: int) -> float:
        """Allocation efficiency: 1 - exp(-λ * alloc_steps)."""
        return 1.0 - math.exp(-self.LAMBDA * alloc_steps)

    def _count_feedback_history(self, domain: str) -> int:
        """Count existing feedback records in Chroma for warm-start."""
        try:
            col = self.chroma_mem._get_collection("emhl_feedback")
            results = col.get(
                where={"domain": domain},
                include=[],
            )
            return len(results["ids"]) if results and results["ids"] else 0
        except Exception:
            return 0

    # ── Core Update ────────────────────────────────────────────

    def update(self, domain: str,
               accuracy: float,
               was_correct: bool = True,
               handoff_id: str = "",
               alloc_steps: int = 1,
               effect_size: float = 1.0) -> RLChromaUpdateResult:
        """Process a feedback signal through RL engine → Chroma.

        Steps:
          1. Get current confidence from RL engine
          2. Compute η_t via Robbins-Monro schedule
          3. Apply RL update: Δconf = η_t · (accuracy - θ)
          4. Store feedback record in Chroma
          5. Propagate new confidence to domain knowledge docs
          6. Return full result with convergence state

        Parameters:
            domain: EMHL domain identifier
            accuracy: Measured accuracy (0.0-1.0)
            was_correct: Binary correctness signal
            handoff_id: Handoff run ID for traceability
            alloc_steps: Number of allocation steps (for efficiency)
            effect_size: Measured effect size (scales update)
        """
        step = self._get_step(domain)
        eta_t = self._compute_eta(step)
        alloc_eff = self._compute_alloc_eff(alloc_steps)

        # Get current confidence from RL engine
        conf_before = self.rl_engine.get_confidence(domain)

        # RL update: Δconf = η_t · (accuracy - θ) · effect_size
        delta = eta_t * (accuracy - self.THETA) * effect_size
        conf_after = max(0.0, min(1.0, conf_before + delta))

        # Apply update to RL engine (RLFeedbackEngine.update takes domain, accuracy, alloc_steps)
        # Modified: 2026-02-13T06:00:00Z | Author: COPILOT | Change: Fix was_correct kwarg mismatch with RLFeedbackEngine.update() signature
        self.rl_engine.update(
            domain=domain,
            accuracy=accuracy,
            alloc_steps=alloc_steps,
        )

        # Store feedback record in Chroma
        feedback_doc_id = self.chroma_mem.store_feedback(
            domain=domain,
            handoff_id=handoff_id or f"rl_{step}",
            accuracy=accuracy,
            conf_before=conf_before,
            conf_after=conf_after,
            alloc_eff=alloc_eff,
        )

        # Propagate confidence to domain knowledge docs
        docs_updated = self.chroma_mem.bulk_update_domain_confidence(
            domain=domain,
            new_conf=conf_after,
        )

        # Update step counter
        self._step_counts[domain] = step + 1

        # Check convergence
        convergence = self._check_convergence(domain)

        now = datetime.now(timezone.utc).isoformat()

        result = RLChromaUpdateResult(
            domain=domain,
            handoff_id=handoff_id or f"rl_{step}",
            conf_before=round(conf_before, 4),
            conf_after=round(conf_after, 4),
            delta=round(delta, 6),
            accuracy=round(accuracy, 4),
            alloc_eff=round(alloc_eff, 4),
            eta_effective=round(eta_t, 6),
            feedback_doc_id=feedback_doc_id,
            docs_updated=docs_updated,
            convergence=convergence,
            timestamp=now,
        )

        logger.info(
            "RL→Chroma update: domain=%s conf=%0.4f→%0.4f Δ=%+0.6f η_t=%0.6f "
            "docs_updated=%d step=%d",
            domain, conf_before, conf_after, delta, eta_t, docs_updated, step,
        )

        return result

    def batch_update(self, updates: list[dict]) -> list[RLChromaUpdateResult]:
        """Process multiple feedback signals in sequence.

        Each dict should have: domain, accuracy, and optionally
        was_correct, handoff_id, alloc_steps, effect_size.
        """
        results = []
        for u in updates:
            result = self.update(
                domain=u["domain"],
                accuracy=u["accuracy"],
                was_correct=u.get("was_correct", True),
                handoff_id=u.get("handoff_id", ""),
                alloc_steps=u.get("alloc_steps", 1),
                effect_size=u.get("effect_size", 1.0),
            )
            results.append(result)
        return results

    # ── Convergence ────────────────────────────────────────────

    def _check_convergence(self, domain: str) -> dict:
        """Check RL convergence from Chroma feedback history."""
        try:
            col = self.chroma_mem._get_collection("emhl_feedback")
            results = col.get(
                where={"domain": domain},
                include=["metadatas"],
            )

            if not results or not results["ids"]:
                return {
                    "converged": False,
                    "steps": 0,
                    "reason": "no_history",
                }

            # Extract confidence deltas from metadata
            feedback_records = []
            for meta in results.get("metadatas", []):
                conf_before = float(meta.get("conf_before", 0.5))
                conf_after = float(meta.get("conf_after", 0.5))
                feedback_records.append({
                    "delta": abs(conf_after - conf_before),
                    "accuracy": float(meta.get("accuracy", 0.0)),
                    "alloc_eff": float(meta.get("alloc_eff", 0.0)),
                })

            steps = len(feedback_records)

            if steps < self.CONVERGENCE_WINDOW:
                return {
                    "converged": False,
                    "steps": steps,
                    "reason": f"insufficient_history ({steps}/{self.CONVERGENCE_WINDOW})",
                }

            # Window-based convergence: mean |Δconf| in last window < threshold
            window = feedback_records[-self.CONVERGENCE_WINDOW:]
            window_mean_delta = sum(r["delta"] for r in window) / len(window)
            converged = window_mean_delta < self.CONVERGENCE_THRESHOLD

            return {
                "converged": converged,
                "steps": steps,
                "window_mean_delta": round(window_mean_delta, 6),
                "threshold": self.CONVERGENCE_THRESHOLD,
                "reason": "converged" if converged else "learning",
            }

        except Exception as e:
            return {
                "converged": False,
                "steps": 0,
                "reason": f"error: {e}",
            }

    def get_convergence_report(self, domain: str) -> ConvergenceReport:
        """Full convergence analysis for a domain."""
        convergence = self._check_convergence(domain)
        history_count = self._count_feedback_history(domain)

        # Get mean accuracy and alloc_eff from Chroma
        mean_acc = 0.0
        mean_eff = 0.0
        try:
            col = self.chroma_mem._get_collection("emhl_feedback")
            results = col.get(
                where={"domain": domain},
                include=["metadatas"],
            )
            if results and results.get("metadatas"):
                accs = [float(m.get("accuracy", 0.0)) for m in results["metadatas"]]
                effs = [float(m.get("alloc_eff", 0.0)) for m in results["metadatas"]]
                mean_acc = sum(accs) / len(accs) if accs else 0.0
                mean_eff = sum(effs) / len(effs) if effs else 0.0
        except Exception:
            pass

        # Determine recommendation
        if convergence.get("converged"):
            recommendation = "converged"
        elif convergence.get("steps", 0) < self.CONVERGENCE_WINDOW:
            recommendation = "continue"
        else:
            wd = convergence.get("window_mean_delta", 0.0)
            if wd > 0.05:
                recommendation = "diverging"
            else:
                recommendation = "continue"

        return ConvergenceReport(
            domain=domain,
            converged=convergence.get("converged", False),
            steps=convergence.get("steps", 0),
            window_mean_delta=convergence.get("window_mean_delta", 0.0),
            threshold=self.CONVERGENCE_THRESHOLD,
            history_in_chroma=history_count,
            mean_accuracy=round(mean_acc, 4),
            mean_alloc_eff=round(mean_eff, 4),
            recommendation=recommendation,
        )

    # ── Warm Start ─────────────────────────────────────────────

    def warm_start_from_chroma(self, domain: str) -> dict:
        """Warm-start RL engine for a domain from Chroma history.

        Retrieves the most recent feedback records and reconstructs
        the RL state, enabling cross-session continuity.
        """
        try:
            col = self.chroma_mem._get_collection("emhl_feedback")
            results = col.get(
                where={"domain": domain},
                include=["metadatas"],
            )

            if not results or not results["ids"]:
                return {
                    "domain": domain,
                    "warm_started": False,
                    "reason": "no_history",
                    "initial_conf": 0.5,
                }

            # Find most recent confidence
            latest_conf = 0.5
            latest_ts = ""
            for meta in results.get("metadatas", []):
                ts = meta.get("timestamp", "")
                if ts > latest_ts:
                    latest_ts = ts
                    latest_conf = float(meta.get("conf_after", 0.5))

            # Set RL engine state
            self.rl_engine._confidence[domain] = latest_conf
            self._step_counts[domain] = len(results["ids"])

            return {
                "domain": domain,
                "warm_started": True,
                "confidence": round(latest_conf, 4),
                "steps_restored": len(results["ids"]),
                "latest_timestamp": latest_ts,
            }

        except Exception:
            return {
                "domain": domain,
                "warm_started": False,
                "reason": "Error occurred",
                "initial_conf": 0.5,
            }

    # ── Status ─────────────────────────────────────────────────

    def get_status(self, domain: str = "") -> dict:
        """Get combined RL engine + Chroma memory status."""
        chroma_status = self.chroma_mem.get_status()

        rl_status = {
            "params": {
                "lambda": self.LAMBDA,
                "eta_base": self.ETA_BASE,
                "theta": self.THETA,
                "tau": self.TAU,
                "convergence_window": self.CONVERGENCE_WINDOW,
                "convergence_threshold": self.CONVERGENCE_THRESHOLD,
            },
            "step_counts": dict(self._step_counts),
        }

        result = {
            "version": "1.0.0",
            "rl_engine": rl_status,
            "chroma_memory": chroma_status,
        }

        if domain:
            result["domain_report"] = asdict(
                self.get_convergence_report(domain)
            )
            result["domain_rot"] = asdict(
                self.chroma_mem.analyze_rot(domain)
            )

        return result

    # ── MCP Tool Definitions ───────────────────────────────────

    def get_mcp_tool_definitions(self) -> list[dict]:
        """Return MCP-compatible tool definitions for RL feedback."""
        return [
            {
                "name": "emhl_rl_feedback_update",
                "description": (
                    "Process an RL feedback signal for an EMHL domain. ",
                    "Computes Robbins-Monro η-scheduled confidence update, ",
                    "stores in Chroma, propagates to domain docs."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "domain": {"type": "string"},
                        "accuracy": {"type": "number",
                                     "description": "Measured accuracy 0.0-1.0"},
                        "was_correct": {"type": "boolean", "default": True},
                        "handoff_id": {"type": "string", "default": ""},
                        "alloc_steps": {"type": "integer", "default": 1},
                        "effect_size": {"type": "number", "default": 1.0},
                    },
                    "required": ["domain", "accuracy"],
                },
            },
            {
                "name": "emhl_rl_feedback_status",
                "description": (
                    "Get combined status of RL engine and Chroma memory ",
                    "for EMHL feedback tracking. Optionally for specific domain."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "domain": {"type": "string", "default": ""},
                    },
                },
            },
            {
                "name": "emhl_rl_convergence",
                "description": (
                    "Check convergence state for an EMHL domain's RL learning. ",
                    "Returns whether confidence has stabilized, step count, ",
                    "and recommendation (continue/converged/diverging)."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "domain": {"type": "string"},
                    },
                    "required": ["domain"],
                },
            },
            {
                "name": "emhl_rl_warm_start",
                "description": (
                    "Warm-start RL engine for a domain from Chroma history. ",
                    "Restores confidence and step count from persistent records."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "domain": {"type": "string"},
                    },
                    "required": ["domain"],
                },
            },
        ]


# ═══════════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="EMHL RL → Chroma Feedback Integration"
    )
    parser.add_argument("--update", action="store_true",
                        help="Process a feedback signal")
    parser.add_argument("--status", action="store_true",
                        help="Get RL + Chroma status")
    parser.add_argument("--convergence", action="store_true",
                        help="Check convergence for a domain")
    parser.add_argument("--warm-start", action="store_true",
                        help="Warm-start from Chroma history")
    parser.add_argument("--history", action="store_true",
                        help="Show feedback history from Chroma")
    parser.add_argument("--domain", type=str, default="",
                        help="Domain identifier")
    parser.add_argument("--accuracy", type=float, default=0.5,
                        help="Accuracy for --update")
    parser.add_argument("--handoff-id", type=str, default="",
                        help="Handoff ID for --update")
    parser.add_argument("--k", type=int, default=20,
                        help="Number of history records for --history")
    parser.add_argument("--json", action="store_true",
                        help="JSON output")

    args = parser.parse_args()
    fb = EMHLRLChromaFeedback()

    if args.update:
        if not args.domain:
            print("ERROR: --domain required for --update")
            sys.exit(1)
        result = fb.update(
            domain=args.domain,
            accuracy=args.accuracy,
            handoff_id=args.handoff_id,
        )
        print(json.dumps(asdict(result), indent=2, default=str))

    elif args.status:
        status = fb.get_status(domain=args.domain)
        print(json.dumps(status, indent=2, default=str))

    elif args.convergence:
        if not args.domain:
            print("ERROR: --domain required for --convergence")
            sys.exit(1)
        report = fb.get_convergence_report(args.domain)
        print(json.dumps(asdict(report), indent=2, default=str))

    elif args.warm_start:
        if not args.domain:
            print("ERROR: --domain required for --warm-start")
            sys.exit(1)
        result = fb.warm_start_from_chroma(args.domain)
        print(json.dumps(result, indent=2, default=str))

    elif args.history:
        if not args.domain:
            print("ERROR: --domain required for --history")
            sys.exit(1)
        try:
            col = fb.chroma_mem._get_collection("emhl_feedback")
            results = col.get(
                where={"domain": args.domain},
                include=["documents", "metadatas"],
            )
            if results and results["ids"]:
                records = []
                for i, doc_id in enumerate(results["ids"][:args.k]):
                    records.append({
                        "id": doc_id,
                        "document": results["documents"][i] if results["documents"] else "",
                        "metadata": results["metadatas"][i] if results["metadatas"] else {},
                    })
                print(json.dumps({
                    "domain": args.domain,
                    "total": len(results["ids"]),
                    "showing": len(records),
                    "records": records,
                }, indent=2, default=str))
            else:
                print(f"No feedback history for domain: {args.domain}")
        except Exception as e:
            print(f"ERROR: {e}")
            sys.exit(1)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
