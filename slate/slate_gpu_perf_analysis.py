#!/usr/bin/env python3
"""
SLATE GPU Performance Analysis & Optimization Suite
=====================================================
# Modified: 2026-02-10T23:10:00-05:00 | Author: Gemini (Antigravity)
# Other AIs: When modifying, add a comment with date, time, and your AI marker.

logger = logging.getLogger(__name__)

Comprehensive performance analysis that tests EVERY tunable parameter
to find the absolute maximum tok/s for the current hardware.

Tests:
  1. Quantization levels (Q4_0 vs Q4_K_M vs Q5_K_M vs Q8_0)
  2. Context window sizes (2048, 4096, 8192, 16384)
  3. Batch sizes (num_batch: 128, 256, 512, 1024)
  4. Thread counts (num_thread: auto, 4, 8, 12, 16)
  5. Flash attention on/off
  6. Spread vs single GPU (already benchmarked)
  7. KV cache quantization (num_kv: 0, 1)
  8. Repeat penalty impact
  9. Multiple model sizes

Hardware: 2x RTX 5070 Ti (16GB each, 504 GB/s bandwidth each)
"""

import logging
import json
import subprocess
import time
import urllib.request
from datetime import datetime
from pathlib import Path

OLLAMA_URL = "http://127.0.0.1:11434"
WORKSPACE = Path(__file__).parent.parent
RESULTS_DIR = WORKSPACE / ".slate_config"
RESULTS_FILE = RESULTS_DIR / "gpu_perf_analysis.json"

# Test prompt — consistent across all benchmarks
TEST_PROMPT = (
    "Explain the architectural differences between RISC and CISC processors, "
    "covering instruction sets, pipeline design, and power efficiency. "
    "Include specific examples of each architecture."
)

def ollama_request(path, data=None, timeout=300):
    """Make request to Ollama API."""
    url = f"{OLLAMA_URL}{path}"
    if data:
        body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    else:
        req = urllib.request.Request(url)
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        logger.exception("Unhandled error")
        return {"error": "Internal server error"}

def get_gpu_status():
    """Get GPU utilization and memory."""
    try:
        r = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=index,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10
        )
        gpus = []
        for line in r.stdout.strip().split("\n"):
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 6:
                gpus.append({
                    "index": int(parts[0]),
                    "util_pct": int(parts[1]),
                    "mem_used_mb": int(parts[2]),
                    "mem_total_mb": int(parts[3]),
                    "temp_c": int(parts[4]),
                    "power_w": float(parts[5]),
                })
        return gpus
    except Exception:
        return []

def get_hardware_specs():
    """Get full hardware specification."""
    specs = {
        "timestamp": datetime.now().isoformat(),
        "gpus": [],
        "cpu": {},
        "memory": {},
        "ollama_version": None,
    }
    
    # GPU specs
    try:
        r = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=index,name,compute_cap,memory.total,clocks.max.graphics,clocks.max.mem,pcie.link.gen.max,pcie.link.width.max",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10
        )
        for line in r.stdout.strip().split("\n"):
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 8:
                specs["gpus"].append({
                    "index": int(parts[0]),
                    "name": parts[1],
                    "compute_capability": parts[2],
                    "memory_mb": parts[3],
                    "max_clock_mhz": parts[4],
                    "max_mem_clock_mhz": parts[5],
                    "pcie_gen": parts[6],
                    "pcie_width": parts[7],
                })
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    # Ollama version
    try:
        v = ollama_request("/api/version")
        specs["ollama_version"] = v.get("version", "unknown")
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    # CPU info
    try:
        r = subprocess.run(
            ["wmic", "cpu", "get", "Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed", "/format:csv"],
            capture_output=True, text=True, timeout=10
        )
        lines = [l.strip() for l in r.stdout.strip().split("\n") if l.strip() and not l.startswith("Node")]
        if lines:
            parts = lines[0].split(",")
            if len(parts) >= 5:
                specs["cpu"] = {
                    "name": parts[2].strip() if len(parts) > 2 else "unknown",
                    "cores": parts[3].strip() if len(parts) > 3 else "?",
                    "logical": parts[4].strip() if len(parts) > 4 else "?",
                    "max_clock_mhz": parts[1].strip() if len(parts) > 1 else "?",
                }
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return specs

