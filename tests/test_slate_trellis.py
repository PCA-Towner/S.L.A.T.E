# tests/test_slate_trellis.py

import pytest
from slate.slate_trellis import TrellisServiceStatus, GenerationRequest, DEFAULT_CONFIG, SUPPORTED_FORMATS

def test_TrellisServiceStatus_to_dict():
    status = TrellisServiceStatus(available=True, endpoint="http://test:8086", version="1.0")
    assert status.to_dict() == {
        "available": True,
        "endpoint": "http://test:8086",
        "version": "1.0",
        "gpu": {"name": "", "memory_mb": 0},
        "model_loaded": False,
        "low_vram_mode": True,
        "resolution": 512,
        "uptime_seconds": 0.0,
        "error": ""
    }

def test_GenerationRequest_init():
    request = GenerationRequest("test_image.png", resolution=1024, output_format="glTF")
    assert request.image_path == "test_image.png"
    assert request.resolution == 1024
    assert request.output_format == "glTF"

def test_DEFAULT_CONFIG():
    assert DEFAULT_CONFIG["resolution"] == 512
    assert DEFAULT_CONFIG["low_vram"] is True
    assert DEFAULT_CONFIG["output_format"] == "glb"
    assert DEFAULT_CONFIG["seed"] == 42

def test_SUPPORTED_FORMATS():
    assert SUPPORTED_FORMATS == {".png", ".jpg", ".jpeg", ".webp", ".bmp"}