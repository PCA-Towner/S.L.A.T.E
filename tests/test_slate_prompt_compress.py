# Modified: 2026-02-11T07:12:00-05:00 | Author: Gemini (Antigravity) | Change: Comprehensive tests for semantic abbreviation strategy
# Other AIs: include your own timestamp when modifying this file.

import pytest
from slate.slate_prompt_compress import (
    estimate_tokens,
    compress_whitespace,
    compress_boilerplate,
    compress_semantic_abbreviation,
    CompressionResult,
    PromptCompressor,
    SEMANTIC_ABBREVS,
)


# ── Existing tests (preserved) ────────────────────────────────────────

def test_estimate_tokens():
    """estimate_tokens uses 1.3x word count heuristic, not 1:1."""
    text = "This is a sample text for testing."
    # 7 words * 1.3 = 9.1 -> int = 9
    assert estimate_tokens(text) == 9


def test_estimate_tokens_empty():
    """Empty string returns 1 (min)."""
    assert estimate_tokens("") == 1


def test_compress_whitespace_collapses_blank_lines():
    """Collapses 3+ newlines to 2."""
    text = "Hello\n\n\n\nWorld"
    result = compress_whitespace(text)
    assert "\n\n\n" not in result
    assert "Hello" in result
    assert "World" in result


def test_compress_whitespace_removes_trailing():
    """Removes trailing spaces on lines."""
    text = "Hello   \nWorld  "
    result = compress_whitespace(text)
    assert not any(line.endswith(" ") for line in result.split("\n"))


def test_compress_boilerplate_removes_html_comments():
    """HTML comments are stripped."""
    text = "Hello <!-- this is a comment --> World"
    result = compress_boilerplate(text)
    assert "<!--" not in result
    assert "Hello" in result
    assert "World" in result


def test_compress_boilerplate_preserves_content():
    """Normal text is preserved."""
    text = "This is a sample text for testing.\n\nThis is another sample text."
    assert compress_boilerplate(text) == text


def test_compression_result_requires_strategy():
    """CompressionResult requires 'strategy' field."""
    result = CompressionResult(
        original_text="Hello, World!",
        compressed_text="Hello World",
        original_tokens=13,
        compressed_tokens=10,
        strategy="whitespace",
    )
    assert result.ratio == 1.3
    assert result.reduction_pct == 23.1
    assert result.strategy == "whitespace"


def test_compression_result_to_dict():
    """to_dict includes strategy."""
    result = CompressionResult(
        original_text="A",
        compressed_text="A",
        original_tokens=10,
        compressed_tokens=8,
        strategy="auto",
    )
    d = result.to_dict()
    assert "strategy" in d
    assert "ratio" in d
    assert "reduction_pct" in d


# ── Semantic Abbreviation Tests ────────────────────────────────────────

