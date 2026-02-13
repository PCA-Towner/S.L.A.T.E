#!/usr/bin/env python3
# Modified: 2026-02-13T14:15:00Z | Author: COPILOT | Change: EMMHT RL Feedback Engine — standalone reinforcement learning module for EMHL confidence updates
"""
EMMHT RL Feedback Engine
=========================
Standalone reinforcement learning module for EMHL confidence dynamics.

Implements the EMMHT feedback formulas:
  alloc_eff = 1 - exp(-λ * alloc_steps)
  conf_update = η * (accuracy - θ)
  new_conf = clamp(old_conf + conf_update, 0, 1)

Also provides:
  - Convergence detection (has confidence stabilized?)
  - Batch RL updates from ledger history
  - Decay function for stale domains
  - Comparative analysis: RL vs EMA (HYP-003 validation)

Parameters:
  λ (LAMBDA) = 0.5   — allocation efficiency scaling
  η (ETA)    = 0.1   — confidence learning rate
  θ (THETA)  = 0.7   — accuracy threshold

Usage:
    from slate.emmht_rl_feedback import RLFeedbackEngine
    engine = RLFeedbackEngine()
    result = engine.update("cold-start", accuracy=0.85, alloc_steps=5)
    convergence = engine.check_convergence("cold-start")

CLI:
    python slate/emmht_rl_feedback.py --update cold-start --accuracy 0.85 --steps 5
    python slate/emmht_rl_feedback.py --convergence cold-start
    python slate/emmht_rl_feedback.py --compare-ema cold-start
    python slate/emmht_rl_feedback.py --status
"""

import json
import math
import logging
import os
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger("slate.emmht.rl")

WORKSPACE = Path(os.environ.get("SLATE_WORKSPACE",
                                Path(__file__).parent.parent))
ANALYTICS_DIR = WORKSPACE / ".slate_analytics"
EMMHT_LEDGER = ANALYTICS_DIR / "emmht_ledger.jsonl"
EMHL_CONFIDENCE = ANALYTICS_DIR / "emhl_confidence.json"


@dataclass
class RLUpdateResult:
    """Result of a single RL confidence update."""
    domain: str
    confidence_before: float
    confidence_after: float
    delta: float
    accuracy: float
    alloc_steps: int
    alloc_efficiency: float
    converged: bool
    timestamp: str


@dataclass
class ConvergenceReport:
    """Convergence analysis for a domain."""
    domain: str
    current_confidence: float
    updates_count: int
    mean_delta: float
    std_delta: float
    converged: bool
    convergence_window: int
    threshold: float
    recent_deltas: list[float]


@dataclass
class EMAComparison:
    """Head-to-head: RL vs EMA convergence."""
    domain: str
    rl_updates: int
    ema_updates: int
    rl_final_conf: float
    ema_final_conf: float
    rl_convergence_step: Optional[int]
    ema_convergence_step: Optional[int]
    rl_faster: bool
    speedup_pct: float


