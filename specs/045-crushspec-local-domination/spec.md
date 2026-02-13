# Spec 045: CrushSpec-001 — Local Hardware Layer Domination
<!-- Modified: 2026-02-12T04:44:00-05:00 | Author: Gemini (Antigravity) | Change: Initial spec from Grok report analysis -->
<!-- AI contributors: Add date/time + marker when modifying this file. -->

**Status**: DRAFT
**Priority**: P1
**Version**: 1.0.0
**Origin**: Grok Local Hardware Domination Report (Iteration 2, Feb 2026)

## Overview

Integrate vLLM as a high-concurrency inference backend with quantization pipelines (AWQ/GPTQ/GGUF) to achieve 10-35× throughput improvements over cloud APIs, with zero cost, zero data egress, and full privacy.

> [!IMPORTANT]
> This spec is derived from Grok's report but validated against measured benchmarks. Claims are anchored to real data, not Grok's inflated projections.

## Validated Claims (From Benchmark Data)

| Claim | Grok's Number | Measured | Status |
|-------|--------------|----------|--------|
| SynthLang word savings | 48.6% | 5.0% | ❌ REFUTED |
| BPE token savings | 70% | -30% (inflation) | ❌ REFUTED |
| Stacked compression | 99.2% | -24.5% | ❌ REFUTED |
| Semantic fidelity | 100% | 94.3% | ✅ CONFIRMED |
| Semantic terse savings | N/A | 51.8% | ✅ NEW WIN |
| CJK density | savings | -180% (inflation) | ❌ REFUTED |

## Architecture

```
┌─────────────────────────────────────────────────┐
│              unified_ai_backend.py               │
│  Priority: vLLM → Ollama → LMStudio → Foundry  │
│           → cloud (only if allowed)              │
├──────────┬──────────┬──────────┬────────────────┤
│  vLLM    │  Ollama  │  LMStudio│  Cloud APIs    │
│  :8000   │  :11434  │  :1234   │  External      │
│  AWQ/    │  GGUF    │  Any     │  $$$           │
│  GPTQ    │  native  │  format  │                │
└──────────┴──────────┴──────────┴────────────────┘
```

## Components

### 1. vLLM Backend (`slate_vllm_backend.py`)
- OpenAI-compatible API server management
- PagedAttention for efficient KV-cache
- Continuous batching for concurrent requests
- CUDA Graphs warmup for repeated prompt shapes
- Marlin kernels for quantized models
- Auto-fallback to Ollama when unavailable

### 2. Auto-Quantization Pipeline
Extension of `slate_hardware_optimizer.py`:
- **AWQ** (4-bit): Best for agentic/instruction tasks — salient weight protection
- **GPTQ** (4-bit): Best for throughput-intensive batch inference
- **GGUF Q4_K_M**: Best for edge/CPU deployment, Ollama native
- Auto-select based on GPU VRAM and task type

### 3. Distillation Hooks
- Teacher → student model pipeline (HuggingFace recipes)
- Black-box distillation from latest open weights
- Students: 7B-32B models optimized for tool-calling/swarming
- Integration with `slate_model_trainer.py`

### 4. Cloud Comparison Benchmarks
Extension of `benchmark_suite.py`:
- TPS (tokens/sec) comparison
- E2E latency comparison (local <300ms vs cloud 600-2000ms)
- Cost/privacy scoring
- Published to `.slate_benchmark_results.jsonl`

## Success Criteria

| Metric | Target | Source |
|--------|--------|--------|
| vLLM TPS (3B model) | >100 tok/s | Live benchmark |
| vLLM TPS (70B AWQ 4-bit) | >30 tok/s | Live benchmark |
| E2E latency (local) | <500ms p95 | Measured |
| Cost per 1M tokens | $0.00 | By design |
| Data egress | 0 bytes | By design |
| Privacy score | 100% | Local-only |
| Backend fallback time | <2s | Measured |
| Test coverage new code | >80% | pytest |

## Dependencies

- Spec 040: One-Shot Hardware Benchmark (COMPLETED)
- Spec 042: Interface Systems + Unified OllamaClient
- `slate/unified_ai_backend.py`: Provider routing
- `slate/slate_hardware_optimizer.py`: GPU detection
- `slate/benchmark_safety.py`: Thermal/VRAM guards

## Security

- All inference LOCAL (127.0.0.1)
- ActionGuard enforced for all operations
- No external API calls unless explicitly allowed
- Event-sourced logging (spec 041 compliant)
- Post-quantization quality gates (eval threshold)

## Lifecycle

DRAFT (now) → SPECIFIED (after review) → PLANNED → IMPLEMENTING → COMPLETED
