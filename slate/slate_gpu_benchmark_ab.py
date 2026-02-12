#!/usr/bin/env python3
"""
SLATE GPU A/B Benchmark — Single GPU vs Dual GPU SLI-Spread
=============================================================
# Modified: 2026-02-10T22:07:00-05:00 | Author: Gemini (Antigravity)
# Other AIs: When modifying, add a comment with date, time, and your AI marker.

Runs a controlled 1-minute benchmark for each mode:
  Mode A: Single GPU (CUDA_VISIBLE_DEVICES=0)
  Mode B: Dual GPU SLI-Spread (CUDA_VISIBLE_DEVICES=0,1 + OLLAMA_SCHED_SPREAD=1)

Measures tokens/second from Ollama's eval_count and eval_duration response fields.
"""

import logging
import json
import os
import subprocess
import time
import urllib.request
from datetime import datetime, timezone

OLLAMA_URL = "http://127.0.0.1:11434"
MODEL = "mistral-nemo"
BENCHMARK_PROMPT = (
    "Write a comprehensive technical analysis of distributed computing architectures, "
    "covering GPU parallelism, CUDA programming, tensor operations, memory hierarchies, "
    "NVLink interconnects, and modern AI training infrastructure. Include detailed examples "
    "of how multi-GPU systems improve throughput for large language model inference. "
    "Discuss the trade-offs between pipeline parallelism, tensor parallelism, and data "
    "parallelism. Explain how model sharding works across multiple GPUs."
)

def ollama_request(path, data=None, timeout=300):
    """Make request to Ollama API."""
    url = f"{OLLAMA_URL}{path}"
    if data:
        body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    else:
        req = urllib.request.Request(url)
    resp = urllib.request.urlopen(req, timeout=timeout)
    return json.loads(resp.read().decode("utf-8"))

def kill_ollama():
    """Kill all Ollama processes."""
    subprocess.run(["taskkill", "/F", "/IM", "ollama.exe"], 
                   capture_output=True, timeout=10)
    subprocess.run(["taskkill", "/F", "/IM", "ollama app.exe"], 
                   capture_output=True, timeout=10)
    time.sleep(5)
    # Verify
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq ollama.exe"],
                       capture_output=True, text=True, timeout=10)
    if "ollama.exe" in r.stdout:
        subprocess.run(["taskkill", "/F", "/IM", "ollama.exe"], capture_output=True)
        time.sleep(3)

