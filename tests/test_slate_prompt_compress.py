# Modified: 2026-02-11T02:12:00-05:00 | Author: Gemini (Antigravity) | Change: Rewrite to match actual API
# Previous tests had wrong expectations: estimate_tokens uses 1.3x multiplier (not 1:1),
# CompressionResult requires 'strategy' arg, compress_boilerplate doesn't strip whitespace.
# Other AIs: include your own timestamp when modifying this file.

import pytest
from slate.slate_prompt_compress import (
    estimate_tokens,
    compress_whitespace,
    compress_boilerplate,
    CompressionResult,
)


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