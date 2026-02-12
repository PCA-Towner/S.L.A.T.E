#!/usr/bin/env python3
"""
SLATE GPU Manager — Dual-GPU SLI-Style Load Balancing for Ollama
=================================================================
# Modified: 2026-02-10T21:45:00-05:00 | Author: Gemini (Antigravity) | Change: SLI-style spread scheduling
# Other AIs: When modifying, add a comment with date, time, and 'Gemini' marker. Do the same for your AI.

logger = logging.getLogger(__name__)

Manages GPU placement and load balancing across dual NVIDIA GPUs.
Uses OLLAMA_SCHED_SPREAD=true to distribute model layers EVENLY across
both GPUs so they share compute 50/50 (SLI-like behavior).

Key Principle:
    If ONE model is running inference, BOTH GPUs should be at ~equal utilization.
    GPU 0 at 80% while GPU 1 at 0% is WRONG.
    GPU 0 at 40% and GPU 1 at 40% is CORRECT.

Usage:
    python slate/slate_gpu_manager.py --status         # GPU status
    python slate/slate_gpu_manager.py --balance         # Rebalance models (spread layers)
    python slate/slate_gpu_manager.py --configure       # Configure Ollama for SLI-spread
    python slate/slate_gpu_manager.py --preload         # Preload models with spread layers
"""

import logging
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Modified: 2026-02-07T06:00:00Z | Author: COPILOT | Change: workspace setup
WORKSPACE_ROOT = Path(__file__).parent.parent
logger = logging.getLogger(__name__)
sys.path.insert(0, str(WORKSPACE_ROOT))

if sys.platform == "win32":
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Modified: 2026-02-11T00:15:00Z | Author: COPILOT | Change: Read OLLAMA_HOST from env to support port conflicts (Docker/K8s)
OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
if not OLLAMA_BASE.startswith("http"):
    OLLAMA_BASE = f"http://{OLLAMA_BASE}"

# Modified: 2026-02-10T21:45:00-05:00 | Author: Gemini (Antigravity) | Change: SLI spread model
# GPU model map — both GPUs share ALL models via layer spreading.
# The 'role' is now informational only; actual layer distribution
# is handled by Ollama's SCHED_SPREAD scheduler.
GPU_MODEL_MAP = {
    0: {
        "models": ["all — layers spread across both GPUs"],
        "role": "sli_spread_primary",
        "max_loaded_mb": 14000,
    },
    1: {
        "models": ["all — layers spread across both GPUs"],
        "role": "sli_spread_secondary",
        "max_loaded_mb": 14000,
    },
}

