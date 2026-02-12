# test_system_profile.py

import pytest
from slate.system_profile import SystemProfile, GPUProfile, _parse_mem_mb

def test_gpu_profile_init():
    gpu = GPUProfile()
    assert gpu.index == 0
    assert gpu.name == ""
    assert gpu.compute_capability == ""
    assert gpu.architecture == ""
    assert gpu.memory_total_mb == 0
    assert gpu.memory_free_mb == 0
    assert gpu.driver_version == ""
    assert gpu.cuda_version == ""

def test_parse_mem_mb():
    assert _parse_mem_mb("16376 MiB") == 16376
    assert _parse_mem_mb("8192 MB") == 8192
    assert _parse_mem_mb("Unknown") == 0

def test_system_profile_init():
    sp = SystemProfile()
    assert sp.generated_at == ""
    assert sp.slate_version == "3.0.0"
    assert sp.profile_version == "1.0.0"
    assert sp.hostname == ""
    assert sp.platform == ""
    assert sp.ram_total_gb == 0.0
    assert sp.ram_available_gb == 0.0
    assert sp.disk_total_gb == 0.0
    assert sp.disk_free_gb == 0.0
    assert sp.runner_benchmark == {}
    assert sp.capabilities == []