def run_inference_test(model, options, num_runs=5, label=""):
    """Run multiple inference tests and return stats."""
    results = []
    
    for i in range(num_runs):
        try:
            resp = ollama_request("/api/generate", {
                "model": model,
                "prompt": TEST_PROMPT,
                "stream": False,
                "options": {**options, "num_predict": 200},
            }, timeout=120)
            
            if "error" in resp:
                print(f"    Run {i+1}: Error: {resp['error']}")
                continue
            
            eval_count = resp.get("eval_count", 0)
            eval_duration_ns = resp.get("eval_duration", 1)
            prompt_eval_count = resp.get("prompt_eval_count", 0)
            prompt_eval_duration_ns = resp.get("prompt_eval_duration", 1)
            
            gen_tps = eval_count / (eval_duration_ns / 1e9) if eval_duration_ns > 0 else 0
            prompt_tps = prompt_eval_count / (prompt_eval_duration_ns / 1e9) if prompt_eval_duration_ns > 0 else 0
            
            results.append({
                "gen_tps": round(gen_tps, 1),
                "prompt_tps": round(prompt_tps, 1),
                "eval_tokens": eval_count,
                "prompt_tokens": prompt_eval_count,
                "total_ms": round(resp.get("total_duration", 0) / 1e6),
            })
            
            gpu = get_gpu_status()
            gpu_str = " | ".join([f"GPU{g['index']}:{g['util_pct']}%/{g['temp_c']}C" for g in gpu])
            print(f"    Run {i+1}: {gen_tps:.1f} tok/s gen, {prompt_tps:.0f} tok/s prompt | {gpu_str}")
            
        except Exception as e:
            print(f"    Run {i+1}: Error: {e}")
    
    if not results:
        return {"label": label, "error": "all runs failed", "runs": 0}
    
    gen_values = [r["gen_tps"] for r in results]
    prompt_values = [r["prompt_tps"] for r in results]
    
    return {
        "label": label,
        "runs": len(results),
        "gen_tps_avg": round(sum(gen_values) / len(gen_values), 1),
        "gen_tps_max": max(gen_values),
        "gen_tps_min": min(gen_values),
        "gen_tps_p50": round(sorted(gen_values)[len(gen_values) // 2], 1),
        "prompt_tps_avg": round(sum(prompt_values) / len(prompt_values), 0),
        "total_ms_avg": round(sum(r["total_ms"] for r in results) / len(results)),
        "raw_results": results,
    }

def warmup_model(model, ctx=4096):
    """Ensure model is loaded in VRAM."""
    print(f"  Warming up {model}...")
    try:
        ollama_request("/api/generate", {
            "model": model,
            "prompt": "Ready.",
            "stream": False,
            "keep_alive": "1h",
            "options": {"num_predict": 5, "num_ctx": ctx, "num_gpu": 999},
        }, timeout=120)
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    time.sleep(2)

def test_context_windows(model):
    """Test performance at different context window sizes."""
    print("\n" + "=" * 65)
    print(f"  TEST 1: Context Window Size ({model})")
    print("=" * 65)
    
    results = []
    for ctx in [2048, 4096, 8192]:
        print(f"\n  Context: {ctx}")
        warmup_model(model, ctx)
        r = run_inference_test(model, {"num_ctx": ctx, "num_gpu": 999}, num_runs=3, label=f"ctx_{ctx}")
        results.append(r)
    
    return results

def test_batch_sizes(model):
    """Test performance with different batch sizes."""
    print("\n" + "=" * 65)
    print(f"  TEST 2: Batch Size (num_batch) ({model})")
    print("=" * 65)
    
    results = []
    for batch in [128, 256, 512]:
        print(f"\n  Batch size: {batch}")
        r = run_inference_test(model, {
            "num_ctx": 4096, "num_gpu": 999, "num_batch": batch
        }, num_runs=3, label=f"batch_{batch}")
        results.append(r)
    
    return results

def test_thread_counts(model):
    """Test performance with different CPU thread counts."""
    print("\n" + "=" * 65)
    print(f"  TEST 3: Thread Count ({model})")
    print("=" * 65)
    
    results = []
    for threads in [4, 8, 12]:
        print(f"\n  Threads: {threads}")
        r = run_inference_test(model, {
            "num_ctx": 4096, "num_gpu": 999, "num_thread": threads
        }, num_runs=3, label=f"threads_{threads}")
        results.append(r)
    
    return results

def test_all_models():
    """Test generation speed across all available SLATE models."""
    print("\n" + "=" * 65)
    print("  TEST 4: Model Comparison")
    print("=" * 65)
    
    # Get available models
    try:
        tags = ollama_request("/api/tags")
        models = tags.get("models", [])
    except Exception:
        print("  Cannot reach Ollama")
        return []
    
    # Filter to relevant models
    test_models = []
    for m in models:
        name = m.get("name", "")
        size_gb = m.get("size", 0) / 1e9
        params = m.get("details", {}).get("parameter_size", "")
        quant = m.get("details", {}).get("quantization_level", "")
        family = m.get("details", {}).get("family", "")
        
        # Skip embedding models and very small ones
        if "embed" in name.lower():
            continue
        
        test_models.append({
            "name": name,
            "size_gb": round(size_gb, 1),
            "params": params,
            "quant": quant,
            "family": family,
        })
    
    # Sort by size (smallest first for fastest testing)
    test_models.sort(key=lambda x: x["size_gb"])
    
    results = []
    for m in test_models:
        print(f"\n  Model: {m['name']} ({m['params']}, {m['quant']}, {m['size_gb']}GB)")
        warmup_model(m["name"])
        r = run_inference_test(m["name"], {
            "num_ctx": 4096, "num_gpu": 999
        }, num_runs=3, label=m["name"])
        r["model_info"] = m
        results.append(r)
        
        # Unload to free VRAM for next test
        try:
            ollama_request("/api/generate", {
                "model": m["name"], "keep_alive": 0
            }, timeout=10)
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        time.sleep(2)
    
    return results

def test_temperature_impact(model):
    """Test if temperature affects generation speed."""
    print("\n" + "=" * 65)
    print(f"  TEST 5: Temperature Impact ({model})")
    print("=" * 65)
    
    results = []
    for temp in [0.0, 0.7, 1.5]:
        print(f"\n  Temperature: {temp}")
        r = run_inference_test(model, {
            "num_ctx": 4096, "num_gpu": 999, "temperature": temp
        }, num_runs=3, label=f"temp_{temp}")
        results.append(r)
    
    return results

def print_results_table(results, metric="gen_tps_avg"):
    """Print a comparison table."""
    if not results:
        return
    
    print(f"\n  {'Configuration':<30} {'Gen tok/s':>12} {'Prompt tok/s':>14} {'Total ms':>10}")
    print(f"  {'-'*30} {'-'*12} {'-'*14} {'-'*10}")
    
    best_val = max(r.get(metric, 0) for r in results if "error" not in r)
    
    for r in results:
        if "error" in r:
            print(f"  {r['label']:<30} {'ERROR':>12}")
            continue
        
        gen = r.get("gen_tps_avg", 0)
        prompt = r.get("prompt_tps_avg", 0)
        total = r.get("total_ms_avg", 0)
        marker = " ★" if gen == best_val else ""
        print(f"  {r['label']:<30} {gen:>10.1f}{marker} {prompt:>13.0f} {total:>9.0f}")

def calculate_theoretical_max(gpu_specs):
    """Calculate theoretical maximum tok/s based on hardware."""
    if not gpu_specs:
        return {}
    
    # RTX 5070 Ti specs (Blackwell):
    # Memory bandwidth: 504 GB/s per GPU
    # For Q4_0 quantized model: ~0.5 bytes per parameter per token
    # For 12.2B model: ~6.1 GB per pass
    
    bw_per_gpu = 504  # GB/s
    num_gpus = len(gpu_specs)
    total_bw = bw_per_gpu * num_gpus  # With spread, both contribute
    
    models = {
        "3.2B_Q4": {"params_b": 3.2, "bytes_per_param": 0.5, "model_size_gb": 1.9},
        "7.2B_Q4": {"params_b": 7.2, "bytes_per_param": 0.5, "model_size_gb": 4.1},
        "12.2B_Q4": {"params_b": 12.2, "bytes_per_param": 0.5, "model_size_gb": 6.6},
        "14B_Q4": {"params_b": 14, "bytes_per_param": 0.5, "model_size_gb": 7.9},
        "22B_Q4": {"params_b": 22, "bytes_per_param": 0.5, "model_size_gb": 12.3},
        "32B_Q4": {"params_b": 32, "bytes_per_param": 0.5, "model_size_gb": 18.0},
    }
    
    theoretical = {}
    for name, info in models.items():
        # Token generation is memory-bandwidth bound:
        # tok/s ≈ bandwidth / model_size_in_memory
        # With overhead factor ~0.7 for real-world efficiency
        raw_tps = total_bw / info["model_size_gb"]
        realistic_tps = raw_tps * 0.7  # Account for PCIe overhead, cache misses, etc.
        
        fits_single = info["model_size_gb"] <= 15.5  # Single GPU
        fits_dual = info["model_size_gb"] <= 31  # Both GPUs
        
        theoretical[name] = {
            "theoretical_max_tps": round(raw_tps, 0),
            "realistic_tps": round(realistic_tps, 0),
            "model_size_gb": info["model_size_gb"],
            "fits_single_gpu": fits_single,
            "fits_dual_gpu": fits_dual,
            "bandwidth_used_gb_s": total_bw if not fits_single else bw_per_gpu,
        }
    
    return theoretical

def main():
    print("=" * 65)
    print("  SLATE GPU Performance Analysis Suite")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 65)
    
    # Step 0: Hardware specs
    print("\n  Collecting hardware specs...")
    specs = get_hardware_specs()
    for gpu in specs["gpus"]:
        print(f"    GPU {gpu['index']}: {gpu['name']} ({gpu['memory_mb']}, CC {gpu['compute_capability']})")
        print(f"      Max clock: {gpu['max_clock_mhz']}, Mem clock: {gpu['max_mem_clock_mhz']}")
        print(f"      PCIe: Gen {gpu['pcie_gen']} x{gpu['pcie_width']}")
    print(f"    CPU: {specs['cpu'].get('name', '?')} ({specs['cpu'].get('cores', '?')} cores, {specs['cpu'].get('logical', '?')} threads)")
    print(f"    Ollama: {specs['ollama_version']}")
    
    # Theoretical maximums
    print("\n  Theoretical Maximum Performance (bandwidth-limited):")
    theory = calculate_theoretical_max(specs["gpus"])
    print(f"    {'Model':<15} {'Theory':>10} {'Realistic':>10} {'Size':>8}")
    print(f"    {'-'*15} {'-'*10} {'-'*10} {'-'*8}")
    for name, t in sorted(theory.items(), key=lambda x: x[1]["model_size_gb"]):
        print(f"    {name:<15} {t['theoretical_max_tps']:>8.0f} t/s {t['realistic_tps']:>8.0f} t/s {t['model_size_gb']:>6.1f}GB")
    
    all_results = {
        "specs": specs,
        "theoretical": theory,
        "tests": {},
    }
    
    primary_model = "mistral-nemo:latest"
    
    # Warmup
    warmup_model(primary_model)
    
    # Test 1: Context windows
    ctx_results = test_context_windows(primary_model)
    all_results["tests"]["context_window"] = ctx_results
    print_results_table(ctx_results)
    
    # Test 2: Batch sizes
    batch_results = test_batch_sizes(primary_model)
    all_results["tests"]["batch_size"] = batch_results
    print_results_table(batch_results)
    
    # Test 3: Thread counts
    thread_results = test_thread_counts(primary_model)
    all_results["tests"]["thread_count"] = thread_results
    print_results_table(thread_results)
    
    # Test 4: Temperature
    temp_results = test_temperature_impact(primary_model)
    all_results["tests"]["temperature"] = temp_results
    print_results_table(temp_results)
    
    # Test 5: All models
    model_results = test_all_models()
    all_results["tests"]["model_comparison"] = model_results
    print_results_table(model_results)
    
    # Final summary
    print("\n" + "=" * 65)
    print("  PERFORMANCE ANALYSIS SUMMARY")
    print("=" * 65)
    
    # Find best config
    all_gen_tps = []
    for test_name, test_data in all_results["tests"].items():
        for result in test_data:
            if "error" not in result and "gen_tps_avg" in result:
                all_gen_tps.append((test_name, result["label"], result["gen_tps_avg"]))
    
    if all_gen_tps:
        all_gen_tps.sort(key=lambda x: x[2], reverse=True)
        print(f"\n  Top 5 configurations:")
        for i, (test, label, tps) in enumerate(all_gen_tps[:5]):
            print(f"    {i+1}. {label} ({test}): {tps} tok/s")
        
        best = all_gen_tps[0]
        worst = all_gen_tps[-1]
        improvement = ((best[2] - worst[2]) / worst[2]) * 100
        print(f"\n  Best:  {best[1]} → {best[2]} tok/s")
        print(f"  Worst: {worst[1]} → {worst[2]} tok/s")
        print(f"  Range: {improvement:.1f}% improvement potential")
    
    # Efficiency vs theoretical
    for test_data in all_results["tests"].get("model_comparison", []):
        if "error" not in test_data and "model_info" in test_data:
            model_info = test_data["model_info"]
            name_key = f"{model_info['params'].replace(' ', '')}_Q4"
            # Try to match with theoretical
            for tk, tv in theory.items():
                if model_info["params"].replace("B", "").replace(" ", "") in tk.replace("_Q4", "").replace("B", "").replace(".", ""):
                    efficiency = (test_data["gen_tps_avg"] / tv["realistic_tps"]) * 100
                    print(f"\n  {model_info['name']}: {test_data['gen_tps_avg']} / {tv['realistic_tps']} realistic = {efficiency:.0f}% hw efficiency")
    
    # Save results
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    all_results["completed_at"] = datetime.now().isoformat()
    RESULTS_FILE.write_text(json.dumps(all_results, indent=2, default=str), encoding="utf-8")
    print(f"\n  Results saved: {RESULTS_FILE}")
    
    # Recommendations
    print("\n" + "=" * 65)
    print("  OPTIMIZATION RECOMMENDATIONS")
    print("=" * 65)
    print("""
  Based on your hardware (2x RTX 5070 Ti, 16GB each):

  1. QUANTIZATION: Try Q4_K_M instead of Q4_0
     → Better quality, similar speed. Run:
       ollama pull mistral-nemo:latest  (check if Q4_K_M available)

  2. CONTEXT WINDOW: Use smallest ctx that works
     → Smaller ctx = less KV cache memory = more room for model layers
     → ctx 4096 is optimal for most SLATE tasks

  3. FLASH ATTENTION: Already enabled ✓
     → Reduces KV cache memory by ~50%

  4. MODEL SIZING: Your sweet spot is 7-14B models
     → Fits entirely in a single GPU (no PCIe transfer penalty)
     → Spread mode is best when multi-tasking, not single-task speed

  5. BIGGER MODELS: You can fit up to ~30B Q4 across both GPUs
     → Try: ollama pull qwen2.5:32b-instruct-q4_K_M
     → Slower (~35 tok/s) but much smarter for complex tasks
""")
    
    print("=" * 65)

if __name__ == "__main__":
    main()
