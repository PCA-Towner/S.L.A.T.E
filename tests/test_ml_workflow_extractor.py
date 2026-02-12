# test_ml_workflow_extractor.py

import pytest
from pathlib import Path
from collections import Counter
from datetime import datetime
from slate.ml_workflow_extractor import load_events, extract_transition_patterns, extract_action_sequences, extract_temporal_patterns

@pytest.fixture
def sample_events():
    return [
        {"scene": "kitchen", "action": "open_fridge", "timestamp": "2022-01-01T12:00:00Z"},
        {"scene": "kitchen", "action": "take_apple", "timestamp": "2022-01-01T12:00:05Z"},
        {"scene": "living_room", "action": "watch_tv", "timestamp": "2022-01-01T13:00:00Z"},
    ]

def test_load_events(tmp_path):
    path = tmp_path / "events.jsonl"
    assert not path.exists()
    events = load_events(path)
    assert events == []

    data = '{"scene": "kitchen", "action": "open_fridge"}\n'
    path.write_text(data)
    events = load_events(path)
    assert len(events) == 1

def test_extract_transition_patterns(sample_events):
    patterns = extract_transition_patterns(sample_events)
    assert len(patterns) == 1
    assert patterns[0]["id"] == "trans_0"
    assert patterns[0]["start_scene"] == "kitchen"
    assert patterns[0]["next_scene"] == "living_room"

def test_extract_action_sequences(sample_events):
    sequences = extract_action_sequences(sample_events)
    assert len(sequences) == 1
    assert sequences[0]["id"] == "seq_0"
    assert sequences[0]["actions"] == ["open_fridge", "take_apple"]