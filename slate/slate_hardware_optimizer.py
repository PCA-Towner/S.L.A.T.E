#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════════════════════
# CELL: slate_hardware_optimizer [python]
# Author: COPILOT | Created: 2026-02-06T00:30:00Z
# Purpose: GPU detection and PyTorch optimization
# ═══════════════════════════════════════════════════════════════════════════════
"""
logger = logging.getLogger(__name__)

SLATE Hardware Optimizer - Automatic GPU detection and PyTorch optimization.

Usage:
    python slate/slate_hardware_optimizer.py
    python slate/slate_hardware_optimizer.py --optimize
    python slate/slate_hardware_optimizer.py --install-pytorch
"""

import logging
import argparse
import json
from typing import Optional
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# Modified: 2026-02-10T18:40:00-05:00 | Author: Gemini | Change: Add system profile persistence
# AI contributors: Add date/time + marker when modifying this file.

WORKSPACE_ROOT = Path(__file__).parent.parent
PROFILE_PATH = WORKSPACE_ROOT / ".slate_config" / "system_profile.json"

GPU_ARCHITECTURES = {
    "12.0": "Blackwell", "8.9": "Ada Lovelace", "8.6": "Ampere",
    "8.0": "Ampere", "7.5": "Turing", "7.0": "Volta", "6.1": "Pascal",
}

CUDA_VERSIONS = {
    "Blackwell": "cu128", "Ada Lovelace": "cu124",
    "Ampere": "cu121", "Turing": "cu118",
}

@dataclass
class GPUInfo:
    name: str
    compute_capability: str
    architecture: str
    memory_total: str
    memory_free: str
    index: int

def detect_gpus():
    gpus = []
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,name,compute_cap,memory.total,memory.free", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                if line.strip():
                    parts = [p.strip() for p in line.split(",")]
                    if len(parts) >= 5:
                        idx, name, cc, mem_total, mem_free = parts[:5]
                        arch = GPU_ARCHITECTURES.get(cc, "Unknown")
                        gpus.append(GPUInfo(name, cc, arch, mem_total, mem_free, int(idx)))
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return gpus

def get_pytorch_info():
    # Modified: 2026-02-10T12:10:00Z | Author: COPILOT | Change: Handle broken/namespace-only torch installs
    try:
        import torch
        version = getattr(torch, '__version__', None)
        if version is None:
            return {"installed": False, "error": "torch namespace only"}
        try:
            cuda_avail = torch.cuda.is_available()
            cuda_ver = torch.version.cuda
        except AttributeError:
            cuda_avail = False
            cuda_ver = None
        return {"installed": True, "version": version,
                "cuda_available": cuda_avail,
                "cuda_version": cuda_ver}
    except ImportError:
        return {"installed": False}
    except Exception as e:
        logger.exception("Unhandled error")
        return {"installed": False, "error": "Internal server error"}

def get_optimization_config(gpus):
    if not gpus:
        return {"mode": "cpu", "optimizations": ["AVX2"]}
    gpu = gpus[0]
    config = {"mode": "gpu", "gpu_count": len(gpus), "architecture": gpu.architecture,
              "compute_capability": gpu.compute_capability, "optimizations": []}
    if gpu.architecture == "Blackwell":
        config["optimizations"] = ["torch.compile", "TF32", "BF16", "Flash Attention 2", "CUDA Graphs"]
        config["recommended_cuda"] = "12.8"
    elif gpu.architecture == "Ada Lovelace":
        config["optimizations"] = ["torch.compile", "TF32", "BF16", "Flash Attention", "CUDA Graphs"]
        config["recommended_cuda"] = "12.4"
    elif gpu.architecture == "Ampere":
        config["optimizations"] = ["torch.compile", "TF32", "BF16", "Flash Attention"]
        config["recommended_cuda"] = "12.1"
    elif gpu.architecture == "Turing":
        config["optimizations"] = ["FP16", "Flash Attention"]
        config["recommended_cuda"] = "11.8"
    return config

def get_pytorch_install_command(config):
    arch = config.get("architecture", "Unknown")
    cuda_suffix = CUDA_VERSIONS.get(arch, "cu121")
    return f"pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/{cuda_suffix}"

def print_status(gpus, pytorch, config):
    print("\n" + "=" * 60)
    print("  S.L.A.T.E. Hardware Optimizer")
    print("=" * 60 + "\n")
    if gpus:
        print(f"  GPUs: {len(gpus)} detected")
        for gpu in gpus:
            print(f"    [{gpu.index}] {gpu.name} ({gpu.architecture}, CC {gpu.compute_capability})")
            print(f"        Memory: {gpu.memory_free} free / {gpu.memory_total}")
    else:
        print("  GPUs: None detected (CPU mode)")
    print()
    if pytorch.get("installed"):
        cuda_status = f"CUDA {pytorch['cuda_version']}" if pytorch.get("cuda_available") else "CPU-only"
        print(f"  PyTorch: {pytorch['version']} ({cuda_status})")
    else:
        print("  PyTorch: Not installed")
    print("\n  Optimizations:")
    for opt in config.get("optimizations", []):
        print(f"    - {opt}")
    if gpus and pytorch.get("installed") and not pytorch.get("cuda_available"):
        print(f"\n  To enable GPU: {get_pytorch_install_command(config)}")
    print("\n" + "=" * 60 + "\n")


