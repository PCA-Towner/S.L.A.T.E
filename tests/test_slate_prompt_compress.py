# tests/test_slate_prompt_compress.py

import pytest
from slate.slate_prompt_compress import (
    estimate_tokens,
    compress_whitespace,
    compress_boilerplate,
    CompressionResult,
)

def test_estimate_tokens():
    text = "This is a sample text for testing."
    assert estimate_tokens(text) == 7

def test_compress_whitespace():
    text = "\n\nHello, \t\n\nWorld!\n\n\n\nHow are you?"
    expected = "\n\nHello,\t\nWorld!\n\nHow are you?"
    assert compress_whitespace(text) == expected

def test_compress_boilerplate():
    text = "This is a sample text for testing.\n\nThis is another sample text."
    expected = "This is a sample text for testing.\n\nThis is another sample text."
    assert compress_boilerplate(text) == expected

def test_compression_result_properties():
    result = CompressionResult(
        original_text="Hello, World!",
        compressed_text="Hello World",
        original_tokens=13,
        compressed_tokens=10
    )
    assert result.ratio == pytest.approx(1.3)
    assert result.reduction_pct == pytest.approx(23.1)

@pytest.mark.parametrize("text, expected", [
    ("This is a sample text.", "This is a sample text."),
    ("   This is a sample text.  ", "This is a sample text.")
])
def test_compress_boilerplate_parametrized(text, expected):
    assert compress_boilerplate(text) == expected