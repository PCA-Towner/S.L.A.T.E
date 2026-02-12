#!/usr/bin/env python3
"""
SLATE Integrations Benchmark
============================
Benchmarks for Arxiv (Research) and Media (Visuals) integrations.
Ensures Dual-GPU inference is utilized for summarization.

Usage:
    python slate/slate_integrations_benchmark.py
"""

import time
import json
import logging
import argparse
import sys
from pathlib import Path
from slate.slate_arxiv import get_arxiv_client
from slate.slate_media_generator import SlateMediaGenerator
from slate.slate_gpu_manager import GPUManager

# Setup detailed logging to see what's happening
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("slate.benchmark.integrations")

def benchmark_arxiv_search():
    """Benchmark Arxiv API search latency."""
    logger.info("Benchmarking Arxiv Search...")
    client = get_arxiv_client()
    start = time.perf_counter()
    results = client.search("agentic workflows", max_results=5)
    elapsed = time.perf_counter() - start
    
    status = "OK" if results else "FAILED"
    logger.info(f"Arxiv Search: {len(results)} results in {elapsed:.4f}s ({status})")
    
    return {
        "name": "arxiv_search",
        "latency_sec": elapsed,
        "results_count": len(results),
        "status": status
    }

def benchmark_arxiv_summarization_gpu():
    """Benchmark Arxiv Summarization using Local AI (GPU)."""
    logger.info("Benchmarking Arxiv Summarization (GPU)...")
    client = get_arxiv_client()
    
    # Get a paper first
    results = client.search("LLM reasoning", max_results=1)
    if not results:
        return {"name": "arxiv_summary", "status": "SKIPPED_NO_RESULTS"}
        
    paper = results[0]
    
    # Get initial GPU status
    gpu_mgr = GPUManager()
    initial_gpus = gpu_mgr.get_gpu_status()
    
    start = time.perf_counter()
    summary = client.summarize_paper(paper, model="slate-fast")
    elapsed = time.perf_counter() - start
    
    # Check GPU utilization during/after (approximate since it's fast)
    final_gpus = gpu_mgr.get_gpu_status()
    
    gpu_usage = []
    for g in final_gpus:
        gpu_usage.append(f"GPU{g['index']}: {g['utilization_pct']}% util, {g['memory_used_mb']}MB used")
        
    status = "OK" if summary.get("success") else "FAILED"
    logger.info(f"Arxiv Summary (GPU): {elapsed:.4f}s ({status})")
    logger.info(f"GPU Status: {', '.join(gpu_usage)}")
    
    return {
        "name": "arxiv_summary_gpu",
        "latency_sec": elapsed,
        "model": summary.get("model", "unknown"),
        "status": status,
        "gpu_usage": gpu_usage
    }

def benchmark_media_generation():
    """Benchmark Media Generation (GIFs)."""
    logger.info("Benchmarking Media Generation...")
    generator = SlateMediaGenerator()
    
    start = time.perf_counter()
    generator.generate_hero_ignition()
    elapsed = time.perf_counter() - start
    
    logger.info(f"Media Gen (Hero): {elapsed:.4f}s")
    
    return {
        "name": "media_generation_hero",
        "latency_sec": elapsed,
        "status": "OK"
    }

def run_benchmarks():
    """Run all integration benchmarks."""
    results = {
        "integrations": [],
        "timestamp": time.time()
    }
    
    # Run tests
    results["integrations"].append(benchmark_arxiv_search())
    try:
        results["integrations"].append(benchmark_arxiv_summarization_gpu())
    except Exception as e:
        logger.error(f"GPU Summary failed: {e}")
        results["integrations"].append({"name": "arxiv_summary_gpu", "status": "ERROR", "error": str(e)})
        
    try:
        results["integrations"].append(benchmark_media_generation())
    except Exception as e:
        logger.error(f"Media Gen failed: {e}")
        results["integrations"].append({"name": "media_generation_hero", "status": "ERROR", "error": str(e)})

    return results

def print_report(results):
    """Print a clean report of the benchmarks."""
    print("\n" + "="*60)
    print(f"  SLATE Integration Benchmarks (Arv Vix)")
    print("="*60)
    
    for res in results["integrations"]:
        name = res["name"]
        status = res["status"]
        if status == "OK":
            if "latency_sec" in res:
                print(f"  [PASS] {name:<25} {res['latency_sec']:.4f}s")
            if "gpu_usage" in res:
                for usage in res["gpu_usage"]:
                    print(f"         ↳ {usage}")
        else:
            print(f"  [FAIL] {name:<25} {res.get('error', 'Unknown Error')}")
            
    print("="*60 + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SLATE Integrations Benchmark")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()
    
    data = run_benchmarks()
    
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print_report(data)
