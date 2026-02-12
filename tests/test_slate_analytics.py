# Modified: 2026-02-15T18:30:00-05:00 | Author: Gemini (Antigravity)

import pytest
from slate_coder import dev_SYSTEM

def test_system_label():
    assert dev_SYSTEM["label"] == "SLATE v3.0.0-stable dev Reference System"

def test_gpu_count():
    assert len(dev_SYSTEM["hardware"]["gpu"]) == 2

def test_total_vram():
    assert dev_SYSTEM["hardware"]["total_vram_gb"] == 32