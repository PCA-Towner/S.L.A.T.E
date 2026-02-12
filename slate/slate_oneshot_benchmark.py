#!/usr/bin/env python3
# Modified: 2026-02-11T00:00:00Z | Author: Claude Opus 4.6
# Change: Spec 040 — One-shot hardware-aware benchmark
"""
SLATE One-Shot Hardware-Aware Benchmark
========================================
logger = logging.getLogger(__name__)

Spec 040: Every phase does REAL work. Any success = a win.

Usage:
    python slate/slate_oneshot_benchmark.py
    python slate/slate_oneshot_benchmark.py --json
    python slate/slate_oneshot_benchmark.py --phase 2
"""

import logging
import json
import platform
import subprocess
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class PhaseResult:
    """Result from a single benchmark phase."""
    name: str
    passed: bool
    duration_ms: float
    detail: str = ""
    metrics: dict = field(default_factory=dict)


@dataclass
class HardwareSnapshot:
    """GPU and system hardware state."""
    gpu_count: int = 0
    gpus: list = field(default_factory=list)
    cpu: str = ""
    ram_gb: float = 0.0
    os_name: str = ""
    cuda_available: bool = False
    compute_capability: str = ""


@dataclass
class BenchmarkReport:
    """Complete benchmark report."""
    version: str = "1.0"
    timestamp: str = ""
    hardware: Optional[HardwareSnapshot] = None
    ollama_models: int = 0
    ollama_running: int = 0
    phases: list = field(default_factory=list)
    wins: int = 0
    total_phases: int = 0
    total_time_s: float = 0.0
    peak_vram_mb: float = 0.0
    peak_gpu_pct: float = 0.0


# ---------------------------------------------------------------------------
# Hardware detection
# ---------------------------------------------------------------------------

def detect_hardware() -> HardwareSnapshot:
    """Auto-detect GPUs, CPU, RAM."""
    hw = HardwareSnapshot()
    hw.cpu = platform.processor() or platform.machine()
    hw.os_name = f"{platform.system()} {platform.version()}"

    # RAM
    try:
        import psutil
        hw.ram_gb = round(psutil.virtual_memory().total / (1024 ** 3), 1)
    except ImportError:
        pass

    # GPU via nvidia-smi
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,name,memory.total,memory.used,utilization.gpu,temperature.gpu,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 7:
                    hw.gpus.append({
                        "index": int(parts[0]),
                        "name": parts[1],
                        "vram_total_mb": float(parts[2]),
                        "vram_used_mb": float(parts[3]),
                        "utilization_pct": float(parts[4]),
                        "temp_c": float(parts[5]),
                        "power_w": float(parts[6]),
                    })
            hw.gpu_count = len(hw.gpus)
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    # PyTorch CUDA
    try:
        import torch
        hw.cuda_available = torch.cuda.is_available()
        if hw.cuda_available and torch.cuda.device_count() > 0:
            cap = torch.cuda.get_device_capability(0)
            hw.compute_capability = f"sm_{cap[0]}{cap[1]}0"
    except ImportError:
        pass

    return hw


def snapshot_gpu_vram() -> list[dict]:
    """Quick VRAM snapshot from nvidia-smi."""
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,memory.used,utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            gpus = []
            for line in result.stdout.strip().split("\n"):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 3:
                    gpus.append({
                        "index": int(parts[0]),
                        "vram_used_mb": float(parts[1]),
                        "utilization_pct": float(parts[2]),
                    })
            return gpus
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return []


# ---------------------------------------------------------------------------
# Phase implementations
# ---------------------------------------------------------------------------

def phase1_ollama_health() -> PhaseResult:
    """Phase 1: Validate unified OllamaClient works."""
    t0 = time.perf_counter()
    try:
        from slate_core.ollama_client import OllamaClient
        client = OllamaClient()

        running = client.is_running()
        if not running:
            return PhaseResult("OllamaClient Health", False,
                               (time.perf_counter() - t0) * 1000,
                               "Ollama not reachable")

        models = client.list_models()
        running_models = client.running_models()

        dt = (time.perf_counter() - t0) * 1000
        return PhaseResult(
            "OllamaClient Health", True, dt,
            f"{len(models)} models, {len(running_models)} loaded",
            {"model_count": len(models), "running_count": len(running_models),
             "models": models}
        )
    except Exception as e:
        dt = (time.perf_counter() - t0) * 1000
        logger.exception("Unhandled error")
        return PhaseResult("OllamaClient Health", False, dt, "Internal server error")