# ─── System Profile Persistence ─────────────────────────────────────────────
# Modified: 2026-02-10T18:40:00-05:00 | Author: Gemini | Change: New persistent system profile
# AI contributors: Add date/time + marker when modifying this section.

def generate_system_profile(workspace: Optional[Path] = None) -> dict:
    """Generate and persist a comprehensive system profile to .slate_config/system_profile.json.

    Combines GPU detection, PyTorch info, optimization config, CPU/RAM stats,
    and runner benchmark data into a single canonical profile. Downstream
    consumers (orchestrator, multi-runner) load this instead of re-detecting.
    """
    ws = workspace or WORKSPACE_ROOT
    profile_path = ws / ".slate_config" / "system_profile.json"

    # Gather hardware info
    gpus = detect_gpus()
    pytorch = get_pytorch_info()
    config = get_optimization_config(gpus)

    # CPU / RAM
    cpu_cores = os.cpu_count() or 4
    try:
        import psutil  # type: ignore[import-untyped]
        mem = psutil.virtual_memory()
        ram_total_mb = mem.total // (1024 * 1024)
        ram_free_mb = mem.available // (1024 * 1024)
    except ImportError:
        ram_total_mb = 32768
        ram_free_mb = 16384

    # Runner benchmark (if available)
    runner_data = {}
    try:
        from slate.slate_runner_benchmark import RunnerBenchmark
        bench = RunnerBenchmark()
        runner_data = bench.benchmark_all()
    except Exception:
        runner_data = {"error": "runner benchmark unavailable"}

    # Determine quant level from architecture
    arch = config.get("architecture", "Unknown")
    if arch in ("Blackwell", "Ada Lovelace", "Ampere"):
        quant_level = "bf16"
    elif arch == "Turing":
        quant_level = "fp16"
    else:
        quant_level = "fp32"

    profile = {
        "generated_at": datetime.now().astimezone().isoformat(),
        "cpu_cores": cpu_cores,
        "ram_total_mb": ram_total_mb,
        "ram_free_mb": ram_free_mb,
        "gpu_count": len(gpus),
        "gpus": [
            {
                "name": g.name,
                "architecture": g.architecture,
                "compute_capability": g.compute_capability,
                "memory_total": g.memory_total,
                "memory_free": g.memory_free,
                "index": g.index,
            }
            for g in gpus
        ],
        "pytorch": pytorch,
        "optimizations": config.get("optimizations", []),
        "recommended_cuda": config.get("recommended_cuda"),
        "mode": config.get("mode", "cpu"),
        "quant_level": quant_level,
        "fallback_mode": "cpu",
        "runner_strategy": runner_data.get("optimal", {}).get("strategy", "unknown"),
        "recommended_runners": runner_data.get("optimal", {}).get("total_runners", 2),
        "runner_benchmark": runner_data,
    }

    # Persist
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    with open(profile_path, "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)

    return profile


def load_system_profile(workspace: Optional[Path] = None, max_age_hours: float = 24.0) -> dict | None:
    """Load system profile from .slate_config/system_profile.json.

    Args:
        workspace: Workspace root. Defaults to auto-detect.
        max_age_hours: Maximum age in hours before profile is considered stale.
            Pass 0 to skip staleness check.

    Returns:
        Profile dict if found and fresh, None if missing or stale.
    """
    ws = workspace or WORKSPACE_ROOT
    profile_path = ws / ".slate_config" / "system_profile.json"

    if not profile_path.exists():
        return None

    try:
        with open(profile_path, "r", encoding="utf-8") as f:
            profile: dict = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None

    # Check staleness
    if max_age_hours > 0:
        generated_at = profile.get("generated_at")
        if generated_at:
            try:
                gen_time = datetime.fromisoformat(generated_at)
                age_hours = (datetime.now().astimezone() - gen_time).total_seconds() / 3600
                if age_hours > max_age_hours:
                    return None  # Stale
            except (ValueError, TypeError):
                pass  # Can't parse, treat as fresh

    return profile


def main():
    parser = argparse.ArgumentParser(description="SLATE Hardware Optimizer")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--optimize", action="store_true")
    parser.add_argument("--install-pytorch", action="store_true")
    # Modified: 2026-02-10T18:40:00-05:00 | Author: Gemini | Change: Add --generate-profile CLI arg
    parser.add_argument("--generate-profile", action="store_true",
                        help="Generate and save .slate_config/system_profile.json")
    args = parser.parse_args()

    if args.generate_profile:
        profile = generate_system_profile()
        print(json.dumps(profile, indent=2))
        return 0

    gpus = detect_gpus()
    pytorch = get_pytorch_info()
    config = get_optimization_config(gpus)
    if args.json:
        print(json.dumps({"gpus": [vars(g) for g in gpus], "pytorch": pytorch, "config": config}, indent=2))
    elif args.install_pytorch:
        print(get_pytorch_install_command(config))
    else:
        print_status(gpus, pytorch, config)
    return 0

if __name__ == "__main__":
    sys.exit(main())
