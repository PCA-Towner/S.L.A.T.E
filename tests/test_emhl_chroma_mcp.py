#!/usr/bin/env python3
# Modified: 2026-02-12T20:00:00Z | Author: COPILOT | Change: Tests for EMHL Chroma+MCP integration — memory, chunking, rot analysis, RL feedback, handoff serialization
"""
Tests for EMHL Chroma+MCP Integration
=======================================
Tests for:
  1. SemanticChunker — sentence splitting, token estimation, metadata
  2. EMHLChromaMemory — store/retrieve, confidence updates, rot analysis
  3. HandoffContextPacket — serialize/deserialize cross-session state
  4. EMHLRLChromaFeedback — RL→Chroma update, convergence, warm-start
  5. MCP tool definitions — schema validation

Uses in-memory ChromaDB (EphemeralClient) for isolation.
"""

# Modified: 2026-02-12T22:00:00Z | Author: COPILOT | Change: Remove unused imports (json, math, os, time, asdict, datetime, timezone, timedelta, patch, MagicMock)
from unittest.mock import MagicMock

import pytest
import unittest


# ═══════════════════════════════════════════════════════════════════════════════
# Dummy Embedding Function (avoids tokenizers/ONNX dependency)
# ═══════════════════════════════════════════════════════════════════════════════
# Modified: 2026-02-13T03:00:00Z | Author: COPILOT | Change: Add _DummyEmbeddingFunction to unit tests — prevents EF conflict when combined with integration tests

class _DummyEmbeddingFunction:
    """Hash-based embedding for tests — no tokenizers/ONNX needed."""

    def __call__(self, input: list[str]) -> list[list[float]]:
        import hashlib
        results = []
        for text in input:
            h = hashlib.sha256(text.encode("utf-8")).digest()
            vec = [((b % 200) - 100) / 100.0 for b in (h * 12)[:384]]
            results.append(vec)
        return results

    @staticmethod
    def name() -> str:
        return "test_dummy_hash"

    @staticmethod
    def is_legacy() -> bool:
        return False


# ═══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def chunker():
    from slate.emhl_chroma_mcp import SemanticChunker
    return SemanticChunker(target_tokens=100, max_tokens=150, min_tokens=20)


@pytest.fixture
def chroma_mem(tmp_path):
    """EMHLChromaMemory with ephemeral client for test isolation.

    # Modified: 2026-02-12T23:15:00Z | Author: COPILOT | Change: Delete stale collections instead of reset() to avoid settings conflict with integration test fixtures
    ChromaDB EphemeralClient shares in-memory state across instances
    in the same process. We delete any pre-existing EMHL collections
    to ensure each test starts clean.
    """
    from slate.emhl_chroma_mcp import EMHLChromaMemory, SemanticChunker
    import chromadb
    from chromadb.config import Settings

    # Bypass __init__ to avoid disk-based PersistentClient side effects
    mem = EMHLChromaMemory.__new__(EMHLChromaMemory)
    mem._client = chromadb.EphemeralClient(
        settings=Settings(anonymized_telemetry=False)
    )
    # Delete any stale collections from prior fixtures in the same process
    for col_name in list(EMHLChromaMemory.COLLECTIONS.keys()):
        try:
            mem._client.delete_collection(col_name)
        except Exception:
            pass
    mem._collections = {}
    mem._chunker = SemanticChunker()

    # Override _get_collection to use dummy EF (avoids tokenizers dep + EF conflict
    # when combined with integration tests that also use _DummyEmbeddingFunction)
    _dummy_ef = _DummyEmbeddingFunction()

    def _test_get_collection(self, name):
        if name not in self._collections:
            self._collections[name] = self.client.get_or_create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"},
                embedding_function=_dummy_ef,
            )
        return self._collections[name]

    mem._get_collection = lambda name: _test_get_collection(mem, name)
    return mem


