#!/usr/bin/env python3
"""
SLATE Parallel GPU Benchmark
============================
Tests dual-GPU load distribution by running concurrent inference requests.
Simulates high-load scenario to verify SLI-style compute splitting.

Usage:
    python slate/slate_parallel_benchmark.py --concurrency 4 --model slate-planner
"""

import time
import json
import logging
import argparse
import concurrent.futures
import statistics
import urllib.request
from typing import List, Dict
from slate.slate_gpu_manager import GPUManager

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("slate.benchmark.parallel")

# Models to test
DEFAULT_MODEL = "slate-planner"
OLLAMA_BASE = "http://127.0.0.1:11434"

def run_inference_task(task_id: int, model: str, prompt: str) -> Dict:
    """Run a single inference task."""
    start_time = time.time()
    try:
        data = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": 100,  # Generate enough tokens to cause load
                "temperature": 0.7,
                "num_gpu": 999       # Force GPU offload
            }
        }
        
        req = urllib.request.Request(
            f"{OLLAMA_BASE}/api/generate",
            data=json.dumps(data).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        
        with urllib.request.urlopen(req, timeout=120) as response:
            result = json.loads(response.read().decode('utf-8'))
            
        elapsed = time.time() - start_time
        return {
            "task_id": task_id,
            "success": True,
            "elapsed": elapsed,
            "eval_count": result.get("eval_count", 0),
            "eval_duration": result.get("eval_duration", 0)
        }
    except Exception as e:
        logger.error(f"Task {task_id} failed: {e}")
        return {
            "task_id": task_id,
            "success": False,
            "error": "Internal server error",
            "elapsed": time.time() - start_time
        }

def monitor_gpus(stop_event, gpu_mgr, interval=0.5) -> List[Dict]:
    """Monitor GPU usage in background."""
    stats = []
    while not stop_event.is_set():
        try:
            gpus = gpu_mgr.get_gpu_status()
            timestamp = time.time()
            snapshot = {
                "timestamp": timestamp,
                "gpu0_util": gpus[0]["utilization_pct"] if len(gpus) > 0 else 0,
                "gpu1_util": gpus[1]["utilization_pct"] if len(gpus) > 1 else 0,
                "gpu0_mem": gpus[0]["memory_used_mb"] if len(gpus) > 0 else 0,
                "gpu1_mem": gpus[1]["memory_used_mb"] if len(gpus) > 1 else 0,
            }
            stats.append(snapshot)
        except Exception:
            pass
        time.sleep(interval)
    return stats

def run_parallel_benchmark(concurrency: int, model: str):
    """Run parallel benchmark."""
    logger.info(f"Starting Parallel Benchmark: {concurrency} threads, model={model}")
    
    # Prompts for different "agents"
    prompts = [
        "Explain the theory of relativity in simple terms.",
        "Write a python function to calculate fibonacci sequence.",
        "Describe the architecture of a modern GPU.",
        "Analyze the impact of AI on software engineering workflows.",
        "Summarize the history of the Roman Empire.",
        "Explain how a compile-time garbage collector works.",
        "Write a poem about a robot learning to dream.",
        "Compare and contrast REST and GraphQL APIs."
    ]
    
    # Select prompts based on concurrency
    selected_prompts = [prompts[i % len(prompts)] for i in range(concurrency)]
    
    gpu_mgr = GPUManager()
    
    # Start monitor
    import threading
    stop_event = threading.Event()
    monitor_thread = None
    monitor_stats = []
    
    def monitor_wrapper():
        nonlocal monitor_stats
        monitor_stats = monitor_gpus(stop_event, gpu_mgr)
        
    monitor_thread = threading.Thread(target=monitor_wrapper)
    monitor_thread.start()
    
    # Run tasks
    start_total = time.time()
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = {executor.submit(run_inference_task, i, model, p): i for i, p in enumerate(selected_prompts)}
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
            
    elapsed_total = time.time() - start_total
    
    # Stop monitor
    stop_event.set()
    monitor_thread.join()
    
    # Analyze GPU Stats
    if monitor_stats:
        avg_g0 = statistics.mean([s["gpu0_util"] for s in monitor_stats])
        avg_g1 = statistics.mean([s["gpu1_util"] for s in monitor_stats])
        max_g0 = max([s["gpu0_util"] for s in monitor_stats])
        max_g1 = max([s["gpu1_util"] for s in monitor_stats])
        
        # Calculate load imbalance (difference in average utilization)
        imbalance = abs(avg_g0 - avg_g1)
    else:
        avg_g0, avg_g1, max_g0, max_g1, imbalance = 0, 0, 0, 0, 0
        
    # Tokens per second
    total_tokens = sum(r.get("eval_count", 0) for r in results if r["success"])
    tps = total_tokens / elapsed_total if elapsed_total > 0 else 0
    
    print("\n" + "="*60)
    print(f"  SLATE Parallel Benchmark Results ({concurrency} threads)")
    print("="*60)
    print(f"  Model:           {model}")
    print(f"  Total Time:      {elapsed_total:.2f}s")
    print(f"  Total Tokens:    {total_tokens}")
    print(f"  Throughput:      {tps:.2f} tokens/s (aggregate)")
    print("-" * 60)
    print(f"  GPU 0 Utilization: Avg {avg_g0:.1f}% (Max {max_g0}%)")
    print(f"  GPU 1 Utilization: Avg {avg_g1:.1f}% (Max {max_g1}%)")
    print(f"  Load Imbalance:    {imbalance:.1f}% (Lower is better)")
    print("-" * 60)
    
    success_count = sum(1 for r in results if r["success"])
    if success_count == concurrency:
        print("  [SUCCESS] All tasks completed.")
    else:
        print(f"  [WARNING] {concurrency - success_count} tasks failed.")
        
    print("="*60 + "\n")
    
    return {
        "concurrency": concurrency,
        "model": model,
        "tps": tps,
        "gpu0_avg": avg_g0,
        "gpu1_avg": avg_g1,
        "imbalance": imbalance
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--concurrency", type=int, default=4, help="Number of concurrent requests")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL, help="Model to test")
    args = parser.parse_args()
    
    run_parallel_benchmark(args.concurrency, args.model)