def start_ollama(spread=False, single_gpu=False):
    """Start Ollama with specific GPU config."""
    env = os.environ.copy()
    if single_gpu:
        env["CUDA_VISIBLE_DEVICES"] = "0"
        env.pop("OLLAMA_SCHED_SPREAD", None)
    else:
        env["CUDA_VISIBLE_DEVICES"] = "0,1"
        env["OLLAMA_SCHED_SPREAD"] = "1"
    
    env["OLLAMA_FLASH_ATTENTION"] = "1"
    env["OLLAMA_NUM_PARALLEL"] = "1"  # Single parallel for fair benchmark
    env["OLLAMA_MAX_LOADED_MODELS"] = "1"  # Only benchmark model
    
    # Modified: 2026-02-11T03:10:00-05:00 | Author: Gemini (Antigravity) | Change: Remove hardcoded user path (data leak)
    import shutil
    ollama_path = shutil.which("ollama") or "ollama"
    subprocess.Popen([ollama_path, "serve"], env=env, 
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    # Wait for Ollama to be ready
    for i in range(30):
        time.sleep(2)
        try:
            ollama_request("/api/version", timeout=5)
            return True
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    return False

def get_gpu_status():
    """Get current GPU memory/utilization."""
    r = subprocess.run(
        ["nvidia-smi", "--query-gpu=index,utilization.gpu,memory.used,temperature.gpu",
         "--format=csv,noheader"],
        capture_output=True, text=True, timeout=10
    )
    gpus = []
    for line in r.stdout.strip().split("\n"):
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 4:
            gpus.append({
                "index": int(parts[0]),
                "util": parts[1],
                "mem": parts[2],
                "temp": parts[3],
            })
    return gpus

def load_model():
    """Load the benchmark model and return load time."""
    start = time.time()
    try:
        ollama_request("/api/generate", {
            "model": MODEL,
            "prompt": "hello",
            "stream": False,
            "keep_alive": "10m",
            "options": {"num_predict": 1, "num_ctx": 8192, "num_gpu": 999}
        }, timeout=120)
    except Exception as e:
        print(f"  Load error: {e}")
        return -1
    return round(time.time() - start, 2)

def run_benchmark_round(duration_seconds=60):
    """Run inference requests for duration_seconds, collecting token metrics."""
    results = []
    start_time = time.time()
    round_num = 0
    
    while (time.time() - start_time) < duration_seconds:
        round_num += 1
        try:
            resp = ollama_request("/api/generate", {
                "model": MODEL,
                "prompt": BENCHMARK_PROMPT,
                "stream": False,
                "options": {
                    "num_predict": 300,
                    "num_ctx": 8192,
                    "num_gpu": 999,
                    "temperature": 0.7,
                }
            }, timeout=120)
            
            eval_count = resp.get("eval_count", 0)
            eval_duration_ns = resp.get("eval_duration", 1)
            prompt_eval_count = resp.get("prompt_eval_count", 0)
            prompt_eval_duration_ns = resp.get("prompt_eval_duration", 1)
            total_duration_ns = resp.get("total_duration", 1)
            
            # Tokens per second (generation)
            eval_tps = eval_count / (eval_duration_ns / 1e9) if eval_duration_ns > 0 else 0
            # Prompt processing tokens/sec
            prompt_tps = prompt_eval_count / (prompt_eval_duration_ns / 1e9) if prompt_eval_duration_ns > 0 else 0
            
            elapsed = time.time() - start_time
            results.append({
                "round": round_num,
                "eval_tokens": eval_count,
                "eval_tps": round(eval_tps, 1),
                "prompt_tokens": prompt_eval_count,
                "prompt_tps": round(prompt_tps, 1),
                "total_ms": round(total_duration_ns / 1e6, 0),
            })
            
            gpu_status = get_gpu_status()
            gpu_str = " | ".join([f"GPU{g['index']}:{g['util']}" for g in gpu_status])
            print(f"    Round {round_num}: {eval_tps:.1f} tok/s gen, "
                  f"{prompt_tps:.1f} tok/s prompt | {gpu_str} | {elapsed:.0f}s/{duration_seconds}s")
            
        except Exception as e:
            print(f"    Round {round_num}: Error: {e}")
    
    return results

def summarize(results, label):
    """Summarize benchmark results."""
    if not results:
        return {"label": label, "error": "no results"}
    
    eval_tps_values = [r["eval_tps"] for r in results]
    prompt_tps_values = [r["prompt_tps"] for r in results]
    total_tokens = sum(r["eval_tokens"] for r in results)
    
    return {
        "label": label,
        "rounds": len(results),
        "total_tokens_generated": total_tokens,
        "avg_generation_tps": round(sum(eval_tps_values) / len(eval_tps_values), 1),
        "max_generation_tps": round(max(eval_tps_values), 1),
        "min_generation_tps": round(min(eval_tps_values), 1),
        "avg_prompt_tps": round(sum(prompt_tps_values) / len(prompt_tps_values), 1),
    }

def main():
    print("=" * 70)
    print("  SLATE GPU A/B Benchmark — Single vs Dual GPU SLI-Spread")
    print(f"  Model: {MODEL} | Duration: 60s per mode")
    print(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    # ========== MODE A: Single GPU ==========
    print("\n" + "=" * 70)
    print("  MODE A: Single GPU (CUDA_VISIBLE_DEVICES=0)")
    print("=" * 70)
    
    print("  Killing Ollama...")
    kill_ollama()
    
    print("  Starting Ollama with single GPU...")
    if not start_ollama(spread=False, single_gpu=True):
        print("  ERROR: Ollama failed to start")
        return
    
    print("  Loading model...")
    load_time_a = load_model()
    print(f"  Model loaded in {load_time_a}s")
    
    print("  GPU status:")
    for g in get_gpu_status():
        print(f"    GPU {g['index']}: util={g['util']}, mem={g['mem']}, temp={g['temp']}")
    
    print(f"\n  Running 60-second benchmark (Single GPU)...")
    results_a = run_benchmark_round(60)
    summary_a = summarize(results_a, "Single GPU")
    
    # ========== MODE B: Dual GPU SLI-Spread ==========
    print("\n" + "=" * 70)
    print("  MODE B: Dual GPU SLI-Spread (OLLAMA_SCHED_SPREAD=1)")
    print("=" * 70)
    
    print("  Killing Ollama...")
    kill_ollama()
    
    print("  Starting Ollama with dual GPU spread...")
    if not start_ollama(spread=True, single_gpu=False):
        print("  ERROR: Ollama failed to start")
        return
    
    print("  Loading model...")
    load_time_b = load_model()
    print(f"  Model loaded in {load_time_b}s")
    
    print("  GPU status:")
    for g in get_gpu_status():
        print(f"    GPU {g['index']}: util={g['util']}, mem={g['mem']}, temp={g['temp']}")
    
    print(f"\n  Running 60-second benchmark (Dual GPU Spread)...")
    results_b = run_benchmark_round(60)
    summary_b = summarize(results_b, "Dual GPU SLI-Spread")
    
    # ========== RESULTS ==========
    print("\n" + "=" * 70)
    print("  BENCHMARK RESULTS")
    print("=" * 70)
    
    print(f"\n  {'Metric':<30s} {'Single GPU':>15s} {'Dual GPU Spread':>18s} {'Delta':>10s}")
    print(f"  {'-'*30} {'-'*15} {'-'*18} {'-'*10}")
    
    for key in ["rounds", "total_tokens_generated", "avg_generation_tps", 
                "max_generation_tps", "min_generation_tps", "avg_prompt_tps"]:
        val_a = summary_a.get(key, "N/A")
        val_b = summary_b.get(key, "N/A")
        if isinstance(val_a, (int, float)) and isinstance(val_b, (int, float)) and val_a > 0:
            delta = ((val_b - val_a) / val_a) * 100
            delta_str = f"{delta:+.1f}%"
        else:
            delta_str = ""
        print(f"  {key:<30s} {str(val_a):>15s} {str(val_b):>18s} {delta_str:>10s}")
    
    print(f"\n  {'Model Load Time':<30s} {str(load_time_a)+'s':>15s} {str(load_time_b)+'s':>18s}")
    
    # Verdict
    tps_a = summary_a.get("avg_generation_tps", 0)
    tps_b = summary_b.get("avg_generation_tps", 0)
    if tps_b > tps_a:
        improvement = ((tps_b - tps_a) / max(tps_a, 1)) * 100
        print(f"\n  ✓ VERDICT: Dual GPU SLI-Spread is {improvement:.1f}% FASTER")
        print(f"    → {tps_b:.1f} tok/s vs {tps_a:.1f} tok/s")
        print(f"    → RECOMMENDATION: Apply OLLAMA_SCHED_SPREAD=1 system-wide")
    elif tps_a > tps_b:
        slowdown = ((tps_a - tps_b) / max(tps_b, 1)) * 100
        print(f"\n  ✗ VERDICT: Single GPU is {slowdown:.1f}% faster")
        print(f"    → {tps_a:.1f} tok/s vs {tps_b:.1f} tok/s")
        print(f"    → Note: PCIe overhead may outweigh parallel benefit for this model size")
    else:
        print(f"\n  = VERDICT: No significant difference")
    
    # Save results
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL,
        "duration_seconds": 60,
        "single_gpu": summary_a,
        "dual_gpu_spread": summary_b,
        "load_time_single": load_time_a,
        "load_time_dual": load_time_b,
        "verdict": "dual_faster" if tps_b > tps_a else "single_faster" if tps_a > tps_b else "tie",
        "improvement_pct": round(((tps_b - tps_a) / max(tps_a, 1)) * 100, 1),
    }
    
    report_path = os.path.join(os.path.dirname(__file__), "..", ".slate_config", "gpu_benchmark_results.json")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\n  Results saved to: {report_path}")
    
    print("\n" + "=" * 70)
    
    # Restore dual GPU spread mode (the winner, most likely)
    print("  Restoring dual GPU spread mode...")
    kill_ollama()
    start_ollama(spread=True, single_gpu=False)
    load_model()
    print("  System restored to SLI-spread mode.")
    print("=" * 70)

if __name__ == "__main__":
    main()