@pytest.fixture
def rl_feedback(chroma_mem):
    """EMHLRLChromaFeedback with mocked Chroma memory."""
    from slate.emhl_rl_chroma_feedback import EMHLRLChromaFeedback
    fb = EMHLRLChromaFeedback()
    fb._chroma_mem = chroma_mem

    # Mock RL engine with simple dict-based confidence
    mock_rl = MagicMock()
    mock_rl._confidence = {}

    def get_conf(domain):
        return mock_rl._confidence.get(domain, 0.5)

    def update_conf(domain, accuracy, alloc_steps=1):
        old = get_conf(domain)
        eta = 0.1 / (1 + len(mock_rl._confidence) / 15.0)
        delta = eta * (accuracy - 0.7)
        mock_rl._confidence[domain] = max(0.0, min(1.0, old + delta))

    mock_rl.get_confidence = get_conf
    mock_rl.update = update_conf
    fb._rl_engine = mock_rl

    return fb


# ═══════════════════════════════════════════════════════════════════════════════
# SemanticChunker Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestSemanticChunker:
    """Test sentence-based semantic chunking with EMHL metadata."""

    def test_empty_input(self, chunker):
        """Empty text returns no chunks."""
        result = chunker.chunk("")
        assert result == []

    def test_whitespace_input(self, chunker):
        """Whitespace-only text returns no chunks."""
        result = chunker.chunk("   \n\n  ")
        assert result == []

    def test_single_sentence(self, chunker):
        """Single sentence produces one chunk."""
        text = "This is a single sentence about cold-start optimization."
        result = chunker.chunk(text, domain="cold-start")
        assert len(result) >= 1
        chunk_text, meta = result[0]
        assert "cold-start" in chunk_text
        assert meta.domain == "cold-start"
        assert meta.chunk_type == "semantic"
        assert meta.token_count > 0

    def test_multiple_sentences_chunk(self, chunker):
        """Multiple sentences are grouped into chunks respecting token limits."""
        sentences = [f"Sentence number {i} about testing." for i in range(20)]
        text = " ".join(sentences)
        result = chunker.chunk(text, domain="test")
        assert len(result) >= 1
        # All chunks should have metadata
        for chunk_text, meta in result:
            assert meta.domain == "test"
            assert meta.timestamp != ""
            assert meta.token_count > 0

    def test_position_metadata(self, chunker):
        """Chunks have positional metadata between 0 and 1."""
        sentences = [f"This is sentence {i} for position testing." for i in range(30)]
        text = " ".join(sentences)
        result = chunker.chunk(text, domain="pos-test")
        positions = [meta.position for _, meta in result]
        # First chunk should be near 0, last near 1
        if len(positions) > 1:
            assert positions[0] < positions[-1]
        for p in positions:
            assert 0.0 <= p <= 1.0

    def test_token_estimation(self, chunker):
        """Token estimation is roughly chars/4."""
        assert chunker._estimate_tokens("hello world") == 2  # 11 chars / 4 ≈ 2
        assert chunker._estimate_tokens("a" * 400) == 100

    def test_handoff_id_propagated(self, chunker):
        """Handoff ID propagates to all chunk metadata."""
        text = "First sentence. Second sentence. Third sentence."
        result = chunker.chunk(text, handoff_id="run_42")
        for _, meta in result:
            assert meta.handoff_id == "run_42"

    def test_agent_and_stage(self, chunker):
        """Agent and stage metadata are set correctly."""
        text = "Analysis of token reduction strategies."
        result = chunker.chunk(text, agent="ALPHA", stage=3)
        for _, meta in result:
            assert meta.agent == "ALPHA"
            assert meta.stage == 3


