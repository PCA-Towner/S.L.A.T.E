# tests/test_token_counter.py

import pytest
from slate.token_counter import TokenCounter, InferenceEvent
from datetime import datetime, timedelta
from pathlib import Path
import json

@pytest.fixture
def counter():
    return TokenCounter()

def test_record_event(counter):
    event = InferenceEvent(
        timestamp=datetime.now().isoformat(),
        agent="test_agent",
        model="test_model",
        prompt_tokens=10,
        completion_tokens=5,
        duration_ms=200
    )
    counter.record(event)
    assert len(counter.ledger) == 1

def test_get_throughput(counter):
    # Add some events to the ledger for testing throughput calculation
    for i in range(10):
        event = InferenceEvent(
            timestamp=(datetime.now() - timedelta(minutes=i)).isoformat(),
            agent="test_agent",
            model="test_model",
            prompt_tokens=10,
            completion_tokens=5,
            duration_ms=200
        )
        counter.record(event)

    throughput = counter.get_throughput("1h")
    assert throughput > 0

def test_get_lifetime_stats(counter):
    # Add some events to the ledger for testing lifetime stats calculation
    for i in range(10):
        event = InferenceEvent(
            timestamp=(datetime.now() - timedelta(minutes=i)).isoformat(),
            agent="test_agent",
            model="test_model",
            prompt_tokens=10,
            completion_tokens=5,
            duration_ms=200
        )
        counter.record(event)

    lifetime_stats = counter.get_lifetime_stats()
    assert "total_tokens" in lifetime_stats
    assert "total_duration_ms" in lifetime_stats