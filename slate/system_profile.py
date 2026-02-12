#!/usr/bin/env python3
# Modified: 2026-02-10T22:00:00Z | Author: COPILOT | Change: Create system_profile.py — persistent hardware profile gen/load
"""
SLATE System Profile — Benchmark-Adaptive Hardware Configuration
================================================================
Generates and persists .slate_config/system_profile.json from actual hardware
detection and benchmarks. All downstream consumers (multi_runner, orchestrator,
gpu_manager, installer) load this profile instead of hardcoding assumptions.

Usage:
    python slate/system_profile.py                # Generate profile
    python slate/system_profile.py --load         # Load existing or generate
    python slate/system_profile.py --json         # JSON output
    python slate/system_profile.py --validate     # Validate current profile
"""

import logging
import argparse
import json
import os
import platform
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).parent.parent
PROFILE_DIR = WORKSPACE_ROOT / ".slate_config"
PROFILE_PATH = PROFILE_DIR / "system_profile.json"


@dataclass
class GPUProfile:
    """Single GPU hardware profile."""
    index: int = 0
    name: str = ""
    compute_capability: str = ""
    architecture: str = ""
    memory_total_mb: int = 0
    memory_free_mb: int = 0
    driver_version: str = ""
    cuda_version: str = ""


@dataclass
class SystemProfile:
    """Complete system hardware profile for SLATE runtime adaptation."""
    # Metadata
    generated_at: str = ""
    slate_version: str = "3.0.0"
    profile_version: str = "1.0.0"
    hostname: str = ""
    platform: str = ""
    
    # CPU
    cpu_name: str = ""
    cpu_cores_physical: int = 0
    cpu_cores_logical: int = 0
    cpu_arch: str = ""
    
    # Memory
    ram_total_gb: float = 0.0
    ram_available_gb: float = 0.0
    
    # Storage
    disk_total_gb: float = 0.0
    disk_free_gb: float = 0.0
    
    # GPU
    gpu_count: int = 0
    gpus: list = field(default_factory=list)
    total_vram_mb: int = 0
    gpu_driver: str = ""
    recommended_cuda: str = ""
    
    # Derived recommendations
    recommended_runners: int = 2
    recommended_parallel: int = 4
    recommended_quant: str = "q4_K_M"
    max_model_size_b: float = 0.0
    gpu_assignment: dict = field(default_factory=dict)

    # Modified: 2026-02-10T19:15:00-05:00 | Author: Claude Opus 4.6 | Change: Add mode + runner_benchmark for schema parity with hardware_optimizer
    # Mode (consumed by orchestrator, installer)
    mode: str = "cpu"  # "gpu" or "cpu"

    # Runner benchmark data (consumed by multi_runner)
    runner_benchmark: dict = field(default_factory=dict)

    # Benchmark scores (populated by step_benchmark)
    benchmark_score: float = 0.0
    benchmark_timestamp: str = ""

    # Capabilities
    capabilities: list = field(default_factory=list)


# GPU architecture mapping
GPU_ARCHITECTURES = {
    "12.0": "Blackwell", "8.9": "Ada Lovelace", "8.6": "Ampere",
    "8.0": "Ampere", "7.5": "Turing", "7.0": "Volta", "6.1": "Pascal",
}

CUDA_VERSIONS = {
    "Blackwell": "cu128", "Ada Lovelace": "cu124",
    "Ampere": "cu121", "Turing": "cu118",
}


def _parse_mem_mb(mem_str: str) -> int:
    """Parse nvidia-smi memory string like '16376 MiB' to MB int."""
    try:
        return int(mem_str.strip().replace("MiB", "").replace("MB", "").strip())
    except (ValueError, AttributeError):
        return 0


def detect_cpu() -> dict:
    """Detect CPU info."""
    info = {
        "name": platform.processor() or "Unknown",
        "cores_physical": os.cpu_count() or 1,
        "cores_logical": os.cpu_count() or 1,
        "arch": platform.machine(),
    }
    # Try to get better CPU name on Windows
    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["wmic", "cpu", "get", "Name", "/value"],
                capture_output=True, text=True, timeout=10,
            )
            for line in result.stdout.strip().split("\n"):
                if line.startswith("Name="):
                    info["name"] = line.split("=", 1)[1].strip()
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    # Try psutil for physical vs logical
    try:
        import psutil
        info["cores_physical"] = psutil.cpu_count(logical=False) or info["cores_physical"]
        info["cores_logical"] = psutil.cpu_count(logical=True) or info["cores_logical"]
    except ImportError:
        pass
    return info


def detect_memory() -> dict:
    """Detect system memory."""
    try:
        import psutil
        mem = psutil.virtual_memory()
        return {
            "total_gb": round(mem.total / (1024 ** 3), 1),
            "available_gb": round(mem.available / (1024 ** 3), 1),
        }
    except ImportError:
        return {"total_gb": 0.0, "available_gb": 0.0}