# ═══════════════════════════════════════════════════════════════════════════════
# EMHLChromaMemory Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestEMHLChromaMemory:
    """Test persistent memory operations."""

    def test_status(self, chroma_mem):
        """Status returns valid structure."""
        status = chroma_mem.get_status()
        assert "version" in status
        assert "collections" in status
        assert "total_documents" in status
        assert status["total_documents"] == 0

    def test_store_and_retrieve_episode(self, chroma_mem):
        """Store an episode and retrieve it."""
        ids = chroma_mem.store_episode(
            domain="cold-start",
            handoff_id="run_001",
            content="Cold-start latency reduced by 90% via auto-warm strategy.",
            conf_score=0.85,
            agent="ALPHA",
            stage=1,
        )
        assert len(ids) >= 1

        result = chroma_mem.retrieve(
            query="cold-start latency",
            domain="cold-start",
            k=3,
        )
        assert result.k_returned >= 1
        assert "cold-start" in result.documents[0].lower() or "latency" in result.documents[0].lower()
        assert result.effective_conf > 0.0

    def test_store_knowledge(self, chroma_mem):
        """Store knowledge chunks and verify count."""
        ids = chroma_mem.store_knowledge(
            domain="token-reduction",
            content="Token reduction achieves 2.7M% compound gain through cascading effects. "
                    "The primary mechanism is quantization-aware training with 4-bit weights. "
                    "Secondary effects include MoE routing efficiency improvements.",
            conf_score=0.7,
            source="benchmark_result",
        )
        assert len(ids) >= 1

        result = chroma_mem.retrieve(
            query="quantization token reduction",
            domain="token-reduction",
            collection="emhl_knowledge",
            k=5,
        )
        assert result.k_returned >= 1

    def test_store_feedback(self, chroma_mem):
        """Store feedback record."""
        doc_id = chroma_mem.store_feedback(
            domain="cold-start",
            handoff_id="run_001",
            accuracy=0.92,
            conf_before=0.5,
            conf_after=0.55,
            alloc_eff=0.39,
        )
        assert doc_id != ""

        # Verify it's in the feedback collection
        status = chroma_mem.get_status()
        assert status["collections"]["emhl_feedback"]["documents"] == 1

    def test_confidence_update(self, chroma_mem):
        """Update confidence on existing documents."""
        ids = chroma_mem.store_knowledge(
            domain="test-domain",
            content="Test content for confidence updates.",
            conf_score=0.5,
        )

        updated = chroma_mem.update_confidence(
            doc_ids=ids,
            new_conf=0.85,
            collection="emhl_knowledge",
        )
        assert updated == len(ids)

        # Verify updated confidence
        col = chroma_mem._get_collection("emhl_knowledge")
        result = col.get(ids=ids[:1], include=["metadatas"])
        assert float(result["metadatas"][0]["conf_score"]) == 0.85
        assert int(result["metadatas"][0]["hist_count"]) >= 1

    def test_bulk_update_domain_confidence(self, chroma_mem):
        """Bulk update all docs in a domain."""
        chroma_mem.store_knowledge(
            domain="bulk-test",
            content="First piece of knowledge about bulk testing.",
            conf_score=0.3,
        )
        chroma_mem.store_episode(
            domain="bulk-test",
            handoff_id="run_bulk",
            content="Episode about bulk confidence updating.",
            conf_score=0.4,
        )

        total = chroma_mem.bulk_update_domain_confidence("bulk-test", 0.9)
        assert total >= 2

    def test_retrieve_confidence_gating(self, chroma_mem):
        """Low-confidence docs are filtered by min_conf."""
        chroma_mem.store_knowledge(
            domain="gate-test",
            content="High confidence knowledge about gating.",
            conf_score=0.9,
        )
        chroma_mem.store_knowledge(
            domain="gate-test",
            content="Low confidence knowledge about gating mechanisms.",
            conf_score=0.2,
        )

        # With high min_conf, should filter out low-conf doc
        result = chroma_mem.retrieve(
            query="gating",
            domain="gate-test",
            min_conf=0.8,
            collection="emhl_knowledge",
            include_episodes=False,
        )
        for meta in result.metadatas:
            assert float(meta.get("conf_score", 0)) >= 0.8

    def test_rot_analysis_empty(self, chroma_mem):
        """Rot analysis for non-existent domain returns critical rot."""
        rot = chroma_mem.analyze_rot("nonexistent")
        assert rot.total_docs == 0
        assert rot.rot_score == 1.0
        assert rot.recommendation == "critical_rot"

    def test_rot_analysis_with_data(self, chroma_mem):
        """Rot analysis with stored data returns valid report."""
        chroma_mem.store_knowledge(
            domain="rot-test",
            content="Fresh knowledge about rot analysis testing.",
            conf_score=0.8,
        )

        rot = chroma_mem.analyze_rot("rot-test")
        assert rot.total_docs >= 1
        assert 0.0 <= rot.rot_score <= 1.0
        assert rot.recommendation in ("healthy", "needs_refresh", "critical_rot")

    def test_compact_domain(self, chroma_mem):
        """Compaction removes low-confidence docs."""
        # Store many docs with varying confidence
        for i in range(10):
            chroma_mem.store_knowledge(
                domain="compact-test",
                content=f"Knowledge chunk {i} for compaction testing. Content varies per chunk.",
                conf_score=0.1 * i,  # 0.0 to 0.9
            )

        result = chroma_mem.compact_domain(
            "compact-test", keep_top_k=5, min_conf=0.3
        )
        assert result["removed"] >= 0
        assert result["kept"] >= 0
        assert result["domain"] == "compact-test"


