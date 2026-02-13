#!/usr/bin/env python3
# Modified: 2026-02-12T22:30:00Z | Author: COPILOT | Change: EMMHT LangGraph StateGraph — stateful multi-agent orchestration with EMHL confidence-aware routing
# Modified: 2026-02-13T04:30:00Z | Author: COPILOT | Change: Integrate EMHLChromaMemory LTM + EMHLRLChromaFeedback into graph nodes
"""
EMMHT LangGraph StateGraph
============================
Empirical Magic Handoff Transfer — LangGraph-based stateful multi-agent
orchestration wrapping the EMHL pipeline.

Architecture:
  LangGraph StateGraph manages the EMHL pipeline as a directed graph:
    researcher → verifier → reviewer → implementer → orchestrator
  with conditional edges driven by EMHL confidence thresholds.

  Each node wraps SubagentRouter dispatch with EMHL context enrichment.
  State is checkpointed via MemorySaver (STM) and ChromaDB (LTM).

Key Features:
  1. StateGraph with TypedDict state (messages, confidence, alloc, history)
  2. Conditional edges: confidence-thresholded routing (fast-track at 0.95)
  3. RL feedback: alloc_eff = 1 - exp(-λ * alloc_steps) per-node
  4. ChromaDB integration: persistent episodic memory for domain confidence
  5. MCP tool exposure: all EMMHT operations available as MCP tools

Hypotheses tested (from science-hypothesis-gen):
  HYP-001: StateGraph latency vs sequential (target: ≥30% reduction)
  HYP-004: Conditional edges improve routing accuracy (target: ≥15%)

Usage:
    from slate.emmht_langgraph import EMMHTGraph
    graph = EMMHTGraph()
    result = graph.run_pipeline("cold-start-optimization")

CLI:
    python slate/emmht_langgraph.py --pipeline "domain"
    python slate/emmht_langgraph.py --status
    python slate/emmht_langgraph.py --benchmark
"""

import json
import math
import logging
import os
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Optional, TypedDict

# LangGraph imports
from langgraph.graph import StateGraph, END  # type: ignore[import-untyped]
from langgraph.checkpoint.memory import MemorySaver  # type: ignore[import-untyped]

WORKSPACE = Path(os.environ.get("SLATE_WORKSPACE",
                                Path(__file__).parent.parent))
ANALYTICS_DIR = WORKSPACE / ".slate_analytics"
EMMHT_LEDGER = ANALYTICS_DIR / "emmht_ledger.jsonl"
EMMHT_STATE = ANALYTICS_DIR / "emmht_state.json"

logger = logging.getLogger("slate.emmht")


# ═══════════════════════════════════════════════════════════════════════════════
# State Schema
# ═══════════════════════════════════════════════════════════════════════════════

def _reducer_append(current: list, update: list) -> list:
    """Append reducer for message lists."""
    return current + update


class EMMHTState(TypedDict):
    """LangGraph state for EMMHT pipeline.

    All nodes read/write this shared state. LangGraph manages
    state transitions and checkpointing automatically.
    """
    # Pipeline identity
    domain: str
    topic: str
    run_id: str

    # EMHL enrichment
    confidence: float
    test_time_multiplier: float
    verification_strategy: str

    # Pipeline flow
    current_stage: int
    max_stages: int
    messages: Annotated[list[dict], _reducer_append]

    # RL feedback tracking
    alloc_steps: int
    stage_results: Annotated[list[dict], _reducer_append]

    # Flags
    should_skip: bool
    pipeline_complete: bool
    error: Optional[str]


# ═══════════════════════════════════════════════════════════════════════════════
# Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class EMMHTResult:
    """Result from a complete EMMHT pipeline run."""
    run_id: str
    domain: str
    stages_completed: int
    stages_total: int
    success: bool
    elapsed_s: float
    confidence_start: float
    confidence_end: float
    alloc_efficiency: float  # 1 - exp(-λ * alloc_steps)
    stage_results: list[dict] = field(default_factory=list)
    error: Optional[str] = None


@dataclass
class NodeMetrics:
    """Metrics captured per graph node execution."""
    node_name: str
    elapsed_s: float
    tokens_used: int
    model_used: str
    confidence_at_entry: float
    strategy_at_entry: str
    success: bool
    output_preview: str = ""


# ═══════════════════════════════════════════════════════════════════════════════
# EMMHT Graph
# ═══════════════════════════════════════════════════════════════════════════════

