#!/usr/bin/env python3
# Modified: 2026-02-12T19:00:00Z | Author: COPILOT | Change: EMHL Chroma+MCP integration — persistent memory with metadata, semantic chunking, rot mitigation, MCP tool exposure
"""
EMHL Chroma MCP Integration
=============================
Persistent episodic/LTM memory for the EMHL pipeline via ChromaDB,
exposed as MCP-compatible tools for LangGraph agent nodes.

Architecture:
    User Input → LangGraph Supervisor/Node
      ↓ (MCP tools for retrieval/update)
    Chroma (MCP Server) ←→ Persistent Collections (LTM: chunks + metadata)
      ↑↓ (stateful handoffs via MCP + LangGraph checkpointers/transfer tools)
    Agent Nodes (Researcher, Verifier, Summarizer) → Conditional Handoffs
      ↓ (EMHL Logic)
      - Conf-driven: Chroma sim_score + metadata → decide handoff/alloc
      - Test-time alloc: If low conf → extra ToT/verifier loops (1−e^{-λ·alloc})
      - Feedback RL: Post-turn → verifier reward → update Chroma conf (η·(acc−thresh))
      - Rot mitigation: Focused retrieval + positional metadata + semantic chunks

Collections:
    emhl_episodic    — Handoff episodes (context, results, confidence)
    emhl_knowledge   — Domain knowledge chunks (RAG, semantic)
    emhl_feedback    — RL feedback history with metadata
    emhl_handoff_ctx — Serialized handoff context for cross-session state

Metadata schema per document:
    conf_score   : float  — EMHL confidence at time of write
    hist_count   : int    — Number of prior updates for this domain
    timestamp    : str    — ISO 8601 write time
    position     : float  — Positional bias (0.0=start, 1.0=end)
    handoff_id   : str    — Handoff run_id linking across agents
    domain       : str    — EMHL domain identifier
    agent        : str    — Agent that produced this content
    stage        : int    — Pipeline stage (1-5)
    chunk_type   : str    — semantic|fixed|overlap
    token_count  : int    — Approximate token count of chunk

Rot Mitigation Strategy (from Chroma Research 2025):
    1. Focused retrieval: top-k relevant only, no full haystack
    2. Semantic chunking: 1-3 sentences, ~200-500 tokens optimal
    3. Positional metadata: bias early/middle content in decay model
    4. Confidence gating: low-confidence docs get lower retrieval priority
    5. Generative benchmarking: periodic sim_score validation

Usage:
    from slate.emhl_chroma_mcp import EMHLChromaMemory
    mem = EMHLChromaMemory()
    mem.store_episode(domain, handoff_id, content, conf_score, agent, stage)
    results = mem.retrieve(query, domain, min_conf=0.5, k=5)
    mem.update_confidence(doc_ids, new_conf)

CLI:
    python slate/emhl_chroma_mcp.py --status
    python slate/emhl_chroma_mcp.py --store --domain cold-start --content "..."
    python slate/emhl_chroma_mcp.py --retrieve --query "latency optimization" --k 5
    python slate/emhl_chroma_mcp.py --rot-check --domain cold-start
    python slate/emhl_chroma_mcp.py --handoff-ctx --handoff-id run_123 --serialize
    python slate/emhl_chroma_mcp.py --compact --domain cold-start
"""

import json
import hashlib
import logging
import math
import os
import re
import sys
# Modified: 2026-02-12T22:00:00Z | Author: COPILOT | Change: Remove unused imports (time, field)
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

WORKSPACE = Path(os.environ.get("SLATE_WORKSPACE",
                                Path(__file__).parent.parent))
ANALYTICS_DIR = WORKSPACE / ".slate_analytics"
EMHL_CHROMA_DIR = WORKSPACE / "slate_memory" / "emhl_chroma"
EMHL_CHROMA_STATE = ANALYTICS_DIR / "emhl_chroma_state.json"

logger = logging.getLogger("slate.emhl.chroma_mcp")


# ═══════════════════════════════════════════════════════════════════════════════
# Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class ChunkMetadata:
    """Metadata attached to every Chroma document in EMHL collections."""
    conf_score: float = 0.5
    hist_count: int = 0
    timestamp: str = ""
    position: float = 0.0
    handoff_id: str = ""
    domain: str = ""
    agent: str = ""
    stage: int = 0
    chunk_type: str = "semantic"
    token_count: int = 0

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class RetrievalResult:
    """Result from a confidence-weighted retrieval."""
    documents: list[str]
    metadatas: list[dict]
    distances: list[float]
    ids: list[str]
    effective_conf: float  # Composite confidence from results
    rot_score: float       # 0.0=fresh, 1.0=fully decayed
    query: str
    k_requested: int
    k_returned: int


@dataclass
class RotAnalysis:
    """Context rot analysis for a domain's stored knowledge."""
    domain: str
    total_docs: int
    mean_conf: float
    min_conf: float
    max_conf: float
    mean_age_hours: float
    rot_score: float  # 0.0=fresh, 1.0=fully rotten
    positional_bias: float  # How position-skewed the content is
    recommendation: str  # "healthy" | "needs_refresh" | "critical_rot"
    stale_doc_ids: list[str]