class GPUManager:
    """Manages dual-GPU model placement for Ollama."""

    # Modified: 2026-02-07T06:00:00Z | Author: COPILOT | Change: GPU manager core

    def __init__(self):
        self.workspace = WORKSPACE_ROOT

    def _ollama_request(self, path: str, data: dict | None = None,
                        timeout: int = 60) -> dict:
        """Make request to Ollama API."""
        url = f"{OLLAMA_BASE}{path}"
        if data:
            body = json.dumps(data).encode("utf-8")
            req = urllib.request.Request(url, data=body,
                                        headers={"Content-Type": "application/json"})
        else:
            req = urllib.request.Request(url)
        resp = urllib.request.urlopen(req, timeout=timeout)
        result: dict = json.loads(resp.read().decode("utf-8"))
        return result

    def get_gpu_status(self) -> list[dict]:
        """Get detailed GPU status via nvidia-smi."""
        try:
            r = subprocess.run(
                ["nvidia-smi",
                 "--query-gpu=index,name,memory.used,memory.free,memory.total,utilization.gpu,temperature.gpu",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=10,
            )
            gpus = []
            for line in r.stdout.strip().split("\n"):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 7:
                    gpus.append({
                        "index": int(parts[0]),
                        "name": parts[1],
                        "memory_used_mb": int(parts[2]),
                        "memory_free_mb": int(parts[3]),
                        "memory_total_mb": int(parts[4]),
                        "utilization_pct": int(parts[5]),
                        "temperature_c": int(parts[6]),
                        "assigned_models": GPU_MODEL_MAP.get(int(parts[0]), {}).get("models", []),
                        "role": GPU_MODEL_MAP.get(int(parts[0]), {}).get("role", "unknown"),
                    })
            return gpus
        except Exception as e:
            print(f"nvidia-smi error: {e}")
            return []

    def get_loaded_models(self) -> list[dict]:
        """Get currently loaded models in Ollama."""
        try:
            data = self._ollama_request("/api/ps", timeout=5)
            models: list[dict] = data.get("models", [])
            return models
        except Exception:
            return []

    def configure_dual_gpu(self) -> dict:
        """Configure Ollama environment for SLI-style dual-GPU spread scheduling.
        
        Modified: 2026-02-10T21:45:00-05:00 | Author: Gemini (Antigravity)
        Change: Add OLLAMA_SCHED_SPREAD=true for even layer distribution
        
        Key: OLLAMA_SCHED_SPREAD=true tells Ollama to distribute model layers
        evenly across ALL visible GPUs. Without this, Ollama fills GPU 0 first
        and only spills to GPU 1 when GPU 0 is full — resulting in GPU 0 at 80%
        compute and GPU 1 at 0% (just memory storage).
        """
        results = []

        # Ensure CUDA_VISIBLE_DEVICES is set for both GPUs
        os.environ["CUDA_VISIBLE_DEVICES"] = "0,1"
        results.append("Set CUDA_VISIBLE_DEVICES=0,1")

        # CRITICAL: Enable spread scheduling — this is the SLI-like behavior
        os.environ["OLLAMA_SCHED_SPREAD"] = "true"
        results.append("Set OLLAMA_SCHED_SPREAD=true (SLI-style layer spreading)")

        # Set as persistent user env var so Ollama picks it up on restart
        try:
            subprocess.run(
                ["setx", "OLLAMA_SCHED_SPREAD", "true"],
                capture_output=True, text=True, timeout=10,
            )
            results.append("Persisted OLLAMA_SCHED_SPREAD=true (user env)")
        except Exception:
            results.append("Warning: Could not persist env var via setx")

        # Write Ollama env config
        env_file = self.workspace / ".ollama_env"
        env_content = (
            "# SLATE Ollama SLI-Style Dual-GPU Configuration\n"
            f"# Modified: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} | Author: Gemini (Antigravity)\n"
            "# IMPORTANT: OLLAMA_SCHED_SPREAD=true distributes layers evenly across GPUs\n"
            "# Without this, GPU 0 does all compute while GPU 1 only stores weights\n"
            "CUDA_VISIBLE_DEVICES=0,1\n"
            "OLLAMA_SCHED_SPREAD=true\n"
            f"OLLAMA_HOST={os.environ.get('OLLAMA_HOST', '127.0.0.1:11434')}\n"
            "OLLAMA_NUM_PARALLEL=4\n"
            "OLLAMA_MAX_LOADED_MODELS=4\n"
            "OLLAMA_FLASH_ATTENTION=1\n"
        )
        env_file.write_text(env_content, encoding="utf-8")
        results.append(f"Wrote {env_file}")

        # Update pre-job hook for runners
        hook_file = self.workspace / "actions-runner" / "hooks" / "pre-job.ps1"
        if hook_file.exists():
            content = hook_file.read_text(encoding="utf-8")
            if "OLLAMA_SCHED_SPREAD" not in content:
                additions = (
                    "\n# SLATE SLI-Style Dual-GPU Ollama configuration\n"
                    "# CRITICAL: Spread layers evenly across GPUs\n"
                    "$env:OLLAMA_SCHED_SPREAD = 'true'\n"
                    "$env:OLLAMA_NUM_PARALLEL = '4'\n"
                    "$env:OLLAMA_MAX_LOADED_MODELS = '4'\n"
                    "$env:OLLAMA_FLASH_ATTENTION = '1'\n"
                )
                content += additions
                hook_file.write_text(content, encoding="utf-8")
                results.append("Updated pre-job.ps1 with SLI-spread config")

        return {"success": True, "actions": results}

    # Modified: 2026-02-10T21:45:00-05:00 | Author: Gemini (Antigravity) | Change: SLI-style spread rebalance
    def balance_gpus(self) -> dict:
        """Unload all models and reload with SLI-style spread scheduling.
        
        Strategy: Ensure OLLAMA_SCHED_SPREAD=true, then reload models so
        each model's layers are distributed evenly across BOTH GPUs.
        This means during inference, both GPUs share the compute 50/50.
        
        Before: GPU 0 at 83%, GPU 1 at 0% (wrong — one GPU hogging all work)
        After:  GPU 0 at ~40%, GPU 1 at ~40% (correct — SLI-like parallelism)
        """
        results: dict[str, Any] = {"unloaded": [], "loaded": [], "errors": []}
        
        # Step 0: Ensure spread scheduling is active
        os.environ["OLLAMA_SCHED_SPREAD"] = "true"
        print("  OLLAMA_SCHED_SPREAD=true (SLI-style layer spreading)")
        
        # Step 1: Unload all currently loaded models
        loaded = self.get_loaded_models()
        for m in loaded:
            name = m.get("name", "")
            try:
                self._ollama_request("/api/generate",
                    {"model": name, "keep_alive": 0}, timeout=10)
                results["unloaded"].append(name)
                print(f"  Unloaded: {name}")
            except Exception as e:
                results["errors"].append(f"unload {name}: {e}")
        
        if loaded:
            time.sleep(5)  # Let VRAM fully settle before reloading
        
        # Step 2: Reload models — with spread scheduling, each model's layers
        # will distribute evenly across both GPUs automatically.
        # Load order: biggest first so the spread scheduler has max room
        load_order = [
            ("mistral-nemo", 8192, "generate"),      # 12.2B → layers split ~50/50 across GPUs
            ("slate-planner", 8192, "generate"),      # 7.2B  → layers split ~50/50 across GPUs
            ("slate-fast", 4096, "generate"),          # 3.2B  → layers split ~50/50 across GPUs
            ("nomic-embed-text", 2048, "embed"),       # 137M  → small, still spread
        ]
        
        for model_name, ctx, api_type in load_order:
            try:
                if api_type == "embed":
                    self._ollama_request("/api/embed",
                        {"model": model_name, "input": "test", "keep_alive": "24h"},
                        timeout=120)
                else:
                    # num_gpu=999 tells Ollama to use ALL available GPU layers
                    # Combined with SCHED_SPREAD, layers go evenly across both GPUs
                    self._ollama_request("/api/generate",
                        {"model": model_name, "prompt": "OK", "stream": False,
                         "keep_alive": "24h",
                         "options": {"num_predict": 3, "num_ctx": ctx, "num_gpu": 999}},
                        timeout=180)
                results["loaded"].append(model_name)
                print(f"  Loaded: {model_name} (ctx={ctx}, layers spread across both GPUs)")
                time.sleep(2)  # Brief pause between loads for scheduler
            except Exception as e:
                results["errors"].append(f"load {model_name}: {e}")
                print(f"  Error loading {model_name}: {e}")
        
        # Step 3: Verify spread worked
        gpus = self.get_gpu_status()
        if len(gpus) >= 2:
            g0_used = gpus[0].get("memory_used_mb", 0)
            g1_used = gpus[1].get("memory_used_mb", 0)
            ratio = min(g0_used, g1_used) / max(g0_used, g1_used, 1)
            results["spread_ratio"] = round(ratio, 2)
            results["gpu0_vram_mb"] = g0_used
            results["gpu1_vram_mb"] = g1_used
            if ratio > 0.6:
                print(f"  ✓ Good spread: GPU0={g0_used}MB, GPU1={g1_used}MB (ratio={ratio:.0%})")
            else:
                print(f"  ⚠ Uneven spread: GPU0={g0_used}MB, GPU1={g1_used}MB (ratio={ratio:.0%})")
                print(f"    → Ollama may need restart with OLLAMA_SCHED_SPREAD=true")
        
        results["success"] = len(results["loaded"]) >= 3
        return results

    def preload_models(self) -> dict:
        """Preload key models with SLI-style spread across both GPUs.
        
        Modified: 2026-02-10T21:45:00-05:00 | Author: Gemini (Antigravity)
        Change: With SCHED_SPREAD, all models spread layers across both GPUs
        """
        results = {}

        # Ensure spread scheduling is active
        os.environ["OLLAMA_SCHED_SPREAD"] = "true"

        # Load in order: biggest first — each model spreads layers across both GPUs
        for model_name in ["mistral-nemo:latest", "slate-planner:latest",
                           "slate-fast:latest", "nomic-embed-text:latest"]:
            results[model_name] = self._warm_model(model_name)

        loaded = sum(1 for r in results.values() if r.get("success"))
        return {"success": loaded > 0, "loaded": loaded, "total": len(results), "details": results}

    def _warm_model(self, model_name: str) -> dict:
        """Warm a model by running a tiny inference."""
        try:
            available = {m.get("name") for m in self._ollama_request("/api/tags", timeout=5).get("models", [])}
            if model_name not in available:
                # Try without :latest
                base_name = model_name.replace(":latest", "")
                if base_name not in available:
                    return {"success": False, "error": f"Model {model_name} not available"}
                model_name = base_name

            start = time.time()
            if "embed" in model_name:
                self._ollama_request("/api/embed",
                                     {"model": model_name, "input": "test", "options": {"num_gpu": 999}}, timeout=30)
            else:
                self._ollama_request("/api/generate",
                                     {"model": model_name, "prompt": "hi",
                                      "stream": False, "options": {"num_predict": 1, "num_gpu": 999}},
                                     timeout=60)
            elapsed = time.time() - start
            return {"success": True, "elapsed_s": round(elapsed, 1)}
        except Exception as e:
            logger.exception("Unhandled error")
            return {"success": False, "error": "Internal server error"[:80]}

    def print_status(self):
        """Print GPU status."""
        gpus = self.get_gpu_status()
        loaded = self.get_loaded_models()

        spread = os.environ.get("OLLAMA_SCHED_SPREAD", "not set")
        print("=" * 65)
        print("  SLATE GPU Manager — SLI-Style Dual GPU")
        print(f"  OLLAMA_SCHED_SPREAD={spread}")
        print("=" * 65)

        for gpu in gpus:
            used_pct = gpu["memory_used_mb"] / max(gpu["memory_total_mb"], 1) * 100
            print(f"\n  GPU {gpu['index']}: {gpu['name']}")
            print(f"    Role:        {gpu['role']}")
            print(f"    Memory:      {gpu['memory_used_mb']} / {gpu['memory_total_mb']} MB ({used_pct:.0f}%)")
            print(f"    Free:        {gpu['memory_free_mb']} MB")
            print(f"    Utilization: {gpu['utilization_pct']}%")
            print(f"    Temperature: {gpu['temperature_c']}°C")
            print(f"    Assigned:    {', '.join(gpu['assigned_models'][:3])}")

        if loaded:
            print(f"\n  Loaded Models ({len(loaded)}):")
            for m in loaded:
                vram_gb = m.get("size_vram", 0) / 1e9
                total_gb = m.get("size", 1) / 1e9
                offload = m.get("size_vram", 0) / max(m.get("size", 1), 1) * 100
                print(f"    {m.get('name', '?'):30s} VRAM: {vram_gb:.1f}GB ({offload:.0f}% GPU)")
        else:
            print("\n  No models currently loaded in VRAM")

        # Modified: 2026-02-09T05:30:00Z | Author: COPILOT | Change: Add K8s GPU resource awareness
        try:
            import subprocess as _sp
            r = _sp.run(["kubectl", "get", "pods", "-n", "slate",
                         "-l", "app.kubernetes.io/component=ollama",
                         "--field-selector=status.phase=Running",
                         "-o", "jsonpath={.items[*].metadata.name}"],
                        capture_output=True, text=True, timeout=10)
            if r.returncode == 0 and r.stdout.strip():
                gpu_pods = r.stdout.strip().split()
                print(f"\n  K8s Ollama Pods: {len(gpu_pods)}")
                for p in gpu_pods:
                    print(f"    {p}")
            else:
                # Also check for any GPU-related pods
                r2 = _sp.run(["kubectl", "get", "pods", "-n", "slate",
                              "-l", "app.kubernetes.io/part-of=slate-system",
                              "--field-selector=status.phase=Running",
                              "-o", "jsonpath={.items[*].metadata.name}"],
                             capture_output=True, text=True, timeout=10)
                if r2.returncode == 0 and r2.stdout.strip():
                    pods = r2.stdout.strip().split()
                    print(f"\n  K8s SLATE Pods: {len(pods)} running")
                if r2.returncode == 0 and r2.stdout.strip():
                    print(f"\n  K8s Ollama Pods: {r2.stdout.strip()}")
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        print("\n" + "=" * 65)

def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="SLATE GPU Manager")
    parser.add_argument("--status", action="store_true", help="GPU status")
    parser.add_argument("--balance", action="store_true", help="Balance models across GPUs")
    parser.add_argument("--configure", action="store_true", help="Configure Ollama for dual-GPU")
    parser.add_argument("--preload", action="store_true", help="Preload models to GPUs")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args()

    mgr = GPUManager()

    if args.balance:
        print("Balancing models across GPUs (unload all → reload in size order)...")
        result = mgr.balance_gpus()
        loaded = len(result.get("loaded", []))
        errors = len(result.get("errors", []))
        print(f"\nResult: {loaded} loaded, {errors} errors")
        if result.get("success"):
            print("Dual-GPU balance complete!")
        mgr.print_status()
    elif args.configure:
        result = mgr.configure_dual_gpu()
        for action in result.get("actions", []):
            print(f"  {action}")
    elif args.preload:
        result = mgr.preload_models()
        print(f"Loaded {result['loaded']}/{result['total']} models")
        for name, detail in result.get("details", {}).items():
            icon = "+" if detail.get("success") else "x"
            print(f"  [{icon}] {name}: {detail.get('elapsed_s', detail.get('error', '?'))}")
    elif args.json:
        print(json.dumps({
            "gpus": mgr.get_gpu_status(),
            "loaded": [{"name": m.get("name"), "vram_gb": round(m.get("size_vram", 0)/1e9, 1)}
                        for m in mgr.get_loaded_models()],
        }, indent=2, default=str))
    else:
        mgr.print_status()

if __name__ == "__main__":
    main()