def detect_storage() -> dict:
    """Detect disk space for workspace drive."""
    try:
        import shutil
        usage = shutil.disk_usage(str(WORKSPACE_ROOT))
        return {
            "total_gb": round(usage.total / (1024 ** 3), 1),
            "free_gb": round(usage.free / (1024 ** 3), 1),
        }
    except Exception:
        return {"total_gb": 0.0, "free_gb": 0.0}


def detect_gpus() -> list[GPUProfile]:
    """Detect NVIDIA GPUs via nvidia-smi."""
    gpus = []
    try:
        result = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=index,name,compute_cap,memory.total,memory.free,driver_version",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                if not line.strip():
                    continue
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 6:
                    idx, name, cc, mem_total, mem_free, driver = parts[:6]
                    arch = GPU_ARCHITECTURES.get(cc, "Unknown")
                    gpus.append(GPUProfile(
                        index=int(idx),
                        name=name,
                        compute_capability=cc,
                        architecture=arch,
                        memory_total_mb=_parse_mem_mb(mem_total),
                        memory_free_mb=_parse_mem_mb(mem_free),
                        driver_version=driver,
                    ))
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return gpus


def compute_recommendations(profile: SystemProfile) -> None:
    """Compute adaptive recommendations based on detected hardware."""
    # Runner count: based on CPU cores and GPU count
    cores = profile.cpu_cores_logical
    gpu_count = profile.gpu_count
    
    if gpu_count >= 2:
        profile.recommended_runners = min(cores // 2, 19)  # Cap at 19
        profile.recommended_parallel = min(8, cores // 3)
    elif gpu_count == 1:
        profile.recommended_runners = min(cores // 3, 10)
        profile.recommended_parallel = min(4, cores // 4)
    else:
        profile.recommended_runners = min(cores // 4, 6)
        profile.recommended_parallel = min(2, cores // 6)
    
    profile.recommended_runners = max(2, profile.recommended_runners)
    profile.recommended_parallel = max(1, profile.recommended_parallel)
    
    # Model size: based on total VRAM
    total_vram_gb = profile.total_vram_mb / 1024
    if total_vram_gb >= 30:  # 2x16GB = ~32GB, but overhead
        profile.max_model_size_b = 34.0
        profile.recommended_quant = "q8_0"
    elif total_vram_gb >= 16:
        profile.max_model_size_b = 13.0
        profile.recommended_quant = "q4_K_M"
    elif total_vram_gb >= 8:
        profile.max_model_size_b = 7.0
        profile.recommended_quant = "q4_0"
    elif total_vram_gb >= 4:
        profile.max_model_size_b = 3.0
        profile.recommended_quant = "q4_0"
    else:
        profile.max_model_size_b = 1.0
        profile.recommended_quant = "q4_0"
    
    # GPU assignment (dual-GPU strategy)
    if gpu_count >= 2:
        profile.gpu_assignment = {
            "heavy_inference": 0,
            "quick_tasks": 1,
            "strategy": "split",
        }
    elif gpu_count == 1:
        profile.gpu_assignment = {
            "heavy_inference": 0,
            "quick_tasks": 0,
            "strategy": "shared",
        }
    else:
        profile.gpu_assignment = {"strategy": "cpu_only"}

    # Mode: consumed by orchestrator and installer
    profile.mode = "gpu" if gpu_count > 0 else "cpu"
    
    # CUDA recommendation
    if profile.gpus:
        arch = profile.gpus[0].architecture if isinstance(profile.gpus[0], GPUProfile) else profile.gpus[0].get("architecture", "")
        profile.recommended_cuda = CUDA_VERSIONS.get(arch, "cu121")
    
    # Capabilities
    caps = []
    if profile.gpu_count > 0:
        caps.append("gpu_inference")
    if profile.gpu_count >= 2:
        caps.append("dual_gpu")
    if profile.total_vram_mb >= 16384:
        caps.append("large_models")
    if profile.ram_total_gb >= 32:
        caps.append("large_context")
    if profile.cpu_cores_logical >= 16:
        caps.append("parallel_runners")
    caps.append("chromadb")
    caps.append("ollama")
    profile.capabilities = caps


def generate_profile() -> SystemProfile:
    """Generate a complete system profile from hardware detection."""
    profile = SystemProfile()
    profile.generated_at = datetime.now().isoformat()
    profile.hostname = platform.node()
    profile.platform = f"{platform.system()} {platform.release()}"
    
    # CPU
    cpu = detect_cpu()
    profile.cpu_name = cpu["name"]
    profile.cpu_cores_physical = cpu["cores_physical"]
    profile.cpu_cores_logical = cpu["cores_logical"]
    profile.cpu_arch = cpu["arch"]
    
    # Memory
    mem = detect_memory()
    profile.ram_total_gb = mem["total_gb"]
    profile.ram_available_gb = mem["available_gb"]
    
    # Storage
    disk = detect_storage()
    profile.disk_total_gb = disk["total_gb"]
    profile.disk_free_gb = disk["free_gb"]
    
    # GPUs
    gpus = detect_gpus()
    profile.gpu_count = len(gpus)
    profile.gpus = [asdict(g) for g in gpus]
    profile.total_vram_mb = sum(g.memory_total_mb for g in gpus)
    if gpus:
        profile.gpu_driver = gpus[0].driver_version
    
    # Compute adaptive recommendations
    compute_recommendations(profile)
    
    return profile


def save_profile(profile: SystemProfile) -> Path:
    """Save profile to .slate_config/system_profile.json."""
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    data = asdict(profile)
    with open(PROFILE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    return PROFILE_PATH


def load_profile() -> SystemProfile | None:
    """Load existing profile from disk. Returns None if not found."""
    if not PROFILE_PATH.exists():
        return None
    try:
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        profile = SystemProfile()
        for key, value in data.items():
            if hasattr(profile, key):
                setattr(profile, key, value)
        return profile
    except Exception:
        return None


def load_or_generate() -> SystemProfile:
    """Load existing profile or generate a new one."""
    profile = load_profile()
    if profile and profile.generated_at:
        return profile
    profile = generate_profile()
    save_profile(profile)
    return profile


def validate_profile(profile: SystemProfile) -> list[str]:
    """Validate a system profile for completeness."""
    issues = []
    if not profile.generated_at:
        issues.append("Profile has no generation timestamp")
    if profile.cpu_cores_logical == 0:
        issues.append("CPU core count is 0")
    if profile.ram_total_gb == 0:
        issues.append("RAM not detected")
    if profile.gpu_count > 0 and profile.total_vram_mb == 0:
        issues.append("GPUs detected but VRAM is 0")
    if not profile.capabilities:
        issues.append("No capabilities computed")
    if profile.recommended_runners < 2:
        issues.append("Recommended runners below minimum (2)")
    return issues


def print_profile(profile: SystemProfile) -> None:
    """Print human-readable profile summary."""
    print("\n" + "=" * 60)
    print("  S.L.A.T.E. System Profile")
    print("=" * 60)
    print(f"\n  Generated: {profile.generated_at}")
    print(f"  Host:      {profile.hostname} ({profile.platform})")
    print(f"\n  CPU:       {profile.cpu_name}")
    print(f"  Cores:     {profile.cpu_cores_physical}P / {profile.cpu_cores_logical}L")
    print(f"  RAM:       {profile.ram_available_gb}/{profile.ram_total_gb} GB free")
    print(f"  Disk:      {profile.disk_free_gb}/{profile.disk_total_gb} GB free")
    
    if profile.gpu_count > 0:
        print(f"\n  GPUs:      {profile.gpu_count} detected")
        gpu_list = profile.gpus
        for g in gpu_list:
            if isinstance(g, dict):
                print(f"    [{g['index']}] {g['name']} ({g['architecture']}, CC {g['compute_capability']})")
                print(f"        VRAM: {g['memory_free_mb']}/{g['memory_total_mb']} MB free")
            else:
                print(f"    [{g.index}] {g.name} ({g.architecture})")
        print(f"  Total VRAM:  {profile.total_vram_mb} MB")
        print(f"  Driver:      {profile.gpu_driver}")
        print(f"  CUDA:        {profile.recommended_cuda}")
    else:
        print("\n  GPUs:      None (CPU mode)")
    
    print(f"\n  Recommendations:")
    print(f"    Runners:       {profile.recommended_runners}")
    print(f"    Parallel:      {profile.recommended_parallel}")
    print(f"    Quantization:  {profile.recommended_quant}")
    print(f"    Max model:     {profile.max_model_size_b}B parameters")
    print(f"    GPU strategy:  {profile.gpu_assignment.get('strategy', 'N/A')}")
    
    print(f"\n  Capabilities:    {', '.join(profile.capabilities)}")
    
    if profile.benchmark_score > 0:
        print(f"\n  Benchmark:       {profile.benchmark_score} (at {profile.benchmark_timestamp})")
    
    print("\n" + "=" * 60 + "\n")


def main():
    parser = argparse.ArgumentParser(description="SLATE System Profile")
    parser.add_argument("--load", action="store_true", help="Load existing or generate")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--validate", action="store_true", help="Validate current profile")
    parser.add_argument("--regenerate", action="store_true", help="Force regenerate")
    args = parser.parse_args()
    
    if args.validate:
        profile = load_profile()
        if not profile:
            print("  No profile found. Run without --validate to generate.")
            return 1
        issues = validate_profile(profile)
        if issues:
            print(f"  Profile has {len(issues)} issue(s):")
            for issue in issues:
                print(f"    - {issue}")
            return 1
        print("  Profile is valid.")
        return 0
    
    if args.load and not args.regenerate:
        profile = load_or_generate()
    else:
        profile = generate_profile()
        save_profile(profile)
    
    if args.json:
        print(json.dumps(asdict(profile), indent=2, default=str))
    else:
        print_profile(profile)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
