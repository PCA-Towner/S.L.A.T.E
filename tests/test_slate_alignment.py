# test_slate_alignment.py

import pytest
from slate.slate_alignment import (
    DOCKER_CRITICAL_FILES,
    MORPH_LEVELS,
)

def test_docker_critical_files():
    assert len(DOCKER_CRITICAL_FILES) > 0
    assert "agents/slate_dashboard_server.py" in DOCKER_CRITICAL_FILES

def test_morph_levels_keys():
    assert set(MORPH_LEVELS.keys()) == {"locked", "conservative", "aggressive"}

def test_morph_levels_values():
    assert MORPH_LEVELS["locked"]["max_drift_files"] == 0
    assert MORPH_LEVELS["conservative"]["max_drift_files"] == 5
    assert MORPH_LEVELS["aggressive"]["auto_update"] is False