@dataclass
class HandoffContextPacket:
    """Serialized handoff context for cross-agent/session MCP transfer."""
    handoff_id: str
    domain: str
    from_agent: str
    to_agent: str
    confidence: float
    test_time_multiplier: float
    verification_strategy: str
    summary: str
    key_findings: list[str]
    prior_stage_results: list[dict]
    chromadb_doc_ids: list[str]
    timestamp: str
    compressed: bool = False
    token_budget: int = 500


# ═══════════════════════════════════════════════════════════════════════════════
# Semantic Chunker
# ═══════════════════════════════════════════════════════════════════════════════

class SemanticChunker:
    """Sentence-level semantic chunker optimized for EMHL context.

    Targets ~200-500 tokens per chunk (Chroma research optimal range).
    Uses sentence boundaries for natural breaks, with overlap for continuity.

    Context rot best practices:
      - 1-3 sentences per chunk = ~91.9% recall (top)
      - Avoid >800 token chunks (coherent distractors)
      - Include positional metadata for decay modeling
    """

    # Sentence boundary pattern
    _SENT_RE = re.compile(
        r'(?<=[.!?])\s+(?=[A-Z])|(?<=[.!?])\n|(?<=\n)\n+'
    )

    # Approximate tokens per char (English)
    _CHARS_PER_TOKEN = 4.0

    def __init__(self, target_tokens: int = 350,
                 max_tokens: int = 500,
                 min_tokens: int = 50,
                 overlap_sentences: int = 1):
        self.target_tokens = target_tokens
        self.max_tokens = max_tokens
        self.min_tokens = min_tokens
        self.overlap_sentences = overlap_sentences

    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count from character count."""
        return max(1, int(len(text) / self._CHARS_PER_TOKEN))

    def _split_sentences(self, text: str) -> list[str]:
        """Split text into sentences."""
        parts = self._SENT_RE.split(text)
        sentences = [s.strip() for s in parts if s.strip()]
        return sentences if sentences else [text]

    def chunk(self, text: str, domain: str = "",
              agent: str = "", stage: int = 0,
              handoff_id: str = "") -> list[tuple[str, ChunkMetadata]]:
        """Chunk text into semantic segments with EMHL metadata.

        Returns list of (chunk_text, metadata) tuples.
        """
        if not text.strip():
            return []

        sentences = self._split_sentences(text)
        total_sentences = len(sentences)
        chunks: list[tuple[str, ChunkMetadata]] = []

        current: list[str] = []
        current_tokens = 0
        now = datetime.now(timezone.utc).isoformat()

        for i, sent in enumerate(sentences):
            sent_tokens = self._estimate_tokens(sent)

            if (current_tokens + sent_tokens > self.max_tokens
                    and current_tokens >= self.min_tokens):
                # Emit chunk
                chunk_text = " ".join(current)
                position = (i - len(current)) / max(1, total_sentences)
                meta = ChunkMetadata(
                    conf_score=0.5,  # Will be updated by EMHL
                    hist_count=0,
                    timestamp=now,
                    position=round(position, 4),
                    handoff_id=handoff_id,
                    domain=domain,
                    agent=agent,
                    stage=stage,
                    chunk_type="semantic",
                    token_count=self._estimate_tokens(chunk_text),
                )
                chunks.append((chunk_text, meta))

                # Overlap for continuity
                overlap = current[-self.overlap_sentences:]
                current = list(overlap)
                current_tokens = sum(
                    self._estimate_tokens(s) for s in current
                )

            current.append(sent)
            current_tokens += sent_tokens

        # Final chunk
        if current:
            chunk_text = " ".join(current)
            position = (total_sentences - len(current)) / max(1, total_sentences)
            meta = ChunkMetadata(
                conf_score=0.5,
                hist_count=0,
                timestamp=now,
                position=round(position, 4),
                handoff_id=handoff_id,
                domain=domain,
                agent=agent,
                stage=stage,
                chunk_type="semantic",
                token_count=self._estimate_tokens(chunk_text),
            )
            chunks.append((chunk_text, meta))

        return chunks


# ═══════════════════════════════════════════════════════════════════════════════
# EMHL Chroma Memory
# ═══════════════════════════════════════════════════════════════════════════════

class EMHLChromaMemory:
    """Persistent episodic + knowledge memory for EMHL via ChromaDB.

    Manages four collections:
      emhl_episodic    — Handoff episodes
      emhl_knowledge   — Domain knowledge (RAG)
      emhl_feedback    — RL feedback records
      emhl_handoff_ctx — Serialized handoff context packets

    All documents carry EMHL metadata (conf_score, hist_count, position, etc.)
    enabling confidence-weighted retrieval and rot analysis.
    """

    COLLECTIONS = {
        "emhl_episodic": "Handoff episodes — records of each agent handoff",
        "emhl_knowledge": "Domain knowledge — semantic chunks for RAG",
        "emhl_feedback": "RL feedback history — accuracy, confidence deltas",
        "emhl_handoff_ctx": "Serialized handoff context for cross-session state",
    }

    # Rot thresholds
    ROT_HEALTHY = 0.3
    ROT_NEEDS_REFRESH = 0.6
    ROT_CRITICAL = 0.8

    # Confidence decay rate per hour for retrieval scoring
    CONF_DECAY_PER_HOUR = 0.002

    def __init__(self):
        EMHL_CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        self._client = None
        self._chunker = SemanticChunker()
        self._collections: dict[str, Any] = {}

    @property
    def client(self):
        """Lazy-init ChromaDB PersistentClient."""
        if self._client is None:
            import chromadb
            from chromadb.config import Settings
            chromadb_host = os.environ.get("CHROMADB_HOST", "")
            if chromadb_host:
                self._client = chromadb.HttpClient(
                    host=chromadb_host,
                    port=int(os.environ.get("CHROMADB_PORT", "8000")),
                    settings=Settings(anonymized_telemetry=False),
                )
            else:
                self._client = chromadb.PersistentClient(
                    path=str(EMHL_CHROMA_DIR),
                    settings=Settings(
                        anonymized_telemetry=False,
                        allow_reset=True,
                    ),
                )
        return self._client

    def _get_collection(self, name: str):
        """Get or create a named EMHL collection."""
        if name not in self._collections:
            self._collections[name] = self.client.get_or_create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collections[name]

    def _make_id(self, content: str, domain: str, suffix: str = "") -> str:
        """Generate deterministic doc ID."""
        raw = f"{domain}:{content[:200]}:{suffix}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    # ── Store Operations ───────────────────────────────────────

    def store_episode(self, domain: str, handoff_id: str,
                      content: str, conf_score: float,
                      agent: str = "", stage: int = 0,
                      extra_meta: dict | None = None) -> list[str]:
        """Store a handoff episode as semantic chunks in emhl_episodic.

        Returns list of generated doc IDs.
        """
        col = self._get_collection("emhl_episodic")
        chunks = self._chunker.chunk(
            content, domain=domain, agent=agent,
            stage=stage, handoff_id=handoff_id,
        )

        doc_ids = []
        documents = []
        metadatas = []

        for i, (chunk_text, meta) in enumerate(chunks):
            meta.conf_score = conf_score
            meta.hist_count = self._get_hist_count(domain) + 1
            doc_id = self._make_id(chunk_text, domain, f"ep_{handoff_id}_{i}")

            meta_dict = meta.to_dict()
            if extra_meta:
                meta_dict.update(extra_meta)

            doc_ids.append(doc_id)
            documents.append(chunk_text)
            metadatas.append(meta_dict)

        if documents:
            col.upsert(
                ids=doc_ids,
                documents=documents,
                metadatas=metadatas,
            )

        logger.info(
            "Stored %d episode chunks for domain=%s handoff=%s",
            len(doc_ids), domain, handoff_id,
        )
        return doc_ids

    def store_knowledge(self, domain: str, content: str,
                        conf_score: float = 0.5,
                        source: str = "") -> list[str]:
        """Store domain knowledge as semantic chunks for RAG.

        Returns list of generated doc IDs.
        """
        col = self._get_collection("emhl_knowledge")
        chunks = self._chunker.chunk(content, domain=domain)

        doc_ids = []
        documents = []
        metadatas = []

        for i, (chunk_text, meta) in enumerate(chunks):
            meta.conf_score = conf_score
            meta.hist_count = self._get_hist_count(domain)
            doc_id = self._make_id(chunk_text, domain, f"know_{i}")

            meta_dict = meta.to_dict()
            meta_dict["source"] = source

            doc_ids.append(doc_id)
            documents.append(chunk_text)
            metadatas.append(meta_dict)

        if documents:
            col.upsert(
                ids=doc_ids,
                documents=documents,
                metadatas=metadatas,
            )

        return doc_ids

    def store_feedback(self, domain: str, handoff_id: str,
                       accuracy: float, conf_before: float,
                       conf_after: float, alloc_eff: float) -> str:
        """Store an RL feedback record."""
        col = self._get_collection("emhl_feedback")
        now = datetime.now(timezone.utc).isoformat()
        doc_id = self._make_id(
            f"{domain}:{handoff_id}:{now}", domain, "fb"
        )

        content = (
            f"RL feedback for {domain}: accuracy={accuracy:.4f}, "
            f"conf {conf_before:.4f}→{conf_after:.4f}, "
            f"alloc_eff={alloc_eff:.4f}"
        )

        col.upsert(
            ids=[doc_id],
            documents=[content],
            metadatas=[{
                "conf_score": conf_after,
                "hist_count": self._get_hist_count(domain),
                "timestamp": now,
                "position": 0.0,
                "handoff_id": handoff_id,
                "domain": domain,
                "accuracy": accuracy,
                "conf_before": conf_before,
                "conf_after": conf_after,
                "alloc_eff": alloc_eff,
                "chunk_type": "feedback",
                "token_count": len(content) // 4,
            }],
        )

        return doc_id

    # ── Retrieve Operations ────────────────────────────────────

    def retrieve(self, query: str, domain: str = "",
                 min_conf: float = 0.0,
                 k: int = 5,
                 collection: str = "emhl_knowledge",
                 include_episodes: bool = True) -> RetrievalResult:
        """Confidence-weighted retrieval with rot mitigation.

        Retrieves from specified collection, optionally merging
        episodes. Applies:
          1. Focused retrieval (top-k only, no full haystack)
          2. Confidence gating (filter by min_conf)
          3. Positional weighting (favor early/middle content)
          4. Recency bias (newer docs weighted higher)
        """
        # Over-fetch to allow post-filtering
        fetch_k = min(k * 3, 50)

        results_merged: dict[str, dict] = {}

        # Query primary collection
        try:
            col = self._get_collection(collection)
            where_filter = {}
            if domain:
                where_filter["domain"] = domain

            raw = col.query(
                query_texts=[query],
                n_results=fetch_k,
                where=where_filter if where_filter else None,
                include=["documents", "metadatas", "distances"],
            )

            if raw and raw.get("ids"):
                for i, doc_id in enumerate(raw["ids"][0]):
                    meta = raw["metadatas"][0][i] if raw["metadatas"] else {}
                    results_merged[doc_id] = {
                        "document": raw["documents"][0][i],
                        "metadata": meta,
                        "distance": raw["distances"][0][i],
                    }
        except Exception as e:
            logger.warning("Chroma query failed for %s: %s", collection, e)

        # Merge episodes if requested
        if include_episodes and collection != "emhl_episodic":
            try:
                ep_col = self._get_collection("emhl_episodic")
                where_filter = {}
                if domain:
                    where_filter["domain"] = domain

                ep_raw = ep_col.query(
                    query_texts=[query],
                    n_results=fetch_k // 2,
                    where=where_filter if where_filter else None,
                    include=["documents", "metadatas", "distances"],
                )

                if ep_raw and ep_raw.get("ids"):
                    for i, doc_id in enumerate(ep_raw["ids"][0]):
                        if doc_id not in results_merged:
                            meta = (ep_raw["metadatas"][0][i]
                                    if ep_raw["metadatas"] else {})
                            results_merged[doc_id] = {
                                "document": ep_raw["documents"][0][i],
                                "metadata": meta,
                                "distance": ep_raw["distances"][0][i],
                            }
            except Exception as e:
                logger.debug("Episode merge failed: %s", e)

        # Post-filter and score
        scored: list[tuple[str, dict, float]] = []
        now = datetime.now(timezone.utc)

        for doc_id, data in results_merged.items():
            meta = data["metadata"]
            conf = float(meta.get("conf_score", 0.5))

            # Confidence gating
            if conf < min_conf:
                continue

            # Compute composite score (lower = better, matching Chroma convention)
            base_dist = float(data["distance"])

            # Positional bias: center content slightly preferred
            pos = float(meta.get("position", 0.5))
            pos_penalty = 0.05 * abs(pos - 0.3)  # Bias toward early-mid

            # Recency bias
            ts_str = meta.get("timestamp", "")
            age_hours = 0.0
            if ts_str:
                try:
                    ts = datetime.fromisoformat(ts_str)
                    age_hours = (now - ts).total_seconds() / 3600
                except (ValueError, TypeError):
                    pass
            recency_penalty = self.CONF_DECAY_PER_HOUR * age_hours

            # Confidence boost (high conf = lower effective distance)
            conf_bonus = 0.1 * (1.0 - conf)

            effective_dist = base_dist + pos_penalty + recency_penalty + conf_bonus
            scored.append((doc_id, data, effective_dist))

        # Sort by effective distance (lower = more relevant)
        scored.sort(key=lambda x: x[2])
        top_k = scored[:k]

        # Compute aggregate stats
        documents = [x[1]["document"] for x in top_k]
        metadatas = [x[1]["metadata"] for x in top_k]
        distances = [x[2] for x in top_k]
        ids = [x[0] for x in top_k]

        if distances:
            effective_conf = 1.0 - (sum(distances) / len(distances))
            effective_conf = max(0.0, min(1.0, effective_conf))
        else:
            effective_conf = 0.0

        rot_score = self._compute_rot_score(metadatas)

        return RetrievalResult(
            documents=documents,
            metadatas=metadatas,
            distances=distances,
            ids=ids,
            effective_conf=round(effective_conf, 4),
            rot_score=round(rot_score, 4),
            query=query,
            k_requested=k,
            k_returned=len(top_k),
        )

    # ── Confidence Updates ─────────────────────────────────────

    def update_confidence(self, doc_ids: list[str],
                          new_conf: float,
                          collection: str = "emhl_knowledge") -> int:
        """Update confidence metadata on existing documents.

        Returns number of documents updated.
        """
        col = self._get_collection(collection)
        updated = 0

        for doc_id in doc_ids:
            try:
                existing = col.get(ids=[doc_id], include=["metadatas"])
                if existing and existing["ids"]:
                    meta = existing["metadatas"][0] if existing["metadatas"] else {}
                    meta["conf_score"] = round(new_conf, 4)
                    meta["hist_count"] = int(meta.get("hist_count", 0)) + 1
                    meta["timestamp"] = datetime.now(timezone.utc).isoformat()
                    col.update(ids=[doc_id], metadatas=[meta])
                    updated += 1
            except Exception as e:
                logger.debug("Failed to update %s: %s", doc_id, e)

        return updated

    def bulk_update_domain_confidence(self, domain: str,
                                       new_conf: float) -> int:
        """Update confidence for ALL docs in a domain across all collections.

        Returns total documents updated.
        """
        total = 0
        for col_name in self.COLLECTIONS:
            col = self._get_collection(col_name)
            try:
                results = col.get(
                    where={"domain": domain},
                    include=["metadatas"],
                )
                if results and results["ids"]:
                    for i, doc_id in enumerate(results["ids"]):
                        meta = results["metadatas"][i] if results["metadatas"] else {}
                        meta["conf_score"] = round(new_conf, 4)
                        meta["hist_count"] = int(meta.get("hist_count", 0)) + 1
                        meta["timestamp"] = datetime.now(timezone.utc).isoformat()
                        col.update(ids=[doc_id], metadatas=[meta])
                        total += 1
            except Exception as e:
                logger.debug("Bulk update failed for %s/%s: %s",
                             col_name, domain, e)

        return total

    # ── Handoff Context Serialization (SCP/GCC-style) ──────────

    def serialize_handoff_context(self, handoff_id: str,
                                   domain: str,
                                   from_agent: str,
                                   to_agent: str,
                                   confidence: float,
                                   summary: str,
                                   key_findings: list[str],
                                   stage_results: list[dict],
                                   test_time_mult: float = 1.0,
                                   strategy: str = "standard",
                                   token_budget: int = 500
                                   ) -> HandoffContextPacket:
        """Serialize handoff context and store in Chroma for cross-session state.

        This enables MCP-style stateful handoffs: the receiving agent can
        resume from the serialized context without re-running prior stages.
        """
        # Compress summary if over budget
        summary_tokens = len(summary) // 4
        compressed = False
        if summary_tokens > token_budget:
            # Truncate to budget while preserving sentence boundaries
            target_chars = token_budget * 4
            truncated = summary[:target_chars]
            last_period = truncated.rfind(".")
            if last_period > target_chars // 2:
                summary = truncated[:last_period + 1]
            else:
                summary = truncated + "..."
            compressed = True

        packet = HandoffContextPacket(
            handoff_id=handoff_id,
            domain=domain,
            from_agent=from_agent,
            to_agent=to_agent,
            confidence=confidence,
            test_time_multiplier=test_time_mult,
            verification_strategy=strategy,
            summary=summary,
            key_findings=key_findings[:10],  # Cap findings
            prior_stage_results=stage_results[-5:],  # Last 5 stages
            chromadb_doc_ids=[],
            timestamp=datetime.now(timezone.utc).isoformat(),
            compressed=compressed,
            token_budget=token_budget,
        )

        # Store in Chroma for cross-session retrieval
        col = self._get_collection("emhl_handoff_ctx")
        doc_id = f"hctx_{handoff_id}"
        serialized = json.dumps(asdict(packet), default=str)

        col.upsert(
            ids=[doc_id],
            documents=[serialized],
            metadatas=[{
                "conf_score": confidence,
                "hist_count": 0,
                "timestamp": packet.timestamp,
                "position": 0.0,
                "handoff_id": handoff_id,
                "domain": domain,
                "agent": from_agent,
                "to_agent": to_agent,
                "stage": 0,
                "chunk_type": "handoff_context",
                "token_count": len(serialized) // 4,
                "compressed": compressed,
            }],
        )

        packet.chromadb_doc_ids = [doc_id]
        return packet

    def deserialize_handoff_context(self, handoff_id: str
                                     ) -> Optional[HandoffContextPacket]:
        """Retrieve serialized handoff context for resumption.

        Enables cross-session state via MCP: agent B can resume
        from where agent A left off.
        """
        col = self._get_collection("emhl_handoff_ctx")
        doc_id = f"hctx_{handoff_id}"

        try:
            result = col.get(ids=[doc_id], include=["documents"])
            if result and result["ids"] and result["documents"]:
                data = json.loads(result["documents"][0])
                return HandoffContextPacket(**data)
        except Exception as e:
            logger.debug("Handoff context retrieval failed for %s: %s",
                         handoff_id, e)

        return None

    # ── Rot Analysis ───────────────────────────────────────────

    def _compute_rot_score(self, metadatas: list[dict]) -> float:
        """Compute aggregate rot score from document metadata.

        Rot factors:
          - Age: older docs decay
          - Low confidence: less reliable
          - Low hist_count: less validated
          - Extreme position: start/end bias
        """
        if not metadatas:
            return 1.0  # No data = maximum rot

        now = datetime.now(timezone.utc)
        rot_scores = []

        for meta in metadatas:
            # Age factor
            ts_str = meta.get("timestamp", "")
            age_hours = 0.0
            if ts_str:
                try:
                    ts = datetime.fromisoformat(ts_str)
                    age_hours = (now - ts).total_seconds() / 3600
                except (ValueError, TypeError):
                    pass
            age_rot = 1.0 - math.exp(-0.001 * age_hours)

            # Confidence factor (low conf = more rot)
            conf = float(meta.get("conf_score", 0.5))
            conf_rot = 1.0 - conf

            # Validation factor (more updates = less rot)
            hist = int(meta.get("hist_count", 0))
            validation_rot = math.exp(-0.3 * hist)

            # Aggregate (weighted)
            rot = 0.4 * age_rot + 0.35 * conf_rot + 0.25 * validation_rot
            rot_scores.append(min(1.0, max(0.0, rot)))

        return sum(rot_scores) / len(rot_scores)

    def analyze_rot(self, domain: str) -> RotAnalysis:
        """Full rot analysis for a domain across all collections.

        Returns actionable rot report with stale doc IDs.
        """
        all_meta: list[dict] = []
        all_ids: list[str] = []

        for col_name in ["emhl_episodic", "emhl_knowledge"]:
            try:
                col = self._get_collection(col_name)
                results = col.get(
                    where={"domain": domain},
                    include=["metadatas"],
                )
                if results and results["ids"]:
                    all_ids.extend(results["ids"])
                    if results["metadatas"]:
                        all_meta.extend(results["metadatas"])
            except Exception:
                continue

        if not all_meta:
            return RotAnalysis(
                domain=domain, total_docs=0,
                mean_conf=0.0, min_conf=0.0, max_conf=0.0,
                mean_age_hours=0.0, rot_score=1.0,
                positional_bias=0.0,
                recommendation="critical_rot",
                stale_doc_ids=[],
            )

        confs = [float(m.get("conf_score", 0.5)) for m in all_meta]
        positions = [float(m.get("position", 0.5)) for m in all_meta]
        now = datetime.now(timezone.utc)

        ages = []
        stale_ids = []
        for i, meta in enumerate(all_meta):
            ts_str = meta.get("timestamp", "")
            age_h = 0.0
            if ts_str:
                try:
                    ts = datetime.fromisoformat(ts_str)
                    age_h = (now - ts).total_seconds() / 3600
                except (ValueError, TypeError):
                    pass
            ages.append(age_h)
            # Stale if >48h old AND low confidence
            if age_h > 48 and float(meta.get("conf_score", 0.5)) < 0.5:
                stale_ids.append(all_ids[i])

        rot_score = self._compute_rot_score(all_meta)
        mean_pos = sum(positions) / len(positions)
        pos_bias = abs(mean_pos - 0.5)  # 0=balanced, 0.5=extreme bias

        if rot_score < self.ROT_HEALTHY:
            rec = "healthy"
        elif rot_score < self.ROT_NEEDS_REFRESH:
            rec = "needs_refresh"
        else:
            rec = "critical_rot"

        return RotAnalysis(
            domain=domain,
            total_docs=len(all_meta),
            mean_conf=round(sum(confs) / len(confs), 4),
            min_conf=round(min(confs), 4),
            max_conf=round(max(confs), 4),
            mean_age_hours=round(sum(ages) / len(ages), 2),
            rot_score=round(rot_score, 4),
            positional_bias=round(pos_bias, 4),
            recommendation=rec,
            stale_doc_ids=stale_ids,
        )

    # ── Compaction ─────────────────────────────────────────────

    def compact_domain(self, domain: str,
                       keep_top_k: int = 50,
                       min_conf: float = 0.3) -> dict:
        """Compact a domain: remove low-conf and stale docs, keep top-k.

        Returns stats on what was removed/kept.
        """
        removed = 0
        kept = 0

        for col_name in ["emhl_episodic", "emhl_knowledge"]:
            try:
                col = self._get_collection(col_name)
                results = col.get(
                    where={"domain": domain},
                    include=["metadatas"],
                )
                if not results or not results["ids"]:
                    continue

                # Score each doc
                scored: list[tuple[str, float]] = []
                for i, doc_id in enumerate(results["ids"]):
                    meta = results["metadatas"][i] if results["metadatas"] else {}
                    conf = float(meta.get("conf_score", 0.5))
                    scored.append((doc_id, conf))

                # Sort by confidence (descending)
                scored.sort(key=lambda x: x[1], reverse=True)

                # Keep top-k with min_conf
                to_keep = set()
                for doc_id, conf in scored[:keep_top_k]:
                    if conf >= min_conf:
                        to_keep.add(doc_id)

                # Remove the rest
                to_remove = [
                    doc_id for doc_id, _ in scored
                    if doc_id not in to_keep
                ]
                if to_remove:
                    col.delete(ids=to_remove)
                    removed += len(to_remove)

                kept += len(to_keep)

            except Exception as e:
                logger.warning("Compaction failed for %s/%s: %s",
                               col_name, domain, e)

        return {
            "domain": domain,
            "kept": kept,
            "removed": removed,
            "action": "compacted",
        }

    # ── MCP Tool Definitions ───────────────────────────────────

    def get_mcp_tool_definitions(self) -> list[dict]:
        """Return MCP-compatible tool definitions for EMHL memory ops.

        These can be exposed by the SLATE MCP server or converted
        to LangGraph-compatible tools via langchain-mcp-adapters.
        """
        return [
            {
                "name": "emhl_memory_store",
                "description": (
                    "Store a handoff episode or knowledge chunk in EMHL ",
                    "persistent memory (ChromaDB). Semantic-chunks the content ",
                    "and attaches EMHL metadata (conf_score, position, etc.)."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "domain": {"type": "string",
                                   "description": "EMHL domain identifier"},
                        "content": {"type": "string",
                                    "description": "Content to store"},
                        "conf_score": {"type": "number",
                                       "description": "Confidence score 0.0-1.0"},
                        "collection": {
                            "type": "string",
                            "enum": ["episodic", "knowledge"],
                            "description": "Target collection",
                        },
                        "handoff_id": {"type": "string",
                                       "description": "Handoff run ID"},
                        "agent": {"type": "string",
                                  "description": "Agent name"},
                        "stage": {"type": "integer",
                                  "description": "Pipeline stage 1-5"},
                    },
                    "required": ["domain", "content"],
                },
            },
            {
                "name": "emhl_memory_retrieve",
                "description": (
                    "Retrieve semantically relevant documents from EMHL memory ",
                    "with confidence-weighted scoring and rot mitigation. ",
                    "Returns top-k matches with effective confidence."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string",
                                  "description": "Search query"},
                        "domain": {"type": "string",
                                   "description": "Filter by domain"},
                        "min_conf": {"type": "number",
                                     "description": "Minimum confidence threshold"},
                        "k": {"type": "integer",
                              "description": "Number of results"},
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "emhl_memory_update_conf",
                "description": (
                    "Update confidence scores on existing EMHL memory documents. ",
                    "Used by the RL feedback loop to strengthen/weaken stored knowledge."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doc_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Document IDs to update",
                        },
                        "new_conf": {"type": "number",
                                     "description": "New confidence score"},
                    },
                    "required": ["doc_ids", "new_conf"],
                },
            },
            {
                "name": "emhl_memory_rot_check",
                "description": (
                    "Analyze context rot for a domain. Returns rot score ",
                    "(0=fresh, 1=rotten), stale doc IDs, and recommendation."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "domain": {"type": "string",
                                   "description": "Domain to analyze"},
                    },
                    "required": ["domain"],
                },
            },
            {
                "name": "emhl_handoff_serialize",
                "description": (
                    "Serialize handoff context for cross-agent/session transfer. ",
                    "Stores compressed state in Chroma for MCP-style resumption."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "handoff_id": {"type": "string"},
                        "domain": {"type": "string"},
                        "from_agent": {"type": "string"},
                        "to_agent": {"type": "string"},
                        "confidence": {"type": "number"},
                        "summary": {"type": "string"},
                        "key_findings": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                    },
                    "required": ["handoff_id", "domain", "from_agent",
                                 "to_agent", "summary"],
                },
            },
            {
                "name": "emhl_handoff_resume",
                "description": (
                    "Resume from a serialized handoff context. Retrieves ",
                    "the stored state for cross-session continuation."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "handoff_id": {"type": "string",
                                       "description": "Handoff ID to resume from"},
                    },
                    "required": ["handoff_id"],
                },
            },
        ]

    # ── Utility ────────────────────────────────────────────────

    def _get_hist_count(self, domain: str) -> int:
        """Get total history count for a domain across collections."""
        total = 0
        for col_name in self.COLLECTIONS:
            try:
                col = self._get_collection(col_name)
                results = col.get(
                    where={"domain": domain},
                    include=[],
                )
                if results and results["ids"]:
                    total += len(results["ids"])
            except Exception:
                continue
        return total

    def get_status(self) -> dict:
        """Get EMHL Chroma memory status."""
        collections_status = {}
        total_docs = 0

        for col_name, description in self.COLLECTIONS.items():
            try:
                col = self._get_collection(col_name)
                count = col.count()
                collections_status[col_name] = {
                    "description": description,
                    "documents": count,
                }
                total_docs += count
            except Exception as e:
                logger.exception("Error: %s", e)

                collections_status[col_name] = {
                    "description": description,
                    "documents": 0,
                    "error": "Internal server error",
                }

        # Get domains from episodic collection
        domains = set()
        try:
            col = self._get_collection("emhl_episodic")
            results = col.get(include=["metadatas"])
            if results and results["metadatas"]:
                for meta in results["metadatas"]:
                    d = meta.get("domain", "")
                    if d:
                        domains.add(d)
        except Exception:
            pass

        return {
            "version": "1.0.0",
            "storage": str(EMHL_CHROMA_DIR),
            "total_documents": total_docs,
            "collections": collections_status,
            "tracked_domains": sorted(domains),
            "chunker": {
                "type": "semantic",
                "target_tokens": self._chunker.target_tokens,
                "max_tokens": self._chunker.max_tokens,
                "overlap_sentences": self._chunker.overlap_sentences,
            },
            "rot_thresholds": {
                "healthy": self.ROT_HEALTHY,
                "needs_refresh": self.ROT_NEEDS_REFRESH,
                "critical": self.ROT_CRITICAL,
            },
        }


# ═══════════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="EMHL Chroma MCP — Persistent Memory for EMHL Pipeline"
    )
    parser.add_argument("--status", action="store_true",
                        help="Show EMHL memory status")
    parser.add_argument("--store", action="store_true",
                        help="Store content in memory")
    parser.add_argument("--retrieve", action="store_true",
                        help="Retrieve from memory")
    parser.add_argument("--rot-check", action="store_true",
                        help="Analyze context rot for a domain")
    parser.add_argument("--compact", action="store_true",
                        help="Compact a domain (remove stale docs)")
    parser.add_argument("--handoff-ctx", action="store_true",
                        help="Serialize/deserialize handoff context")
    parser.add_argument("--serialize", action="store_true",
                        help="Serialize mode (with --handoff-ctx)")
    parser.add_argument("--domain", type=str, default="",
                        help="Domain filter")
    parser.add_argument("--content", type=str, default="",
                        help="Content to store")
    parser.add_argument("--query", type=str, default="",
                        help="Search query")
    parser.add_argument("--handoff-id", type=str, default="",
                        help="Handoff ID")
    parser.add_argument("--k", type=int, default=5,
                        help="Number of results")
    parser.add_argument("--min-conf", type=float, default=0.0,
                        help="Minimum confidence filter")
    parser.add_argument("--json", action="store_true",
                        help="JSON output")

    args = parser.parse_args()

    mem = EMHLChromaMemory()

    if args.status:
        status = mem.get_status()
        print(json.dumps(status, indent=2, default=str))

    elif args.store:
        if not args.domain:
            print("ERROR: --domain required for --store")
            sys.exit(1)
        if not args.content:
            print("ERROR: --content required for --store")
            sys.exit(1)

        ids = mem.store_knowledge(args.domain, args.content)
        print(f"Stored {len(ids)} chunks in emhl_knowledge for domain={args.domain}")
        if args.json:
            print(json.dumps({"ids": ids}))

    elif args.retrieve:
        if not args.query:
            print("ERROR: --query required for --retrieve")
            sys.exit(1)

        result = mem.retrieve(
            query=args.query,
            domain=args.domain,
            min_conf=args.min_conf,
            k=args.k,
        )
        if args.json:
            print(json.dumps(asdict(result), indent=2, default=str))
        else:
            print(f"Query: {result.query}")
            print(f"Results: {result.k_returned}/{result.k_requested}")
            print(f"Effective Confidence: {result.effective_conf:.4f}")
            print(f"Rot Score: {result.rot_score:.4f}")
            for i, (doc, meta) in enumerate(
                    zip(result.documents, result.metadatas)):
                print(f"\n  [{i+1}] conf={meta.get('conf_score', '?'):.4f}"
                      f" dist={result.distances[i]:.4f}"
                      f" domain={meta.get('domain', '?')}")
                print(f"      {doc[:200]}")

    elif args.rot_check:
        if not args.domain:
            print("ERROR: --domain required for --rot-check")
            sys.exit(1)
        rot = mem.analyze_rot(args.domain)
        print(json.dumps(asdict(rot), indent=2, default=str))

    elif args.compact:
        if not args.domain:
            print("ERROR: --domain required for --compact")
            sys.exit(1)
        result = mem.compact_domain(args.domain)
        print(json.dumps(result, indent=2))

    elif args.handoff_ctx:
        if not args.handoff_id:
            print("ERROR: --handoff-id required for --handoff-ctx")
            sys.exit(1)

        if args.serialize:
            packet = mem.serialize_handoff_context(
                handoff_id=args.handoff_id,
                domain=args.domain or "general",
                from_agent="cli",
                to_agent="next",
                confidence=0.5,
                summary=args.content or "CLI handoff",
                key_findings=["manual_handoff"],
                stage_results=[],
            )
            print(json.dumps(asdict(packet), indent=2, default=str))
        else:
            packet = mem.deserialize_handoff_context(args.handoff_id)
            if packet:
                print(json.dumps(asdict(packet), indent=2, default=str))
            else:
                print(f"No handoff context found for ID: {args.handoff_id}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