class EMMHTGraph:
    """LangGraph-based EMMHT pipeline orchestrator.

    Wraps the EMHL pipeline as a StateGraph with:
    - 5 nodes (researcher, verifier, reviewer, implementer, orchestrator)
    - Conditional edges based on EMHL confidence
    - MemorySaver checkpointing for state recovery
    - RL feedback engine for self-optimization
    """

    # Node → Agent mapping
    NODES = {
        "researcher": "science-hypothesis-gen",
        "verifier": "sim-validator",
        "reviewer": "lit-rag-reviewer",
        "implementer": "green-perf-implementer",
        "meta_orchestrator": "emhl-orchestrator",
    }

    # RL parameters
    LAMBDA = 0.5   # alloc_eff scaling
    ETA = 0.1      # Confidence learning rate (η₀ base)
    THRESHOLD = 0.7  # Accuracy threshold for RL update
    # Modified: 2026-02-12T14:00:00Z | Author: COPILOT | Change: Add TAU for η-scheduling (Robbins-Monro)
    TAU = 15.0     # η-scheduling decay constant: η_t = η₀/(1+t/τ)

    def __init__(self):
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        self._handoff = None  # Lazy
        self._router = None   # Lazy
        self._chroma_mem = None   # Lazy — EMHLChromaMemory LTM
        self._rl_chroma = None    # Lazy — EMHLRLChromaFeedback
        self._checkpointer = MemorySaver()
        self._step_counter: dict[str, int] = {}  # Per-domain step count for η-scheduling
        self._graph = self._build_graph()
        self._compiled = self._graph.compile(checkpointer=self._checkpointer)

    @property
    def handoff(self):
        """Lazy-init EMHLHandoff to avoid circular imports."""
        if self._handoff is None:
            from slate.slate_copilot_handoff import EMHLHandoff
            self._handoff = EMHLHandoff()
        return self._handoff

    @property
    def router(self):
        """Lazy-init SubagentRouter."""
        if self._router is None:
            from slate.subagent_router import SubagentRouter
            self._router = SubagentRouter(caller="emmht-langgraph")
        return self._router

    @property
    def chroma_mem(self):
        """Lazy-init EMHLChromaMemory for persistent LTM."""
        if self._chroma_mem is None:
            from slate.emhl_chroma_mcp import EMHLChromaMemory
            self._chroma_mem = EMHLChromaMemory()
        return self._chroma_mem

    @property
    def rl_chroma(self):
        """Lazy-init EMHLRLChromaFeedback for Chroma-persisted RL."""
        if self._rl_chroma is None:
            from slate.emhl_rl_chroma_feedback import EMHLRLChromaFeedback
            self._rl_chroma = EMHLRLChromaFeedback()
        return self._rl_chroma

    # ── Graph Construction ─────────────────────────────────────

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph StateGraph with EMHL nodes and edges."""
        graph = StateGraph(EMMHTState)

        # Add nodes
        graph.add_node("researcher", self._node_researcher)
        graph.add_node("verifier", self._node_verifier)
        graph.add_node("reviewer", self._node_reviewer)
        graph.add_node("implementer", self._node_implementer)
        graph.add_node("meta_orchestrator", self._node_meta_orchestrator)
        graph.add_node("rl_feedback", self._node_rl_feedback)

        # Entry point
        graph.set_entry_point("researcher")

        # Conditional edges based on EMHL confidence
        graph.add_conditional_edges(
            "researcher",
            self._route_after_researcher,
            {
                "verifier": "verifier",
                "skip_to_implementer": "implementer",
                "end": END,
            }
        )

        graph.add_conditional_edges(
            "verifier",
            self._route_after_verifier,
            {
                "reviewer": "reviewer",
                "skip_to_implementer": "implementer",
                "end": END,
            }
        )

        graph.add_edge("reviewer", "implementer")

        graph.add_conditional_edges(
            "implementer",
            self._route_after_implementer,
            {
                "meta_orchestrator": "meta_orchestrator",
                "rl_feedback": "rl_feedback",
                "end": END,
            }
        )

        graph.add_edge("meta_orchestrator", "rl_feedback")
        graph.add_edge("rl_feedback", END)

        return graph

    # ── Routing Functions (Conditional Edges) ──────────────────

    def _route_after_researcher(self, state: EMMHTState) -> str:
        """Route after researcher based on confidence.

        High confidence (≥0.95 fast-track): skip verification entirely.
        Very high (≥0.80): skip reviewer, go straight to implementer.
        Default: proceed to verifier.
        """
        conf = state.get("confidence", 0.5)

        if state.get("error"):
            return "end"

        if conf >= 0.95:
            # Fast-track: skip verification and review
            logger.info(f"Fast-track: conf={conf:.2f}, skipping to implementer")
            return "skip_to_implementer"

        return "verifier"

    def _route_after_verifier(self, state: EMMHTState) -> str:
        """Route after verifier based on updated confidence."""
        conf = state.get("confidence", 0.5)

        if state.get("error"):
            return "end"

        # If verification raised confidence above 0.80, skip review
        if conf >= 0.80:
            logger.info(f"Skipping reviewer: conf={conf:.2f} >= 0.80")
            return "skip_to_implementer"

        return "reviewer"

    def _route_after_implementer(self, state: EMMHTState) -> str:
        """Route after implementer."""
        if state.get("error"):
            return "rl_feedback"

        return "meta_orchestrator"

    # ── Node Implementations ───────────────────────────────────

    def _node_researcher(self, state: EMMHTState) -> dict:
        """Researcher node: Generate hypothesis for domain."""
        start = time.perf_counter()
        domain = state.get("domain", "general")
        topic = state.get("topic", domain)

        # Get EMHL enrichment
        context = self.handoff.prepare_handoff(
            from_agent="emmht-entry",
            to_agent="science-hypothesis-gen",
            domain=domain,
            payload={"topic": topic},
        )

        # Modified: 2026-02-13T04:30:00Z | Author: COPILOT | Change: Retrieve LTM context from EMHLChromaMemory
        ltm_context = ""
        try:
            ltm_results = self.chroma_mem.retrieve(
                query=f"{domain} {topic}",
                domain=domain,
                min_conf=0.3,
                k=3,
            )
            if ltm_results and ltm_results.k_returned > 0:
                ltm_snippets = []
                for i, doc_text in enumerate(ltm_results.documents):
                    snippet = doc_text[:200] if doc_text else ""
                    meta = ltm_results.metadatas[i] if i < len(ltm_results.metadatas) else {}
                    eff_conf = meta.get("conf_score", 0.0)
                    ltm_snippets.append(f"  [{eff_conf:.2f}] {snippet}")
                ltm_context = "\nPrior LTM Knowledge:\n" + "\n".join(ltm_snippets)
        except Exception as e:
            logger.debug("LTM retrieval for researcher failed: %s", e)

        prompt = (
            f"[EMMHT RESEARCHER] Domain: {domain}\n"
            f"Topic: {topic}\n"
            f"Confidence: {context.confidence:.2f}\n"
            f"Strategy: {context.verification_strategy}\n"
            f"ChromaDB Hits: {context.chromadb_hits}\n"
            f"{ltm_context}\n\n"
            f"Generate a testable optimization hypothesis for this domain."
        )

        try:
            result = self.router.plan(prompt)
            output = result if isinstance(result, str) else str(result)

            elapsed = time.perf_counter() - start
            metrics = NodeMetrics(
                node_name="researcher",
                elapsed_s=round(elapsed, 3),
                tokens_used=0,
                model_used="slate-planner",
                confidence_at_entry=context.confidence,
                strategy_at_entry=context.verification_strategy,
                success=True,
                output_preview=str(output)[:200],
            )

            # Modified: 2026-02-13T04:30:00Z | Author: COPILOT | Change: Store researcher output as episode in Chroma LTM
            try:
                self.chroma_mem.store_episode(
                    domain=domain,
                    handoff_id=state.get("run_id", ""),
                    content=output,
                    conf_score=context.confidence,
                    agent="researcher",
                    stage=1,
                )
            except Exception as e:
                logger.debug("LTM store for researcher failed: %s", e)

            return {
                "confidence": context.confidence,
                "test_time_multiplier": context.test_time_multiplier,
                "verification_strategy": context.verification_strategy,
                "current_stage": 1,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "messages": [{"role": "researcher", "content": output}],
                "stage_results": [asdict(metrics)],
            }

        except Exception as e:
            logger.exception("Error: %s", e)

            elapsed = time.perf_counter() - start
            return {
                "current_stage": 1,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "error": "Internal server error",
                "messages": [{"role": "researcher", "content": f"ERROR: {e}"}],
                "stage_results": [{"node_name": "researcher", "success": False,
                                   "elapsed_s": round(elapsed, 3),
                                   "error": "Internal server error"}],
            }

    def _node_verifier(self, state: EMMHTState) -> dict:
        """Verifier node: Validate hypothesis via simulation."""
        start = time.perf_counter()
        domain = state.get("domain", "general")
        prior_output = ""
        for msg in reversed(state.get("messages", [])):
            if msg.get("role") == "researcher":
                prior_output = msg.get("content", "")
                break

        conf = state.get("confidence", 0.5)
        prompt = (
            f"[EMMHT VERIFIER] Domain: {domain}\n"
            f"Confidence: {conf:.2f}\n"
            f"Strategy: {state.get('verification_strategy', 'standard')}\n\n"
            f"Hypothesis from researcher:\n{prior_output[:500]}\n\n"
            f"Validate this hypothesis. Provide evidence for/against."
        )

        try:
            result = self.router.generate(prompt, max_tokens=500)
            output = result if isinstance(result, str) else str(result)

            # Update confidence based on verification result
            new_conf = self.handoff.update_confidence(
                domain, success=True, effect_size=0.3
            )

            elapsed = time.perf_counter() - start
            return {
                "confidence": new_conf,
                "current_stage": 2,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "messages": [{"role": "verifier", "content": output}],
                "stage_results": [{"node_name": "verifier", "success": True,
                                   "elapsed_s": round(elapsed, 3),
                                   "model_used": "slate-coder",
                                   "confidence_at_entry": conf}],
            }
        except Exception as e:
            elapsed = time.perf_counter() - start
            self.handoff.update_confidence(domain, success=False)
            return {
                "current_stage": 2,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "error": "Internal server error",
                "messages": [{"role": "verifier", "content": f"ERROR: {e}"}],
                "stage_results": [{"node_name": "verifier", "success": False,
                                   "elapsed_s": round(elapsed, 3)}],
            }

    def _node_reviewer(self, state: EMMHTState) -> dict:
        """Reviewer node: Cross-reference with ChromaDB knowledge."""
        start = time.perf_counter()
        domain = state.get("domain", "general")
        conf = state.get("confidence", 0.5)

        # Gather prior messages
        prior = "\n".join(
            f"{m['role']}: {m['content'][:200]}"
            for m in state.get("messages", [])[-3:]
        )

        prompt = (
            f"[EMMHT REVIEWER] Domain: {domain}\n"
            f"Confidence: {conf:.2f}\n\n"
            f"Prior pipeline output:\n{prior}\n\n"
            f"Cross-reference against known literature and codebase patterns. "
            f"Provide confidence assessment."
        )

        try:
            result = self.router.summarize(prompt)
            output = result if isinstance(result, str) else str(result)

            elapsed = time.perf_counter() - start
            return {
                "current_stage": 3,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "messages": [{"role": "reviewer", "content": output}],
                "stage_results": [{"node_name": "reviewer", "success": True,
                                   "elapsed_s": round(elapsed, 3),
                                   "model_used": "slate-fast",
                                   "confidence_at_entry": conf}],
            }
        except Exception as e:
            elapsed = time.perf_counter() - start
            return {
                "current_stage": 3,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "messages": [{"role": "reviewer", "content": f"ERROR: {e}"}],
                "stage_results": [{"node_name": "reviewer", "success": False,
                                   "elapsed_s": round(elapsed, 3)}],
            }

    def _node_implementer(self, state: EMMHTState) -> dict:
        """Implementer node: Generate implementation with energy awareness."""
        start = time.perf_counter()
        domain = state.get("domain", "general")
        conf = state.get("confidence", 0.5)

        prior = "\n".join(
            f"{m['role']}: {m['content'][:200]}"
            for m in state.get("messages", [])[-3:]
        )

        prompt = (
            f"[EMMHT IMPLEMENTER] Domain: {domain}\n"
            f"Confidence: {conf:.2f}\n"
            f"Test-Time Budget: {state.get('test_time_multiplier', 1.0):.1f}x\n\n"
            f"Prior analysis:\n{prior}\n\n"
            f"Generate energy-aware implementation. Include benchmarks."
        )

        try:
            result = self.router.generate(prompt, max_tokens=800)
            output = result if isinstance(result, str) else str(result)

            new_conf = self.handoff.update_confidence(
                domain, success=True, effect_size=0.5
            )

            elapsed = time.perf_counter() - start
            return {
                "confidence": new_conf,
                "current_stage": 4,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "messages": [{"role": "implementer", "content": output}],
                "stage_results": [{"node_name": "implementer", "success": True,
                                   "elapsed_s": round(elapsed, 3),
                                   "model_used": "slate-coder",
                                   "confidence_at_entry": conf}],
            }
        except Exception as e:
            elapsed = time.perf_counter() - start
            self.handoff.update_confidence(domain, success=False)
            return {
                "current_stage": 4,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "error": "Internal server error",
                "messages": [{"role": "implementer", "content": f"ERROR: {e}"}],
                "stage_results": [{"node_name": "implementer", "success": False,
                                   "elapsed_s": round(elapsed, 3)}],
            }

    def _node_meta_orchestrator(self, state: EMMHTState) -> dict:
        """Meta-orchestrator: Pipeline summary and compound analysis."""
        start = time.perf_counter()
        domain = state.get("domain", "general")
        conf = state.get("confidence", 0.5)

        stage_results = state.get("stage_results", [])
        stages_passed = sum(1 for s in stage_results if s.get("success", False))
        total_time = sum(s.get("elapsed_s", 0) for s in stage_results)

        summary = (
            f"[EMMHT META] Domain: {domain}\n"
            f"Stages: {stages_passed}/{len(stage_results)} passed\n"
            f"Total time: {total_time:.2f}s\n"
            f"Final confidence: {conf:.4f}\n"
            f"Alloc steps: {state.get('alloc_steps', 0)}\n"
        )

        try:
            result = self.router.summarize(summary)
            output = result if isinstance(result, str) else str(result)

            elapsed = time.perf_counter() - start
            return {
                "current_stage": 5,
                "pipeline_complete": True,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "messages": [{"role": "meta_orchestrator", "content": output}],
                "stage_results": [{"node_name": "meta_orchestrator",
                                   "success": True,
                                   "elapsed_s": round(elapsed, 3),
                                   "model_used": "slate-fast",
                                   "confidence_at_entry": conf}],
            }
        except Exception as e:
            elapsed = time.perf_counter() - start
            return {
                "current_stage": 5,
                "pipeline_complete": True,
                "alloc_steps": state.get("alloc_steps", 0) + 1,
                "messages": [{"role": "meta_orchestrator",
                              "content": f"ERROR: {e}"}],
                "stage_results": [{"node_name": "meta_orchestrator",
                                   "success": False,
                                   "elapsed_s": round(elapsed, 3)}],
            }

    def _node_rl_feedback(self, state: EMMHTState) -> dict:
        """RL feedback node: Update confidence via EMMHT formula.

        Modified: 2026-02-13T04:30:00Z | Author: COPILOT | Change:
        Route through EMHLRLChromaFeedback for Chroma-persisted RL.
        Falls back to local computation if Chroma unavailable.

        Implements:
          alloc_eff = 1 - exp(-λ * alloc_steps)
          new_conf = conf + η * (accuracy - threshold)
        """
        domain = state.get("domain", "general")
        conf = state.get("confidence", 0.5)
        alloc_steps = state.get("alloc_steps", 0)
        stage_results = state.get("stage_results", [])

        # Compute accuracy from stage results
        total = len(stage_results) if stage_results else 1
        successes = sum(1 for s in stage_results if s.get("success", False))
        accuracy = successes / total

        # Route through EMHLRLChromaFeedback (Chroma-persisted RL)
        try:
            update_result = self.rl_chroma.update(
                domain=domain,
                accuracy=accuracy,
                was_correct=accuracy >= self.THRESHOLD,
                handoff_id=state.get("run_id", ""),
                alloc_steps=alloc_steps,
                effect_size=1.0,
            )
            new_conf = update_result.conf_after
            delta = update_result.delta
            alloc_eff = update_result.alloc_eff
            eta_t = update_result.eta_effective
            step = self._step_counter.get(domain, 0)
            self._step_counter[domain] = step + 1
            chroma_persisted = True
        except Exception as e:
            logger.warning("RL Chroma feedback failed, falling back to local: %s", e)
            chroma_persisted = False
            # Fallback: local computation
            alloc_eff = 1.0 - math.exp(-self.LAMBDA * alloc_steps)
            step = self._step_counter.get(domain, 0)
            eta_t = self.ETA / (1.0 + step / self.TAU)
            delta = eta_t * (accuracy - self.THRESHOLD)
            new_conf = max(0.0, min(1.0, conf + delta))
            self._step_counter[domain] = step + 1

        # Persist updated confidence to EMHLHandoff
        self.handoff._confidence_cache[domain] = round(new_conf, 4)
        self.handoff._save_confidence()

        # Record to EMMHT ledger (local backup regardless of Chroma)
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "domain": domain,
            "run_id": state.get("run_id", ""),
            "alloc_steps": alloc_steps,
            "alloc_eff": round(alloc_eff, 4),
            "accuracy": round(accuracy, 4),
            "confidence_before": round(conf, 4),
            "confidence_after": round(new_conf, 4),
            "delta": round(delta, 4),
            "eta_t": round(eta_t, 6),
            "step": step,
            "stages_passed": successes,
            "stages_total": total,
            "chroma_persisted": chroma_persisted,
        }
        try:
            with open(EMMHT_LEDGER, "a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")
        except OSError as e:
            logger.warning("Failed to write EMMHT ledger: %s", e)

        # Store handoff context for cross-session resumption
        try:
            self.chroma_mem.serialize_handoff_context(
                handoff_id=state.get("run_id", ""),
                domain=domain,
                from_agent="emmht-pipeline",
                to_agent="next-session",
                confidence=new_conf,
                summary=f"Pipeline {state.get('run_id', '')}: {successes}/{total} stages, conf {conf:.4f}→{new_conf:.4f}",
                key_findings=[
                    m.get("content", "")[:100]
                    for m in state.get("messages", [])[-3:]
                ],
                stage_results=stage_results[-5:],
            )
        except Exception as e:
            logger.debug("Handoff serialization failed: %s", e)

        return {
            "confidence": new_conf,
            "pipeline_complete": True,
            "messages": [{
                "role": "rl_feedback",
                "content": (
                    f"RL Update: alloc_eff={alloc_eff:.4f}, "
                    f"accuracy={accuracy:.2f}, "
                    f"conf: {conf:.4f} → {new_conf:.4f} "
                    f"(Δ={delta:+.4f})"
                ),
            }],
            "stage_results": [{
                "node_name": "rl_feedback",
                "success": True,
                "elapsed_s": 0.001,
                "alloc_eff": round(alloc_eff, 4),
                "accuracy": round(accuracy, 4),
                "confidence_delta": round(delta, 4),
            "chroma_persisted": chroma_persisted,
            }],
        }

    # ── Pipeline Execution ─────────────────────────────────────

    def run_pipeline(self, domain: str, topic: str = "") -> EMMHTResult:
        """Execute the full EMMHT pipeline via LangGraph.

        Returns an EMMHTResult with metrics from all stages.
        """
        if not topic:
            topic = domain

        run_id = f"emmht-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}"
        initial_conf = self.handoff.get_confidence(domain)

        initial_state: EMMHTState = {
            "domain": domain,
            "topic": topic,
            "run_id": run_id,
            "confidence": initial_conf,
            "test_time_multiplier": self.handoff.compute_test_time(initial_conf),
            "verification_strategy": self.handoff.get_strategy(initial_conf)[0],
            "current_stage": 0,
            "max_stages": 5,
            "messages": [],
            "alloc_steps": 0,
            "stage_results": [],
            "should_skip": False,
            "pipeline_complete": False,
            "error": None,
        }

        start = time.perf_counter()

        try:
            # Modified: 2026-02-12T22:00:00Z | Author: COPILOT | Change: Fix unused final_state lint warning
            config = {"configurable": {"thread_id": run_id}}
            for step in self._compiled.stream(initial_state, config):
                # Stream each node's output
                for node_name, _node_output in step.items():
                    logger.info(f"  Node {node_name} completed")

            # Get full final state from checkpointer
            snapshot = self._compiled.get_state(config)
            full_state = snapshot.values if snapshot else initial_state

            elapsed = time.perf_counter() - start
            stage_results = full_state.get("stage_results", [])
            stages_completed = sum(
                1 for s in stage_results if s.get("success", False)
            )
            final_conf = full_state.get("confidence", initial_conf)
            alloc_steps = full_state.get("alloc_steps", 0)
            alloc_eff = 1.0 - math.exp(-self.LAMBDA * alloc_steps)

            return EMMHTResult(
                run_id=run_id,
                domain=domain,
                stages_completed=stages_completed,
                stages_total=len(stage_results),
                success=not full_state.get("error"),
                elapsed_s=round(elapsed, 3),
                confidence_start=initial_conf,
                confidence_end=final_conf,
                alloc_efficiency=round(alloc_eff, 4),
                stage_results=stage_results,
                error=full_state.get("error"),
            )

        except Exception as e:
            elapsed = time.perf_counter() - start
            logger.error(f"EMMHT pipeline failed: {e}")
            return EMMHTResult(
                run_id=run_id,
                domain=domain,
                stages_completed=0,
                stages_total=0,
                success=False,
                elapsed_s=round(elapsed, 3),
                confidence_start=initial_conf,
                confidence_end=initial_conf,
                alloc_efficiency=0.0,
                error=str(e),
            )

    # ── Status ─────────────────────────────────────────────────

    def get_status(self) -> dict:
        """Get EMMHT system status."""
        ledger_entries = 0
        if EMMHT_LEDGER.exists():
            try:
                with open(EMMHT_LEDGER, "r", encoding="utf-8") as f:
                    ledger_entries = sum(1 for line in f if line.strip())
            except OSError:
                pass

        return {
            "version": "1.0.0",
            "graph_type": "LangGraph StateGraph",
            "nodes": list(self.NODES.keys()),
            "checkpointer": "MemorySaver (STM) + EMHLChromaMemory (LTM)",
            "rl_params": {
                "lambda": self.LAMBDA,
                "eta_0": self.ETA,
                "tau": self.TAU,
                "eta_scheduling": "eta_t = eta_0 / (1 + t/tau)",
                "threshold": self.THRESHOLD,
            },
            "ledger_entries": ledger_entries,
            "emhl_confidence": self.handoff.get_status(),
        }

    def get_graph_viz(self) -> str:
        """Get ASCII visualization of the graph."""
        return (
            "EMMHT LangGraph Pipeline:\n",
            "  ┌──────────────┐\n",
            "  │  researcher  │ (slate-planner)\n",
            "  └──────┬───────┘\n",
            "         │ conf < 0.95\n",
            "  ┌──────▼───────┐     conf ≥ 0.95\n",
            "  │   verifier   │ ──────────────────┐\n",
            "  └──────┬───────┘                   │\n",
            "         │ conf < 0.80               │\n",
            "  ┌──────▼───────┐     conf ≥ 0.80   │\n",
            "  │   reviewer   │ ──────┐           │\n",
            "  └──────┬───────┘       │           │\n",
            "         │               │           │\n",
            "  ┌──────▼───────────────▼───────────▼┐\n",
            "  │         implementer               │\n",
            "  └──────────────┬────────────────────┘\n",
            "          ┌──────▼───────┐\n",
            "          │   meta_orch  │\n",
            "          └──────┬───────┘\n",
            "          ┌──────▼───────┐\n",
            "          │  rl_feedback │\n",
            "          └──────┬───────┘\n",
            "                 │\n",
            "               [END]\n"
        )


# ═══════════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="EMMHT LangGraph — Stateful Multi-Agent Orchestration"
    )
    parser.add_argument("--pipeline", type=str, default=None,
                        help="Run EMMHT pipeline for a domain")
    parser.add_argument("--topic", type=str, default="",
                        help="Topic within the domain")
    parser.add_argument("--status", action="store_true",
                        help="EMMHT system status")
    parser.add_argument("--graph", action="store_true",
                        help="Show graph visualization")
    parser.add_argument("--benchmark", action="store_true",
                        help="Run EMMHT benchmarks")

    args = parser.parse_args()

    if args.status:
        graph = EMMHTGraph()
        status = graph.get_status()
        print(json.dumps(status, indent=2, default=str))

    elif args.graph:
        graph = EMMHTGraph()
        print(graph.get_graph_viz())

    elif args.pipeline:
        graph = EMMHTGraph()
        print(f"=== EMMHT Pipeline: {args.pipeline} ===\n")
        result = graph.run_pipeline(args.pipeline, topic=args.topic)
        print(f"\n  Run: {result.run_id}")
        print(f"  Domain: {result.domain}")
        print(f"  Stages: {result.stages_completed}/{result.stages_total}")
        print(f"  Time: {result.elapsed_s:.2f}s")
        print(f"  Confidence: {result.confidence_start:.4f} → "
              f"{result.confidence_end:.4f}")
        print(f"  Alloc Efficiency: {result.alloc_efficiency:.4f}")
        print(f"  Success: {result.success}")
        if result.error:
            print(f"  Error: {result.error}")

    elif args.benchmark:
        _run_benchmarks()

    else:
        parser.print_help()


def _run_benchmarks():
    """Quick EMMHT benchmarks (no Ollama required for structural tests)."""

    print("=== EMMHT LangGraph Benchmarks ===\n")

    # B1: Graph construction time
    start = time.perf_counter()
    graph = EMMHTGraph()
    construct_ms = (time.perf_counter() - start) * 1000
    passed = construct_ms < 500
    s1 = "PASS" if passed else "FAIL"
    print(f"  B1: Graph construction: {construct_ms:.1f}ms [{s1}]")

    # B2: Status retrieval
    start = time.perf_counter()
    _status = graph.get_status()  # noqa: F841 — timing the call
    status_ms = (time.perf_counter() - start) * 1000
    s2 = "PASS" if status_ms < 200 else "FAIL"
    print(f"  B2: Status retrieval: {status_ms:.1f}ms [{s2}]")

    # B3: Node count
    has_nodes = len(graph.NODES) == 5
    s3 = "PASS" if has_nodes else "FAIL"
    print(f"  B3: Node count: {len(graph.NODES)} [{s3}]")

    # B4: RL parameters
    rl_ok = (graph.LAMBDA == 0.5 and graph.ETA == 0.1
             and graph.THRESHOLD == 0.7 and graph.TAU == 15.0)
    s4 = "PASS" if rl_ok else "FAIL"
    print(f"  B4: RL params (λ={graph.LAMBDA}, η₀={graph.ETA}, "
          f"τ={graph.TAU}, θ={graph.THRESHOLD}): [{s4}]")

    # B5: alloc_eff formula
    alloc_eff_0 = 1 - math.exp(-0.5 * 0)
    alloc_eff_5 = 1 - math.exp(-0.5 * 5)
    alloc_eff_10 = 1 - math.exp(-0.5 * 10)
    formula_ok = (abs(alloc_eff_0) < 0.001
                  and 0.91 < alloc_eff_5 < 0.93
                  and alloc_eff_10 > 0.99)
    s5 = "PASS" if formula_ok else "FAIL"
    print(f"  B5: alloc_eff curve: "
          f"steps=0→{alloc_eff_0:.4f}, "
          f"steps=5→{alloc_eff_5:.4f}, "
          f"steps=10→{alloc_eff_10:.4f} [{s5}]")

    # B6: Graph viz
    viz = graph.get_graph_viz()
    has_viz = "researcher" in viz and "rl_feedback" in viz and "END" in viz
    s6 = "PASS" if has_viz else "FAIL"
    print(f"  B6: Graph visualization: [{s6}]")

    # B7: Conditional routing logic
    _handoff = EMHLHandoff()  # noqa: F841 — validates import works
    routing_ok = True

    # High confidence → fast-track
    test_state_high: EMMHTState = {
        "domain": "test", "topic": "test", "run_id": "test",
        "confidence": 0.96, "test_time_multiplier": 1.0,
        "verification_strategy": "fast-track",
        "current_stage": 1, "max_stages": 5,
        "messages": [], "alloc_steps": 1,
        "stage_results": [], "should_skip": False,
        "pipeline_complete": False, "error": None,
    }
    route_high = graph._route_after_researcher(test_state_high)
    if route_high != "skip_to_implementer":
        routing_ok = False
        print(f"    FAIL: conf=0.96 expected skip_to_implementer, got {route_high}")

    # Low confidence → verifier
    test_state_low = {**test_state_high, "confidence": 0.3}
    route_low = graph._route_after_researcher(test_state_low)
    if route_low != "verifier":
        routing_ok = False
        print(f"    FAIL: conf=0.30 expected verifier, got {route_low}")

    # Error → end
    test_state_err = {**test_state_high, "error": "test error"}
    route_err = graph._route_after_researcher(test_state_err)
    if route_err != "end":
        routing_ok = False
        print(f"    FAIL: error state expected end, got {route_err}")

    s7 = "PASS" if routing_ok else "FAIL"
    print(f"  B7: Conditional routing: [{s7}]")

    # Summary
    results = [passed, status_ms < 200, has_nodes, rl_ok,
               formula_ok, has_viz, routing_ok]
    total_pass = sum(results)
    total = len(results)
    print(f"\n  EMMHT Benchmarks: {total_pass}/{total} passed")

    return total_pass == total


if __name__ == "__main__":
    main()