class TestSemanticAbbreviation:
    """Comprehensive tests for compress_semantic_abbreviation()."""

    def test_basic_abbreviations(self):
        """Core technical terms are abbreviated correctly."""
        text = "Check the kubernetes container deployment via the load balancer."
        result = compress_semantic_abbreviation(text)
        assert "k8s" in result
        assert "ctr" in result
        assert "deploy" in result
        assert "lb" in result
        assert "kubernetes" not in result.lower()

    def test_ai_terms(self):
        """AI/ML terms compress to standard abbreviations."""
        text = "The machine learning model uses natural language processing and deep learning."
        result = compress_semantic_abbreviation(text)
        assert "ML" in result
        assert "NLP" in result
        assert "DL" in result

    def test_slate_specific_terms(self):
        """SLATE-specific phrases compress correctly."""
        text = "Use self-healing error recovery with exponential backoff."
        result = compress_semantic_abbreviation(text)
        assert "self-heal" in result
        assert "exp-backoff" in result

    def test_verbose_phrase_removal(self):
        """Verbose boilerplate phrases are removed or shortened."""
        text = "You are an AI agent operating within the SLATE system."
        result = compress_semantic_abbreviation(text)
        # The boilerplate prefix should be stripped
        assert "you are an ai agent operating within" not in result.lower()
        assert "SLATE" in result

    def test_empty_string(self):
        """Empty input produces empty output."""
        assert compress_semantic_abbreviation("") == ""

    def test_no_matches(self):
        """Text without matching phrases is returned unchanged (stripped)."""
        text = "Hello world, this is a simple test."
        result = compress_semantic_abbreviation(text)
        assert result == text.strip()

    def test_case_insensitive(self):
        """Abbreviation works regardless of case."""
        text = "KUBERNETES and Kubernetes and kubernetes"
        result = compress_semantic_abbreviation(text)
        assert "kubernetes" not in result.lower()
        # All three should become k8s
        assert result.count("k8s") == 3

    def test_preserves_code_blocks(self):
        """Code-like content (paths, URLs) is handled gracefully."""
        text = "Run kubectl apply -f deployment.yaml on the kubernetes cluster."
        result = compress_semantic_abbreviation(text)
        # 'deployment.yaml' should NOT be mangled — the word 'deployment' alone
        # gets abbreviated but the filename suffix should remain
        assert "k8s" in result
        assert ".yaml" in result

    def test_preserves_numbers_and_special_chars(self):
        """Numbers and special characters survive compression."""
        text = "Monitor performance on port 8080 with configuration file /etc/config.yaml."
        result = compress_semantic_abbreviation(text)
        assert "8080" in result
        assert "perf" in result
        assert "config" in result

    def test_multiple_spaces_collapsed(self):
        """Multiple spaces from removals are collapsed."""
        text = "Your role is to monitor the database performance."
        result = compress_semantic_abbreviation(text)
        assert "  " not in result  # No double spaces

    def test_longer_phrase_matches_first(self):
        """'self-healing error recovery' matches before 'self-healing' alone."""
        text = "Enable self-healing error recovery for the system."
        result = compress_semantic_abbreviation(text)
        assert "self-heal" in result
        # Should NOT have 'err-recover' separately since the full phrase matched
        assert "err-recover" not in result

    def test_dict_has_expected_entries(self):
        """SEMANTIC_ABBREVS dictionary has the expected minimum coverage."""
        assert len(SEMANTIC_ABBREVS) >= 60
        assert "kubernetes" in SEMANTIC_ABBREVS
        assert "machine learning" in SEMANTIC_ABBREVS
        assert "self-healing error recovery" in SEMANTIC_ABBREVS

    def test_real_slate_prompt_compression(self):
        """Real SLATE-style prompt compresses meaningfully."""
        text = (
            "You are an AI agent operating within the SLATE system. "
            "Your role is to analyze the repository and perform self-healing "
            "error recovery with exponential backoff. Monitor system performance "
            "and check the kubernetes container deployment via the load balancer. "
            "Use natural language processing and machine learning for "
            "authentication token compression in the context window."
        )
        result = compress_semantic_abbreviation(text)
        original_words = len(text.split())
        compressed_words = len(result.split())
        savings_pct = (1 - compressed_words / original_words) * 100
        # Should achieve at least 20% word savings on a real prompt
        assert savings_pct >= 20, f"Only {savings_pct:.1f}% savings, expected >= 20%"

    def test_idempotent(self):
        """Compressing already-compressed text doesn't break it further."""
        text = "Check k8s ctr deploy via lb. Use NLP and ML for auth."
        result = compress_semantic_abbreviation(text)
        result2 = compress_semantic_abbreviation(result)
        # Should be stable (or very close)
        assert result == result2


class TestPromptCompressorIntegration:
    """Test PromptCompressor with abbreviation strategy."""

    def test_abbreviation_strategy_registered(self):
        """The abbreviation strategy is available."""
        compressor = PromptCompressor()
        assert "abbreviation" in compressor.STRATEGIES

    def test_abbreviation_via_compress(self):
        """compress() with strategy='abbreviation' works."""
        compressor = PromptCompressor()
        result = compressor.compress(
            "The kubernetes deployment uses machine learning.",
            strategy="abbreviation",
        )
        assert result.strategy == "abbreviation"
        assert "k8s" in result.compressed_text
        assert "ML" in result.compressed_text
        assert result.compressed_tokens <= result.original_tokens

    def test_auto_includes_abbreviation(self):
        """Auto strategy includes abbreviation in the pipeline."""
        compressor = PromptCompressor()
        result = compressor.compress(
            "Monitor system performance and the kubernetes container deployment "
            "with self-healing error recovery.",
            strategy="auto",
        )
        # Auto should apply abbreviation first
        assert "abbreviation" in result.strategy
        assert "k8s" in result.compressed_text

    def test_compression_ratio_positive(self):
        """Compression result shows positive ratio for abbreviation."""
        compressor = PromptCompressor()
        text = (
            "Natural language processing and machine learning for "
            "authentication and authorization in the kubernetes cluster "
            "with load balancer and container orchestration."
        )
        result = compressor.compress(text, strategy="abbreviation")
        assert result.ratio >= 1.0, f"Ratio {result.ratio} should be >= 1.0"
        assert result.reduction_pct > 0, f"Reduction {result.reduction_pct}% should be positive"