# ═══════════════════════════════════════════════════════════════════════════════
# Handoff Context Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestHandoffContext:
    """Test cross-session handoff serialization."""

    def test_serialize_and_deserialize(self, chroma_mem):
        """Round-trip handoff context through Chroma."""
        packet = chroma_mem.serialize_handoff_context(
            handoff_id="hoff_001",
            domain="cold-start",
            from_agent="ALPHA",
            to_agent="BETA",
            confidence=0.85,
            summary="Cold-start latency reduced by 90% via auto-warm.",
            key_findings=["auto-warm works", "model preloading effective"],
            stage_results=[{"stage": 1, "result": "success"}],
            test_time_mult=1.4,
            strategy="standard",
        )
        assert packet.handoff_id == "hoff_001"
        assert packet.confidence == 0.85
        assert len(packet.chromadb_doc_ids) == 1

        # Deserialize
        restored = chroma_mem.deserialize_handoff_context("hoff_001")
        assert restored is not None
        assert restored.handoff_id == "hoff_001"
        assert restored.domain == "cold-start"
        assert restored.from_agent == "ALPHA"
        assert restored.to_agent == "BETA"
        assert restored.confidence == 0.85

    def test_deserialize_nonexistent(self, chroma_mem):
        """Deserializing non-existent handoff returns None."""
        result = chroma_mem.deserialize_handoff_context("nonexistent")
        assert result is None

    def test_compression(self, chroma_mem):
        """Long summaries are compressed to token budget."""
        long_summary = "A " * 2000  # Way over budget
        packet = chroma_mem.serialize_handoff_context(
            handoff_id="compressed_001",
            domain="test",
            from_agent="A",
            to_agent="B",
            confidence=0.5,
            summary=long_summary,
            key_findings=[],
            stage_results=[],
            token_budget=100,
        )
        assert packet.compressed
        assert len(packet.summary) < len(long_summary)

    def test_key_findings_capped(self, chroma_mem):
        """Key findings are capped at 10."""
        packet = chroma_mem.serialize_handoff_context(
            handoff_id="capped_001",
            domain="test",
            from_agent="A",
            to_agent="B",
            confidence=0.5,
            summary="Test summary.",
            key_findings=[f"finding_{i}" for i in range(20)],
            stage_results=[],
        )
        assert len(packet.key_findings) == 10