class RLFeedbackEngine:
    """Reinforcement learning feedback engine for EMMHT confidence dynamics.

    Core formulas:
      alloc_eff = 1 - exp(-λ * alloc_steps)
      conf_update = η * (accuracy - θ)
      new_conf = clamp(conf + conf_update, 0, 1)
    """

    # RL hyperparameters (stable — do not change without benchmark)
    LAMBDA: float = 0.5    # Allocation efficiency scaling
    ETA: float = 0.1       # Confidence learning rate
    THETA: float = 0.7     # Accuracy threshold

    # EMA baseline (for comparison)
    EMA_ALPHA: float = 0.3  # EMA learning rate (from EMHLHandoff)

    # Convergence detection
    CONVERGENCE_WINDOW: int = 10   # Look at last N updates
    CONVERGENCE_THRESHOLD: float = 0.005  # Mean |delta| below this = converged

    # Confidence decay
    DECAY_RATE: float = 0.001  # Per-hour decay for stale domains
    DECAY_FLOOR: float = 0.3   # Never decay below this

    def __init__(self):
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        self._confidence: dict[str, float] = self._load_confidence()

    # ── Confidence I/O ─────────────────────────────────────────

    def _load_confidence(self) -> dict[str, float]:
        """Load domain confidence scores from shared EMHL store."""
        if EMHL_CONFIDENCE.exists():
            try:
                data = json.loads(
                    EMHL_CONFIDENCE.read_text(encoding="utf-8")
                )
                return data.get("domains", {})
            except (json.JSONDecodeError, KeyError):
                pass
        return {}

    def _save_confidence(self):
        """Persist confidence scores to shared EMHL store."""
        data = {
            "version": "1.0.0",
            "updated": datetime.now(timezone.utc).isoformat(),
            "domains": self._confidence,
        }
        EMHL_CONFIDENCE.write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )

    def get_confidence(self, domain: str) -> float:
        """Get current confidence for a domain."""
        return self._confidence.get(domain, 0.5)

    # ── Core RL Update ─────────────────────────────────────────

    @staticmethod
    def compute_alloc_efficiency(alloc_steps: int,
                                  lam: float = 0.5) -> float:
        """Compute allocation efficiency: 1 - exp(-λ * alloc_steps)."""
        return 1.0 - math.exp(-lam * alloc_steps)

    @staticmethod
    def compute_confidence_delta(accuracy: float,
                                  eta: float = 0.1,
                                  theta: float = 0.7) -> float:
        """Compute confidence delta: η * (accuracy - θ)."""
        return eta * (accuracy - theta)

    def update(self, domain: str, accuracy: float,
               alloc_steps: int = 1) -> RLUpdateResult:
        """Execute a single RL confidence update.

        Args:
            domain: Domain identifier
            accuracy: Measured accuracy (0.0-1.0)
            alloc_steps: Number of allocation steps taken

        Returns:
            RLUpdateResult with before/after confidence
        """
        old_conf = self.get_confidence(domain)

        # Core RL formulas
        alloc_eff = self.compute_alloc_efficiency(alloc_steps, self.LAMBDA)
        delta = self.compute_confidence_delta(accuracy, self.ETA, self.THETA)
        new_conf = max(0.0, min(1.0, old_conf + delta))

        # Persist
        self._confidence[domain] = round(new_conf, 4)
        self._save_confidence()

        # Log to ledger
        now = datetime.now(timezone.utc).isoformat()
        record = {
            "timestamp": now,
            "type": "rl_update",
            "domain": domain,
            "accuracy": round(accuracy, 4),
            "alloc_steps": alloc_steps,
            "alloc_eff": round(alloc_eff, 4),
            "confidence_before": round(old_conf, 4),
            "confidence_after": round(new_conf, 4),
            "delta": round(delta, 4),
            "lambda": self.LAMBDA,
            "eta": self.ETA,
            "theta": self.THETA,
        }
        try:
            with open(EMMHT_LEDGER, "a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")
        except OSError as e:
            logger.warning("Failed to write ledger: %s", e)

        converged = self._is_converged(domain)

        return RLUpdateResult(
            domain=domain,
            confidence_before=round(old_conf, 4),
            confidence_after=round(new_conf, 4),
            delta=round(delta, 4),
            accuracy=round(accuracy, 4),
            alloc_steps=alloc_steps,
            alloc_efficiency=round(alloc_eff, 4),
            converged=converged,
            timestamp=now,
        )

    # ── Batch Update ───────────────────────────────────────────

    def batch_update(self, updates: list[dict]) -> list[RLUpdateResult]:
        """Run multiple RL updates sequentially.

        Args:
            updates: List of dicts with keys: domain, accuracy, alloc_steps

        Returns:
            List of RLUpdateResult
        """
        results = []
        for u in updates:
            r = self.update(
                domain=u["domain"],
                accuracy=u["accuracy"],
                alloc_steps=u.get("alloc_steps", 1),
            )
            results.append(r)
        return results

    # ── Convergence Detection ──────────────────────────────────

    def _get_domain_history(self, domain: str) -> list[dict]:
        """Get ledger entries for a specific domain."""
        entries = []
        if EMMHT_LEDGER.exists():
            try:
                with open(EMMHT_LEDGER, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            entry = json.loads(line)
                            if entry.get("domain") == domain:
                                entries.append(entry)
                        except json.JSONDecodeError:
                            continue
            except OSError:
                pass
        return entries

    def _is_converged(self, domain: str) -> bool:
        """Check if a domain's confidence has converged."""
        history = self._get_domain_history(domain)
        if len(history) < self.CONVERGENCE_WINDOW:
            return False

        recent = history[-self.CONVERGENCE_WINDOW:]
        deltas = [abs(e.get("delta", 0)) for e in recent]
        mean_delta = sum(deltas) / len(deltas) if deltas else 1.0
        return mean_delta < self.CONVERGENCE_THRESHOLD

    def check_convergence(self, domain: str) -> ConvergenceReport:
        """Full convergence analysis for a domain."""
        history = self._get_domain_history(domain)
        deltas = [e.get("delta", 0) for e in history]
        abs_deltas = [abs(d) for d in deltas]

        mean_delta = sum(abs_deltas) / len(abs_deltas) if abs_deltas else 1.0
        std_delta = 0.0
        if len(abs_deltas) > 1:
            variance = sum((d - mean_delta) ** 2 for d in abs_deltas) / len(abs_deltas)
            std_delta = math.sqrt(variance)

        recent = abs_deltas[-self.CONVERGENCE_WINDOW:]
        converged = (
            len(history) >= self.CONVERGENCE_WINDOW
            and (sum(recent) / len(recent) if recent else 1.0)
            < self.CONVERGENCE_THRESHOLD
        )

        return ConvergenceReport(
            domain=domain,
            current_confidence=self.get_confidence(domain),
            updates_count=len(history),
            mean_delta=round(mean_delta, 6),
            std_delta=round(std_delta, 6),
            converged=converged,
            convergence_window=self.CONVERGENCE_WINDOW,
            threshold=self.CONVERGENCE_THRESHOLD,
            recent_deltas=[round(d, 6) for d in deltas[-self.CONVERGENCE_WINDOW:]],
        )

    # ── Decay ──────────────────────────────────────────────────

    def apply_decay(self, domain: str, hours_elapsed: float) -> float:
        """Apply time-based confidence decay for stale domains.

        Returns new confidence after decay.
        """
        current = self.get_confidence(domain)
        decayed = max(
            self.DECAY_FLOOR,
            current * math.exp(-self.DECAY_RATE * hours_elapsed),
        )
        self._confidence[domain] = round(decayed, 4)
        self._save_confidence()
        return decayed

    # ── EMA Comparison (HYP-003 Validation) ────────────────────

    # Modified: 2026-02-13T14:40:00Z | Author: COPILOT | Change: Add η scheduling (η_t = η_0/(1+t/τ)) for proper RL convergence — constant η oscillates
    # Learning rate schedule: η_t = η_0 / (1 + step / TAU)
    TAU: float = 15.0  # LR decay time constant (steps)

    def compare_rl_vs_ema(self, domain: str,
                           n_steps: int = 50,
                           accuracies: Optional[list[float]] = None
                           ) -> EMAComparison:
        """Simulate RL vs EMA convergence side-by-side.

        For HYP-003: RL with η-scheduling should converge ≥40% faster
        than EMA. Uses η_t = η_0 / (1 + t/τ) for proper convergence.

        Args:
            domain: Domain name
            n_steps: Number of simulated steps
            accuracies: Custom accuracy sequence (else generates
                        random walk around 0.75±0.15)

        Returns:
            EMAComparison with convergence steps and speedup
        """
        import random
        random.seed(42)

        if accuracies is None:
            accuracies = [
                max(0.0, min(1.0, 0.75 + random.gauss(0, 0.15)))
                for _ in range(n_steps)
            ]

        # RL simulation with η scheduling
        rl_conf = 0.5  # Start unknown
        rl_convergence_step = None
        rl_deltas = []

        for step, acc in enumerate(accuracies):
            # η scheduling: decay learning rate over time
            eta_t = self.ETA / (1.0 + step / self.TAU)
            delta = eta_t * (acc - self.THETA)
            rl_conf = max(0.0, min(1.0, rl_conf + delta))
            rl_deltas.append(abs(delta))

            # Check convergence
            if (rl_convergence_step is None
                    and len(rl_deltas) >= self.CONVERGENCE_WINDOW):
                recent = rl_deltas[-self.CONVERGENCE_WINDOW:]
                if sum(recent) / len(recent) < self.CONVERGENCE_THRESHOLD:
                    rl_convergence_step = step + 1

        # EMA simulation
        ema_conf = 0.5
        ema_convergence_step = None
        ema_deltas = []

        for step, acc in enumerate(accuracies):
            if acc >= 0.5:
                target = min(1.0, ema_conf + 0.1 + (acc * 0.2))
            else:
                target = max(0.0, ema_conf - 0.15)
            new_ema = ema_conf * (1 - self.EMA_ALPHA) + target * self.EMA_ALPHA
            ema_deltas.append(abs(new_ema - ema_conf))
            ema_conf = new_ema

            if (ema_convergence_step is None
                    and len(ema_deltas) >= self.CONVERGENCE_WINDOW):
                recent = ema_deltas[-self.CONVERGENCE_WINDOW:]
                if sum(recent) / len(recent) < self.CONVERGENCE_THRESHOLD:
                    ema_convergence_step = step + 1

        # Compute speedup
        rl_faster = False
        speedup_pct = 0.0
        if rl_convergence_step and ema_convergence_step:
            rl_faster = rl_convergence_step < ema_convergence_step
            if ema_convergence_step > 0:
                speedup_pct = (
                    (ema_convergence_step - rl_convergence_step)
                    / ema_convergence_step * 100
                )
        elif rl_convergence_step and not ema_convergence_step:
            rl_faster = True
            speedup_pct = 100.0

        return EMAComparison(
            domain=domain,
            rl_updates=n_steps,
            ema_updates=n_steps,
            rl_final_conf=round(rl_conf, 4),
            ema_final_conf=round(ema_conf, 4),
            rl_convergence_step=rl_convergence_step,
            ema_convergence_step=ema_convergence_step,
            rl_faster=rl_faster,
            speedup_pct=round(speedup_pct, 1),
        )

    # ── Status ─────────────────────────────────────────────────

    def get_status(self) -> dict:
        """Get engine status."""
        ledger_entries = 0
        if EMMHT_LEDGER.exists():
            try:
                with open(EMMHT_LEDGER, "r", encoding="utf-8") as f:
                    ledger_entries = sum(1 for line in f if line.strip())
            except OSError:
                pass

        return {
            "engine": "EMMHT RL Feedback",
            "version": "1.0.0",
            "params": {
                "lambda": self.LAMBDA,
                "eta": self.ETA,
                "theta": self.THETA,
            },
            "convergence": {
                "window": self.CONVERGENCE_WINDOW,
                "threshold": self.CONVERGENCE_THRESHOLD,
            },
            "decay": {
                "rate": self.DECAY_RATE,
                "floor": self.DECAY_FLOOR,
            },
            "tracked_domains": len(self._confidence),
            "ledger_entries": ledger_entries,
            "domains": {
                d: round(c, 4) for d, c in self._confidence.items()
            },
        }


# ═══════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="EMMHT RL Feedback Engine"
    )
    parser.add_argument("--update", type=str, default=None,
                        help="Domain to update")
    parser.add_argument("--accuracy", type=float, default=0.85,
                        help="Measured accuracy (0.0-1.0)")
    parser.add_argument("--steps", type=int, default=1,
                        help="Allocation steps taken")
    parser.add_argument("--convergence", type=str, default=None,
                        help="Check convergence for domain")
    parser.add_argument("--compare-ema", type=str, default=None,
                        help="Compare RL vs EMA for domain")
    parser.add_argument("--decay", type=str, default=None,
                        help="Apply decay to domain")
    parser.add_argument("--hours", type=float, default=24.0,
                        help="Hours elapsed for decay")
    parser.add_argument("--status", action="store_true",
                        help="Engine status")

    args = parser.parse_args()
    engine = RLFeedbackEngine()

    if args.status:
        print(json.dumps(engine.get_status(), indent=2))

    elif args.update:
        r = engine.update(args.update, args.accuracy, args.steps)
        print(json.dumps(asdict(r), indent=2))

    elif args.convergence:
        r = engine.check_convergence(args.convergence)
        print(json.dumps(asdict(r), indent=2))

    elif args.compare_ema:
        r = engine.compare_rl_vs_ema(args.compare_ema)
        print(json.dumps(asdict(r), indent=2))

    elif args.decay:
        new_conf = engine.apply_decay(args.decay, args.hours)
        print(json.dumps({
            "domain": args.decay,
            "new_confidence": new_conf,
            "hours_decayed": args.hours,
        }, indent=2))

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
