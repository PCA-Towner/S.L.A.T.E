# Modified: 2026-02-11T02:10:00-05:00 | Author: Gemini (Antigravity) | Change: Rewrite to match actual token_counter API
# Previous test assumed counter.ledger (doesn't exist), throughput returns int (returns ThroughputReport),
# and lifetime_stats is a dict (it's a LifetimeStats dataclass). All 3 tests failed.
# Other AIs: include your own timestamp when modifying this file.

import pytest
from slate.token_counter import TokenCounter, InferenceEvent, ThroughputReport, LifetimeStats
from datetime import datetime, timezone, timedelta
from pathlib import Path


@pytest.fixture
def counter(tmp_path):
    """Create a TokenCounter with a temporary ledger."""
    ledger = tmp_path / "test_ledger.jsonl"
    return TokenCounter(ledger_path=ledger)


def _make_event(agent="test_agent", model="slate-fast",
                prompt_tokens=10, completion_tokens=5,
                duration_ms=200, minutes_ago=0) -> InferenceEvent:
    """Helper to create test events."""
    ts = (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).isoformat()
    return InferenceEvent(
        timestamp=ts,
        agent=agent,
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        duration_ms=duration_ms,
    )


def test_record_event(counter):
    """Record an event and verify session counters update."""
    event = _make_event()
    counter.record(event)
    assert counter._session_calls == 1
    assert counter._session_prompt_tokens == 10
    assert counter._session_completion_tokens == 5


def test_record_multiple_events(counter):
    """Record multiple events and verify accumulation."""
    for i in range(5):
        counter.record(_make_event(prompt_tokens=10, completion_tokens=5))
    assert counter._session_calls == 5
    assert counter._session_prompt_tokens == 50
    assert counter._session_completion_tokens == 25


def test_get_throughput_returns_report(counter):
    """get_throughput returns a ThroughputReport, not an int."""
    for i in range(10):
        counter.record(_make_event(minutes_ago=i))

    report = counter.get_throughput("1h")
    assert isinstance(report, ThroughputReport)
    assert report.total_tokens == 150  # 10 * (10 + 5)
    assert report.calls_count == 10
    assert report.tokens_per_second > 0


def test_get_lifetime_stats_returns_dataclass(counter):
    """get_lifetime_stats returns a LifetimeStats dataclass, not a dict."""
    for i in range(10):
        counter.record(_make_event(minutes_ago=i))

    stats = counter.get_lifetime_stats()
    assert isinstance(stats, LifetimeStats)
    assert stats.total_tokens == 150
    assert stats.total_inference_calls == 10
    assert stats.total_prompt_tokens == 100
    assert stats.total_completion_tokens == 50


def test_ledger_persists_to_disk(counter):
    """Events are written to the ledger file on disk."""
    counter.record(_make_event())
    assert counter.ledger_path.exists()
    lines = counter.ledger_path.read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) == 1


def test_inference_event_properties():
    """Test InferenceEvent computed properties."""
    event = _make_event(prompt_tokens=100, completion_tokens=50, duration_ms=500)
    assert event.total_tokens == 150
    assert event.tokens_per_second == 100.0  # 50 completion / 0.5s


def test_get_session_stats(counter):
    """Session stats return a dict with expected keys."""
    counter.record(_make_event())
    stats = counter.get_session_stats()
    assert isinstance(stats, dict)
    assert "total_tokens" in stats
    assert "inference_calls" in stats
    assert stats["inference_calls"] == 1
    assert stats["total_tokens"] == 15