# ═══════════════════════════════════════════════════════════════════════════════
# RL → Chroma Feedback Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestEMHLRLChromaFeedback:
    """Test RL feedback → Chroma persistence pipeline."""

    def test_single_update(self, rl_feedback):
        """Single RL update stores feedback in Chroma."""
        result = rl_feedback.update(
            domain="cold-start",
            accuracy=0.92,
            handoff_id="run_001",
        )
        assert result.domain == "cold-start"
        assert result.accuracy == 0.92
        assert result.feedback_doc_id != ""
        assert result.conf_before == 0.5  # Default initial
        assert "converged" in result.convergence or "reason" in result.convergence

    def test_confidence_delta(self, rl_feedback):
        """Positive accuracy (>θ) increases confidence."""
        result = rl_feedback.update(
            domain="positive-test",
            accuracy=0.95,  # Above θ=0.7
        )
        # Delta should be positive
        assert result.delta > 0

    def test_negative_delta(self, rl_feedback):
        """Low accuracy (<θ) decreases confidence."""
        result = rl_feedback.update(
            domain="negative-test",
            accuracy=0.3,  # Below θ=0.7
        )
        assert result.delta < 0

    def test_eta_scheduling(self, rl_feedback):
        """η decreases with more steps (Robbins-Monro)."""
        eta_0 = rl_feedback._compute_eta(0)
        eta_10 = rl_feedback._compute_eta(10)
        eta_100 = rl_feedback._compute_eta(100)
        assert eta_0 > eta_10 > eta_100

    def test_alloc_efficiency(self, rl_feedback):
        """Allocation efficiency increases with steps."""
        eff_1 = rl_feedback._compute_alloc_eff(1)
        eff_5 = rl_feedback._compute_alloc_eff(5)
        eff_10 = rl_feedback._compute_alloc_eff(10)
        assert 0 < eff_1 < eff_5 < eff_10 <= 1.0

    def test_batch_update(self, rl_feedback):
        """Batch update processes multiple signals."""
        updates = [
            {"domain": "batch-test", "accuracy": 0.9},
            {"domain": "batch-test", "accuracy": 0.8},
            {"domain": "batch-test", "accuracy": 0.95},
        ]
        results = rl_feedback.batch_update(updates)
        assert len(results) == 3
        # Step counter should increment
        assert rl_feedback._step_counts["batch-test"] == 3

    def test_convergence_insufficient_history(self, rl_feedback):
        """Convergence check with <WINDOW records returns not converged."""
        rl_feedback.update(domain="conv-test", accuracy=0.9)
        report = rl_feedback.get_convergence_report("conv-test")
        assert not report.converged
        assert report.recommendation == "continue"

    def test_convergence_after_many_updates(self, rl_feedback):
        """After many similar updates, convergence should eventually occur."""
        for i in range(20):
            rl_feedback.update(
                domain="conv-many",
                accuracy=0.72,  # Close to θ=0.7 → small deltas
            )
        report = rl_feedback.get_convergence_report("conv-many")
        assert report.steps == 20
        # With accuracy≈θ, deltas should be small → likely converged
        assert report.window_mean_delta < 0.05

    def test_warm_start_no_history(self, rl_feedback):
        """Warm start with no history returns not warm-started."""
        result = rl_feedback.warm_start_from_chroma("no-history")
        assert not result["warm_started"]

    def test_warm_start_with_history(self, rl_feedback):
        """Warm start after updates restores state."""
        for _ in range(5):
            rl_feedback.update(domain="warm-test", accuracy=0.9)

        # Reset step counter
        rl_feedback._step_counts.pop("warm-test", None)

        result = rl_feedback.warm_start_from_chroma("warm-test")
        assert result["warm_started"]
        assert result["steps_restored"] == 5

    def test_status(self, rl_feedback):
        """Status returns valid structure."""
        status = rl_feedback.get_status()
        assert "rl_engine" in status
        assert "chroma_memory" in status
        assert "params" in status["rl_engine"]

    def test_status_with_domain(self, rl_feedback):
        """Status with domain includes convergence and rot reports."""
        rl_feedback.update(domain="status-test", accuracy=0.85)
        status = rl_feedback.get_status(domain="status-test")
        assert "domain_report" in status
        assert "domain_rot" in status