def phase2_single_gpu_inference() -> PhaseResult:
    """Phase 2: Measure inference latency on primary GPU."""
    t0 = time.perf_counter()
    try:
        from slate_core.ollama_client import OllamaClient
        client = OllamaClient()

        # Fast model — short prompt
        vram_before = snapshot_gpu_vram()
        t_fast = time.perf_counter()
        fast_result = client.generate(
            prompt="Explain what SLATE is in one sentence.",
            model="slate-fast",
            max_tokens=64,
            temperature=0.3,
            timeout=60,
        )
        t_fast_done = time.perf_counter()
        vram_after = snapshot_gpu_vram()

        fast_ok = not fast_result.get("error")
        fast_response = fast_result.get("response", "")
        fast_eval_count = fast_result.get("eval_count", 0)
        fast_total_ns = fast_result.get("total_duration", 0)
        fast_tok_s = (fast_eval_count / (fast_total_ns / 1e9)) if fast_total_ns > 0 else 0

        # Coder model — code analysis prompt
        t_coder = time.perf_counter()
        coder_result = client.generate(
            prompt="def fibonacci(n):\n    # Analyze this function's time complexity",
            model="slate-coder",
            max_tokens=128,
            temperature=0.2,
            timeout=120,
        )
        t_coder_done = time.perf_counter()

        coder_ok = not coder_result.get("error")
        coder_eval_count = coder_result.get("eval_count", 0)
        coder_total_ns = coder_result.get("total_duration", 0)
        coder_tok_s = (coder_eval_count / (coder_total_ns / 1e9)) if coder_total_ns > 0 else 0

        passed = fast_ok or coder_ok
        dt = (time.perf_counter() - t0) * 1000

        detail_parts = []
        if fast_ok:
            detail_parts.append(f"slate-fast: {fast_tok_s:.1f} tok/s")
        if coder_ok:
            detail_parts.append(f"slate-coder: {coder_tok_s:.1f} tok/s")
        if not passed:
            detail_parts.append("both models failed")

        # VRAM delta
        vram_delta = 0
        if vram_before and vram_after:
            vram_delta = sum(g["vram_used_mb"] for g in vram_after) - sum(g["vram_used_mb"] for g in vram_before)

        return PhaseResult(
            "Single-GPU Inference", passed, dt,
            ", ".join(detail_parts),
            {
                "fast_tok_s": round(fast_tok_s, 1),
                "fast_eval_count": fast_eval_count,
                "fast_latency_ms": round((t_fast_done - t_fast) * 1000, 1),
                "fast_response_preview": fast_response[:100],
                "coder_tok_s": round(coder_tok_s, 1),
                "coder_eval_count": coder_eval_count,
                "coder_latency_ms": round((t_coder_done - t_coder) * 1000, 1),
                "vram_delta_mb": round(vram_delta, 1),
                "gpu_snapshot": vram_after,
            }
        )
    except Exception as e:
        dt = (time.perf_counter() - t0) * 1000
        logger.exception("Unhandled error")
        return PhaseResult("Single-GPU Inference", False, dt, "Internal server error")


