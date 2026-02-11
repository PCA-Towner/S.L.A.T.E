# Spec 040: One-Shot Hardware-Aware Benchmark
<!-- Modified: 2026-02-11T00:00:00Z | Author: Claude Opus 4.6 | Change: Initial specification -->

**Status**: complete
**Priority**: P1
**Version**: 1.0.0

## Overview

A single-invocation benchmark that exercises real SLATE workloads across the dual-GPU system. Every sub-benchmark maps to actual pending work — any success is a concrete win for the project, not synthetic load.

## Design Philosophy

**"Any success is a win"** — Each benchmark phase performs real, useful work:
1. Inference through the newly unified OllamaClient validates the consolidation
2. Embedding generation populates ChromaDB for real RAG queries
3. Prompt compression measures actual CLAUDE.md optimization
4. Multi-model GPU placement validates dual-GPU load balancing
5. Code classification via Deep Magic tests production-ready intelligence

## Hardware Awareness

The benchmark auto-detects and reports:
- GPU count, architecture, VRAM per device (nvidia-smi)
- GPU utilization % during each phase (polled)
- VRAM allocation before/after each phase
- Inference tokens/sec per GPU
- PyTorch CUDA device properties (compute capability, SM count)
- System memory usage
- Total power draw during benchmark

## Benchmark Phases

### Phase 1: Unified OllamaClient Health (validates spec 040 prerequisite)
- `slate_core.ollama_client.OllamaClient.is_running()` — verify Ollama is alive
- `list_models()` — enumerate available models
- `running_models()` — check GPU-resident models
- **Win condition**: Shared client works, all 4 consumers can reach Ollama

### Phase 2: Single-GPU Inference Latency
- Generate via `slate-fast` (3B) — short prompt, measure tokens/sec
- Generate via `slate-coder` (12B) — code analysis prompt, measure tokens/sec
- Record: first-token latency, total generation time, eval_count, GPU utilization
- **Win condition**: Any successful generation through unified client

### Phase 3: Dual-GPU Model Spread
- Load `slate-fast` on GPU 0, `slate-coder` on GPU 1
- Issue parallel requests to both models simultaneously
- Measure: per-GPU VRAM usage, combined throughput, load balance ratio
- **Win condition**: Both GPUs active simultaneously with >10% utilization each

### Phase 4: Embedding + ChromaDB (real RAG work)
- Embed 10 SLATE source files using `nomic-embed-text`
- Store in ChromaDB collection `benchmark_embeddings`
- Query: "How does SLATE route AI tasks?" — measure retrieval latency
- **Win condition**: Embeddings stored, semantic search returns relevant results

### Phase 5: Prompt Compression (real optimization)
- Compress CLAUDE.md through `slate_prompt_compress.py` strategies
- Measure: compression ratio, processing time, token reduction
- **Win condition**: Compression ratio > 2.0x

### Phase 6: Code Intelligence (Deep Magic classification)
- Classify 5 real SLATE modules through the Deep Magic integrator
- Measure: classification accuracy, processing time per file
- **Win condition**: At least 3/5 files successfully classified

## Output Format

```
SLATE ONE-SHOT BENCHMARK v1.0
==============================
Hardware: 2x NVIDIA RTX 5070 Ti | 16GB VRAM each | Blackwell (sm_120)
System:   {CPU} | {RAM}GB RAM | Windows 11
Ollama:   {model_count} models | {running_count} loaded

Phase 1: OllamaClient Health .......... PASS  (28ms)
Phase 2: Single-GPU Inference .......... PASS  (slate-fast: 42 tok/s, slate-coder: 18 tok/s)
Phase 3: Dual-GPU Spread ............... PASS  (GPU0: 63%, GPU1: 47%, combined: 55 tok/s)
Phase 4: Embedding + ChromaDB .......... PASS  (10 files, 384-dim, query: 12ms)
Phase 5: Prompt Compression ............ PASS  (CLAUDE.md: 5.6x ratio, 89ms)
Phase 6: Deep Magic Classification ..... PASS  (5/5 classified, avg 340ms)

WINS: 6/6 | TOTAL TIME: 34.2s | PEAK VRAM: 14.1GB/32GB | PEAK GPU: 89%
```

## Success Criteria

| Criterion | Threshold |
|-----------|-----------|
| At least 1 phase passes | Minimum viable |
| All phases pass | Full success |
| Tokens/sec > 20 (3B model) | Inference healthy |
| Dual-GPU both >10% util | Load balancing works |
| Compression > 2.0x | Prompt system functional |
| Benchmark completes <120s | Performance acceptable |

## Dependencies

- Spec 039: Subagent Quality Router (model definitions)
- `slate_core/ollama_client.py`: Unified client (just completed)
- `slate/slate_gpu_manager.py`: GPU detection
- `slate/slate_prompt_compress.py`: Compression engine
- `slate/deep_magic_integrator.py`: Code classification

## Verification

- [ ] Benchmark runs end-to-end without crash
- [ ] Hardware detection accurate (matches nvidia-smi)
- [ ] Each phase reports timing and resource usage
- [ ] Results machine-parseable (JSON output option)
- [ ] At least 1 phase produces a real project win