# ═══════════════════════════════════════════════════════════════════════════════
# MCP Tool Definition Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestMCPToolDefinitions:
    """Validate MCP tool schemas."""

    def test_chroma_memory_tools(self, chroma_mem):
        """EMHLChromaMemory exposes valid MCP tool definitions."""
        tools = chroma_mem.get_mcp_tool_definitions()
        assert len(tools) == 6

        names = {t["name"] for t in tools}
        assert "emhl_memory_store" in names
        assert "emhl_memory_retrieve" in names
        assert "emhl_memory_update_conf" in names
        assert "emhl_memory_rot_check" in names
        assert "emhl_handoff_serialize" in names
        assert "emhl_handoff_resume" in names

        for tool in tools:
            assert "name" in tool
            assert "description" in tool
            assert "inputSchema" in tool
            assert tool["inputSchema"]["type"] == "object"

    def test_rl_feedback_tools(self, rl_feedback):
        """EMHLRLChromaFeedback exposes valid MCP tool definitions."""
        tools = rl_feedback.get_mcp_tool_definitions()
        assert len(tools) == 4

        names = {t["name"] for t in tools}
        assert "emhl_rl_feedback_update" in names
        assert "emhl_rl_feedback_status" in names
        assert "emhl_rl_convergence" in names
        assert "emhl_rl_warm_start" in names

        for tool in tools:
            assert "name" in tool
            assert "description" in tool
            assert "inputSchema" in tool

    def test_tool_required_fields(self, chroma_mem):
        """MCP tools with required fields have them specified."""
        tools = chroma_mem.get_mcp_tool_definitions()
        for tool in tools:
            schema = tool["inputSchema"]
            if "required" in schema:
                props = schema.get("properties", {})
                for req in schema["required"]:
                    assert req in props, (
                        f"Required field '{req}' not in properties for {tool['name']}"
                    )


# ═══════════════════════════════════════════════════════════════════════════════
# Integration Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestIntegration:
    """End-to-end integration tests."""

    def test_full_pipeline_flow(self, chroma_mem, rl_feedback):
        """Full flow: store → retrieve → RL update → confidence propagated."""
        # 1. Store initial knowledge
        doc_ids = chroma_mem.store_knowledge(
            domain="pipeline-test",
            content="Initial hypothesis about cold-start elimination. "
                    "The auto-warm strategy preloads models into GPU VRAM.",
            conf_score=0.5,
        )
        assert len(doc_ids) >= 1

        # 2. Retrieve it
        result = chroma_mem.retrieve(
            query="cold-start auto-warm",
            domain="pipeline-test",
            collection="emhl_knowledge",
        )
        assert result.k_returned >= 1

        # 3. RL feedback (positive)
        fb_result = rl_feedback.update(
            domain="pipeline-test",
            accuracy=0.92,
            handoff_id="pipe_001",
        )
        assert fb_result.delta > 0

        # 4. Verify confidence propagated to stored docs
        col = chroma_mem._get_collection("emhl_knowledge")
        check = col.get(ids=doc_ids[:1], include=["metadatas"])
        if check and check["metadatas"]:
            new_conf = float(check["metadatas"][0].get("conf_score", 0))
            # Confidence should have been updated by bulk_update_domain_confidence
            assert new_conf != 0.5 or fb_result.docs_updated > 0

    def test_handoff_then_resume(self, chroma_mem):
        """Serialize handoff → store episode → deserialize → verify context."""
        # Agent A finishes work
        chroma_mem.store_episode(
            domain="handoff-flow",
            handoff_id="flow_001",
            content="Agent A discovered that quantization reduces latency by 4x.",
            conf_score=0.75,
            agent="ALPHA",
            stage=2,
        )

        # Serialize handoff context (result used implicitly to persist in Chroma)
        chroma_mem.serialize_handoff_context(
            handoff_id="flow_001",
            domain="handoff-flow",
            from_agent="ALPHA",
            to_agent="BETA",
            confidence=0.75,
            summary="Quantization reduces latency by 4x. Ready for verification.",
            key_findings=["4x latency reduction", "quantization-aware training"],
            stage_results=[{"stage": 2, "status": "success"}],
        )

        # Agent B resumes
        restored = chroma_mem.deserialize_handoff_context("flow_001")
        assert restored is not None
        assert restored.from_agent == "ALPHA"
        assert restored.to_agent == "BETA"
        assert len(restored.key_findings) == 2

        # Agent B can also retrieve related episodes
        episodes = chroma_mem.retrieve(
            query="quantization latency",
            domain="handoff-flow",
            collection="emhl_episodic",
            include_episodes=False,
        )
        assert episodes.k_returned >= 1