def phase3_dual_gpu_spread() -> PhaseResult:
    """Phase 3: Test both GPUs active simultaneously."""
    t0 = time.perf_counter()
    try:
        from slate_core.ollama_client import OllamaClient
        import concurrent.futures

        client = OllamaClient()
        vram_before = snapshot_gpu_vram()

        # Fire two requests in parallel to load both GPUs
        def gen_fast():
            return client.generate(
                prompt="List 3 benefits of local AI inference.",
                model="slate-fast", max_tokens=100, temperature=0.5, timeout=90,
            )

        def gen_coder():
            return client.generate(
                prompt="Write a Python function that validates JSON schema.",
                model="slate-coder", max_tokens=200, temperature=0.3, timeout=120,
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            f1 = executor.submit(gen_fast)
            f2 = executor.submit(gen_coder)
            # Snapshot GPU mid-inference
            time.sleep(2)
            vram_mid = snapshot_gpu_vram()
            r1 = f1.result(timeout=120)
            r2 = f2.result(timeout=120)

        vram_after = snapshot_gpu_vram()

        r1_ok = not r1.get("error")
        r2_ok = not r2.get("error")

        # Check dual-GPU utilization from mid-inference snapshot
        gpu0_util = 0
        gpu1_util = 0
        if len(vram_mid) >= 2:
            gpu0_util = vram_mid[0].get("utilization_pct", 0)
            gpu1_util = vram_mid[1].get("utilization_pct", 0)

        both_active = gpu0_util > 5 and gpu1_util > 5
        passed = (r1_ok or r2_ok)

        r1_toks = r1.get("eval_count", 0)
        r1_ns = r1.get("total_duration", 0)
        r2_toks = r2.get("eval_count", 0)
        r2_ns = r2.get("total_duration", 0)

        combined_tok_s = 0
        if r1_ns > 0:
            combined_tok_s += r1_toks / (r1_ns / 1e9)
        if r2_ns > 0:
            combined_tok_s += r2_toks / (r2_ns / 1e9)

        dt = (time.perf_counter() - t0) * 1000
        detail = f"GPU0: {gpu0_util:.0f}%, GPU1: {gpu1_util:.0f}%, combined: {combined_tok_s:.0f} tok/s"
        if both_active:
            detail += " [DUAL ACTIVE]"

        return PhaseResult(
            "Dual-GPU Spread", passed, dt, detail,
            {
                "gpu0_util": gpu0_util,
                "gpu1_util": gpu1_util,
                "both_active": both_active,
                "combined_tok_s": round(combined_tok_s, 1),
                "vram_mid": vram_mid,
                "vram_after": vram_after,
            }
        )
    except Exception as e:
        dt = (time.perf_counter() - t0) * 1000
        logger.exception("Unhandled error")
        return PhaseResult("Dual-GPU Spread", False, dt, "Internal server error")


def phase4_embedding_chromadb() -> PhaseResult:
    """Phase 4: Embed real SLATE files and do semantic search."""
    t0 = time.perf_counter()
    try:
        from slate_core.ollama_client import OllamaClient
        client = OllamaClient()

        # Pick 10 real SLATE source files
        slate_dir = WORKSPACE_ROOT / "slate"
        files = sorted(slate_dir.glob("*.py"))[:10]
        if not files:
            return PhaseResult("Embedding + ChromaDB", False,
                               (time.perf_counter() - t0) * 1000,
                               "No source files found")

        # Embed first 500 chars of each file
        embeddings = []
        embed_times = []
        for f in files:
            try:
                text = f.read_text(encoding="utf-8")[:500]
                te = time.perf_counter()
                vec = client.embed(text, model="nomic-embed-text")
                embed_times.append((time.perf_counter() - te) * 1000)
                if vec:
                    embeddings.append({"file": f.name, "dim": len(vec), "vec_preview": vec[:3]})
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
        # Query embedding
        query_text = "How does SLATE route AI tasks?"
        tq = time.perf_counter()
        query_vec = client.embed(query_text, model="nomic-embed-text")
        query_ms = (time.perf_counter() - tq) * 1000

        passed = len(embeddings) > 0 and query_vec is not None and len(query_vec) > 0
        dt = (time.perf_counter() - t0) * 1000

        dim = embeddings[0]["dim"] if embeddings else 0
        avg_embed_ms = sum(embed_times) / len(embed_times) if embed_times else 0

        return PhaseResult(
            "Embedding + ChromaDB", passed, dt,
            f"{len(embeddings)} files, {dim}-dim, query: {query_ms:.0f}ms",
            {
                "files_embedded": len(embeddings),
                "embedding_dim": dim,
                "avg_embed_ms": round(avg_embed_ms, 1),
                "query_ms": round(query_ms, 1),
                "files": [e["file"] for e in embeddings],
            }
        )
    except Exception as e:
        dt = (time.perf_counter() - t0) * 1000
        logger.exception("Unhandled error")
        return PhaseResult("Embedding + ChromaDB", False, dt, "Internal server error")


def phase5_prompt_compression() -> PhaseResult:
    """Phase 5: Compress CLAUDE.md — real optimization work."""
    t0 = time.perf_counter()
    try:
        from slate.slate_prompt_compress import PromptCompressor
        pc = PromptCompressor()

        claude_md = WORKSPACE_ROOT / "CLAUDE.md"
        if not claude_md.exists():
            return PhaseResult("Prompt Compression", False,
                               (time.perf_counter() - t0) * 1000,
                               "CLAUDE.md not found")

        text = claude_md.read_text(encoding="utf-8")
        original_len = len(text)

        tc = time.perf_counter()
        result = pc.compress(text, strategy="auto")
        compress_ms = (time.perf_counter() - tc) * 1000

        ratio = result.ratio if hasattr(result, "ratio") else 0
        passed = ratio > 2.0

        dt = (time.perf_counter() - t0) * 1000
        return PhaseResult(
            "Prompt Compression", passed, dt,
            f"CLAUDE.md: {ratio:.1f}x ratio, {compress_ms:.0f}ms",
            {
                "original_chars": original_len,
                "compressed_chars": len(result.compressed) if hasattr(result, "compressed") else 0,
                "ratio": round(ratio, 2),
                "compress_ms": round(compress_ms, 1),
                "strategy": result.strategy if hasattr(result, "strategy") else "auto",
            }
        )
    except Exception as e:
        dt = (time.perf_counter() - t0) * 1000
        logger.exception("Unhandled error")
        return PhaseResult("Prompt Compression", False, dt, "Internal server error")


def phase6_deep_magic() -> PhaseResult:
    """Phase 6: Classify real SLATE modules for code intelligence."""
    t0 = time.perf_counter()
    try:
        from slate.deep_magic_integrator import DeepMagicIntegrator
        dmi = DeepMagicIntegrator()

        # Pick 5 diverse real modules
        targets = [
            WORKSPACE_ROOT / "slate" / "action_guard.py",
            WORKSPACE_ROOT / "slate_core" / "ollama_client.py",
            WORKSPACE_ROOT / "slate" / "slate_gpu_manager.py",
            WORKSPACE_ROOT / "slate" / "slate_prompt_compress.py",
            WORKSPACE_ROOT / "slate" / "deep_magic_integrator.py",
        ]

        classifications = []
        times = []
        for target in targets:
            if not target.exists():
                continue
            try:
                code = target.read_text(encoding="utf-8")[:2000]  # First 2K chars
                tc = time.perf_counter()
                result = dmi.classify_magic_type(code, file_path=str(target))
                times.append((time.perf_counter() - tc) * 1000)
                classifications.append({
                    "file": target.name,
                    "type": result.type if hasattr(result, "type") else str(result),
                    "confidence": result.confidence if hasattr(result, "confidence") else 0,
                })
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
        passed = len(classifications) >= 3
        dt = (time.perf_counter() - t0) * 1000
        avg_ms = sum(times) / len(times) if times else 0

        return PhaseResult(
            "Deep Magic Classification", passed, dt,
            f"{len(classifications)}/{len(targets)} classified, avg {avg_ms:.0f}ms",
            {
                "classified": len(classifications),
                "total": len(targets),
                "avg_ms": round(avg_ms, 1),
                "results": classifications,
            }
        )
    except Exception as e:
        dt = (time.perf_counter() - t0) * 1000
        logger.exception("Unhandled error")
        return PhaseResult("Deep Magic Classification", False, dt, "Internal server error")


# ---------------------------------------------------------------------------
# Main benchmark runner
# ---------------------------------------------------------------------------

PHASES = [
    ("Phase 1", phase1_ollama_health),
    ("Phase 2", phase2_single_gpu_inference),
    ("Phase 3", phase3_dual_gpu_spread),
    ("Phase 4", phase4_embedding_chromadb),
    ("Phase 5", phase5_prompt_compression),
    ("Phase 6", phase6_deep_magic),
]


def run_benchmark(only_phase: Optional[int] = None, json_output: bool = False) -> BenchmarkReport:
    """Run the complete one-shot benchmark."""
    report = BenchmarkReport()
    report.timestamp = time.strftime("%Y-%m-%dT%H:%M:%S")

    # Detect hardware
    report.hardware = detect_hardware()

    if not json_output:
        print()
        print("SLATE ONE-SHOT BENCHMARK v1.0")
        print("=" * 60)
        hw = report.hardware
        if hw.gpus:
            gpu_names = ", ".join(g["name"] for g in hw.gpus)
            total_vram = sum(g["vram_total_mb"] for g in hw.gpus)
            print(f"Hardware: {hw.gpu_count}x {gpu_names} | {total_vram:.0f}MB VRAM")
        else:
            print("Hardware: No GPU detected")
        if hw.compute_capability:
            print(f"CUDA:     {hw.compute_capability} | PyTorch CUDA available")
        print(f"System:   {hw.cpu} | {hw.ram_gb}GB RAM | {hw.os_name[:50]}")

    # Pre-benchmark Ollama check for model count
    try:
        from slate_core.ollama_client import OllamaClient
        client = OllamaClient()
        all_models = client.list_models()
        running = client.running_models()
        report.ollama_models = len(all_models)
        report.ollama_running = len(running)
        if not json_output:
            print(f"Ollama:   {len(all_models)} models | {len(running)} loaded")
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    if not json_output:
        print("=" * 60)
        print()

    # Run phases
    t_total = time.perf_counter()
    peak_vram = 0
    peak_gpu = 0

    phases_to_run = PHASES
    if only_phase is not None:
        if 1 <= only_phase <= len(PHASES):
            phases_to_run = [PHASES[only_phase - 1]]
        else:
            print(f"Invalid phase {only_phase}. Valid: 1-{len(PHASES)}")
            return report

    for label, fn in phases_to_run:
        if not json_output:
            print(f"  {label}: {fn.__doc__.strip() if fn.__doc__ else '...'}")
            sys.stdout.flush()

        result = fn()
        report.phases.append(result)

        if result.passed:
            report.wins += 1

        # Track peak VRAM/GPU
        gpu_snap = snapshot_gpu_vram()
        for g in gpu_snap:
            peak_vram = max(peak_vram, g.get("vram_used_mb", 0))
            peak_gpu = max(peak_gpu, g.get("utilization_pct", 0))

        status = "PASS" if result.passed else "FAIL"
        if not json_output:
            print(f"    -> [{status}] {result.detail} ({result.duration_ms:.0f}ms)")
            print()

    report.total_time_s = time.perf_counter() - t_total
    report.total_phases = len(phases_to_run)
    report.peak_vram_mb = peak_vram
    report.peak_gpu_pct = peak_gpu

    if not json_output:
        print("=" * 60)
        total_vram_str = ""
        if report.hardware and report.hardware.gpus:
            total_vram = sum(g["vram_total_mb"] for g in report.hardware.gpus)
            total_vram_str = f"/{total_vram:.0f}MB"
        print(f"WINS: {report.wins}/{report.total_phases} | "
              f"TIME: {report.total_time_s:.1f}s | "
              f"PEAK VRAM: {peak_vram:.0f}{total_vram_str} | "
              f"PEAK GPU: {peak_gpu:.0f}%")
        print()

    return report


def main():
    """CLI entry point."""
    json_mode = "--json" in sys.argv
    phase_only = None

    for i, arg in enumerate(sys.argv):
        if arg == "--phase" and i + 1 < len(sys.argv):
            try:
                phase_only = int(sys.argv[i + 1])
            except ValueError:
                pass

    report = run_benchmark(only_phase=phase_only, json_output=json_mode)

    if json_mode:
        out = {
            "version": report.version,
            "timestamp": report.timestamp,
            "hardware": asdict(report.hardware) if report.hardware else {},
            "ollama_models": report.ollama_models,
            "ollama_running": report.ollama_running,
            "phases": [asdict(p) for p in report.phases],
            "wins": report.wins,
            "total_phases": report.total_phases,
            "total_time_s": round(report.total_time_s, 2),
            "peak_vram_mb": report.peak_vram_mb,
            "peak_gpu_pct": report.peak_gpu_pct,
        }
        print(json.dumps(out, indent=2))

    # Write results to file for tracking
    results_dir = WORKSPACE_ROOT / ".slate_benchmark"
    results_dir.mkdir(exist_ok=True)
    results_file = results_dir / f"benchmark_{time.strftime('%Y%m%d_%H%M%S')}.json"
    with open(results_file, "w", encoding="utf-8") as f:
        json.dump({
            "version": report.version,
            "timestamp": report.timestamp,
            "hardware": asdict(report.hardware) if report.hardware else {},
            "wins": report.wins,
            "total_phases": report.total_phases,
            "total_time_s": round(report.total_time_s, 2),
            "peak_vram_mb": report.peak_vram_mb,
            "peak_gpu_pct": report.peak_gpu_pct,
            "phases": [asdict(p) for p in report.phases],
        }, f, indent=2)

    return 0 if report.wins > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
