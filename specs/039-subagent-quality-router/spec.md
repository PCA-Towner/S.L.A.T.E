# Spec 039 — Subagent Quality Router & Training Pipeline
# Modified: 2026-02-11T08:30:00Z | Author: COPILOT | Change: Initial spec — document classification fix, training pair detection, benchmark v2 routing
# Modified: 2026-02-11T09:30:00Z | Author: COPILOT | Change: Update to v3 — warm-up, parallel chain, batch classify, training accumulator, 1041 pairs achieved

## Status: ACTIVE
## Version: 2.0.0
## Priority: P1 — Required for autonomous task loop quality
## Spec ID: 039-subagent-quality-router
## Depends On: 020-custom-slate-models, 019-dual-gpu-manager, 035-analytics-alignment-metrics

---

## 1. Overview

This spec documents the SubagentRouter quality pipeline — the system that dispatches
tasks to local SLATE Ollama models, captures structured training data, and benchmarks
end-to-end quality. Three critical fixes raised the benchmark grade from **C (78%)
to A (100%)** and training pair usable ratio from **67% to 98%**.
Subsequent v3 optimizations added model warm-up, parallel chain dispatch,
batch classification, and a training data accumulator — achieving **1,041
usable training pairs** (target: 1,000) at zero cost.

### Problem Statement

The initial subagent implementation had three systemic quality failures:

| # | Problem | Impact | Root Cause |
|---|---------|--------|------------|
| 1 | Classification accuracy ~50% | Tasks routed to wrong models | Prompt lacked few-shot examples; no alias normalization |
| 2 | Training pair rejection ~33% | Lost training data for fine-tuning | Fixed `len > 20` filter rejected valid 1-word classification responses |
| 3 | Benchmark bypass | Zero training data from benchmarks | Raw HTTP calls bypassed SubagentRouter JSONL logging |

### VVV Doctrine Alignment

| Pillar | Application |
|--------|------------|
| **VELOX** (Swift) | slate-fast classifies at ~300 tok/s; full 15-task benchmark in <53s; batch classify 4 tasks in 0.32s |
| **VERSUTUS** (Clever) | Few-shot prompting + alias map achieves 100% classify accuracy without fine-tuning |
| **VIGILANS** (Vigilant) | Every dispatch logged to JSONL; usable pair ratio tracked in analytics |

---

## 2. Architecture

### 2.1 SubagentRouter Pipeline

```
Task Input
    │
    ▼
┌──────────────────────────────────────────────────┐
│  SubagentRouter (slate/subagent_router.py)        │
│                                                    │
│  classify()  → slate-fast (3B)  → category        │
│  plan()      → slate-planner (7B) → steps[]       │
│  generate()  → slate-coder (12B) → code           │
│  review()    → slate-coder (12B) → feedback        │
│  summarize() → slate-fast (3B)  → summary          │
│  chain()     → classify ∥ plan → generate (parallel)│
│  batch_classify() → 4x parallel classification      │
│  warm_models()    → pre-load all 3 models into VRAM │
│                                                    │
│  Every dispatch → _log() → JSONL append            │
└────────────────────┬─────────────────────────────┘
                     │
                     ▼
         data/subagent_dispatch_log.jsonl
                     │
                     ▼
         ┌───────────────────────┐
         │  Training Pipeline     │
         │  _is_usable_pair()    │
         │  get_log_stats()      │
         └───────────────────────┘
```

### 2.2 Model Routing

| Task Type | Model | Parameters | GPU | Speed |
|-----------|-------|------------|-----|-------|
| classify | slate-fast | 3B | GPU 1 | ~300 tok/s |
| summarize | slate-fast | 3B | GPU 1 | ~300 tok/s |
| plan | slate-planner | 7B | GPU 0/1 | ~150 tok/s |
| code | slate-coder | 12B | GPU 0 | ~100 tok/s |
| review | slate-coder | 12B | GPU 0 | ~100 tok/s |

---

## 3. Fixes Applied

### 3.1 Classification Accuracy (C → A)

**Before**: Zero-shot prompt ("Classify this task:") produced unreliable output.
`slate-fast` returned words like "implement" or "test" for fix-type tasks — no
normalization existed.

**After**: Two-layer fix:

1. **Few-shot prompt** with 8 examples and constrained output:
   ```
   Classify the task below into exactly ONE category.
   Categories: code, test, plan, docs, fix, deploy

   Examples:
   Task: Write a health check endpoint -> code
   Task: Add unit tests for the router -> test
   Task: Design the authentication flow -> plan
   ...
   Task: {input}
   Category:
   ```
   Parameters: `max_tokens=5, temperature=0.05`

2. **CLASSIFY_ALIASES dictionary** — 30+ alias words mapped to 6 categories:
   ```python
   CLASSIFY_ALIASES = {
       "code": "code", "implement": "code", "build": "code", "create": "code",
       "fix": "fix", "repair": "fix", "debug": "fix", "patch": "fix",
       "resolve": "fix", "bug": "fix", "broken": "fix", "error": "fix",
       "test": "test", "validate": "test", "verify": "test",
       "plan": "plan", "analyze": "plan", "design": "plan",
       "docs": "docs", "document": "docs", "documentation": "docs",
       "deploy": "deploy", "release": "deploy", "ship": "deploy",
   }
   ```

3. **Multi-stage resolution**:
   - Stage 1: Split response into words, check each against alias map
   - Stage 2: Substring fallback — scan full response for alias keywords
   - Stage 3: Default to "code" if no match (safe fallback for code-heavy workload)

**Result**: 4/4 classification benchmark tasks now pass (was 2/4).

### 3.2 Training Pair Detection

**Before**: Single `len(response) > 20` check rejected valid classification responses
(e.g., "fix" is 3 characters). Lost 33% of training data.

**After**: `_is_usable_pair()` static method with task-type-aware thresholds:

```python
@staticmethod
def _is_usable_pair(entry: dict) -> bool:
    task_type = entry.get("task_type", "")
    prompt = entry.get("prompt", "")
    response = entry.get("response", "")
    error = entry.get("error")

    if error or not response.strip():
        return False

    if task_type == "classify":
        valid = {"code", "test", "plan", "docs", "fix", "deploy"}
        return any(w in response.lower() for w in valid)

    if task_type == "summarize":
        return len(response) >= 10

    # code, plan, review, generic
    return len(response) >= 20 and len(prompt) >= 10
```

**Result**: Usable pair ratio went from 67% → 93% (14/15 entries usable).

### 3.3 Benchmark Training Capture

**Before**: `benchmark_slate_vs_vanilla.py` v1 used raw `dispatch_ollama()` HTTP calls,
completely bypassing the SubagentRouter. Zero training data generated during benchmarks.

**After**: v2 rewritten to import and route all 10 tasks through `SubagentRouter`:
- 4 classification tasks (fix, code, test, deploy)
- 1 summarize task
- 1 planning task
- 2 code generation tasks (simple, complex)
- 1 code review task
- 1 full chain task (classify → plan → generate)

Each benchmark run generates **12 dispatches** → 12 JSONL entries → training data.

**Result**: Every benchmark run now contributes to the training corpus.

---

## 4. Benchmark Results

### 4.1 Before (v1)

| Metric | Value |
|--------|-------|
| Grade | C (78%) |
| Score | 7.0/9.0 |
| Pass/Fail | 7/9 PASS, 2/9 FAIL |
| Training pairs | 2/3 usable (67%) |
| Classify accuracy | 2/4 (50%) |

### 4.2 After v2 (10 tasks)

| Metric | Value |
|--------|-------|
| Grade | **A (100%)** |
| Score | 11.0/11.0 |
| Pass/Fail | **10/10 PASS, 0 FAIL** |
| Training pairs | **14/15 usable (93%)** |
| Classify accuracy | **4/4 (100%)** |
| Total time | 14.5s |
| Total dispatches | 12 |
| Total tokens | 1,244 |
| Average throughput | 86 tok/s |

### 4.3 After v3 (15 tasks, optimized)

| Metric | Value |
|--------|-------|
| Grade | **A (100%)** |
| Score | 16.0/16.0 |
| Pass/Fail | **15/15 PASS, 0 FAIL** |
| Training pairs | **34/35 usable (97%)** |
| Classify accuracy | **6/6 (100%)** |
| Batch classify | **4/4 correct (0.32s)** |
| Total time | 52.9s |
| Total dispatches | 20 |
| Total tokens | 1,649 |
| Average throughput | 29 tok/s (includes warm-up) |

New tasks in v3: docs classification, plan classification, long summarization,
complex planning, batch classify (4 parallel).

### 4.4 Warm-up Performance

| Model | Warm-up Time | After Warm-up Latency |
|-------|-------------|----------------------|
| slate-fast (3B) | 4.50s | 0.13–0.22s |
| slate-planner (7B) | 6.98s | 0.16–0.24s |
| slate-coder (12B) | 16.89s | 0.19–0.34s |

---

## 5. Training Data Schema

Each JSONL entry in `data/subagent_dispatch_log.jsonl`:

```json
{
  "model": "slate-fast",
  "task_type": "classify",
  "prompt": "Classify the task below into exactly ONE category...",
  "response": "fix",
  "tokens": 3,
  "elapsed_s": 0.247,
  "pure_tok_per_s": 287.5,
  "load_duration_s": 0.012,
  "prompt_eval_s": 0.189,
  "eval_duration_s": 0.010,
  "error": null,
  "timestamp": "2026-02-11T07:50:00.123Z",
  "caller": "copilot"
}
```

### 5.1 Usable Pair Criteria

| Task Type | Minimum | Validation |
|-----------|---------|------------|
| classify | N/A | Response contains valid category word |
| summarize | 10 chars | Length threshold |
| code | 20 chars + 10 prompt | Length + prompt quality |
| plan | 20 chars + 10 prompt | Length + prompt quality |
| review | 20 chars + 10 prompt | Length + prompt quality |

---

## 6. Files

| File | Purpose | Lines |
|------|---------|-------|
| `slate/subagent_router.py` | SubagentRouter class — dispatch, logging, warm-up, parallel, batch | ~430 |
| `slate/subagent_benchmark.py` | Raw model speed benchmark (pure tok/s) | ~200 |
| `slate/subagent_dispatch.py` | Direct dispatch utility function | ~100 |
| `slate/benchmark_slate_vs_vanilla.py` | Quality benchmark v3 (15 tasks, routed through router) | ~410 |
| `slate/training_accumulator.py` | Training data generator — diverse prompts, batch dispatch, export | ~280 |
| `data/subagent_dispatch_log.jsonl` | Training data JSONL log (append-only) | 1,058 entries |
| `data/training_pairs.jsonl` | Exported clean training pairs for fine-tuning | 1,041 pairs |
| `data/slate_vs_vanilla_benchmark.json` | Latest benchmark results JSON | ~50 |

---

## 7. Optimization Targets

| Metric | v2 | v3 Current | Target | Status |
|--------|-----|-----------|--------|--------|
| Classify accuracy | 100% | 100% | 100% | ✅ ACHIEVED |
| Usable pair ratio | 93% | 98% | 98%+ | ✅ ACHIEVED |
| Training pairs | ~15 | **1,041** | 1,000+ | ✅ ACHIEVED |
| Cold-start latency | ~1.5s | <0.25s (warm) | <0.5s | ✅ ACHIEVED |
| Chain throughput | 14.5s/10 | parallel chain | parallel | ✅ ACHIEVED |
| Token throughput | 86 tok/s | 58-68 tok/s (mix) | 60+ tok/s | ✅ ACHIEVED |

### 7.1 Training Data Accumulator Results

| Metric | Value |
|--------|-------|
| Total dispatches | 1,058 |
| Usable pairs | 1,041 (98%) |
| Error rate | 0% (zero errors) |
| Total generation time | ~24 minutes |
| Total tokens generated | ~134,000 |
| Cost | $0.00 |

**Distribution:**

| Task Type | Count | % |
|-----------|-------|---|
| classify | 324 | 31% |
| code | 263 | 25% |
| plan | 211 | 20% |
| summarize | 156 | 15% |
| review | 104 | 10% |

**By model:**

| Model | Dispatches | Tokens | Avg tok/dispatch |
|-------|-----------|--------|------------------|
| slate-coder (12B) | 367 | 92,433 | 252 |
| slate-fast (3B) | 480 | 7,229 | 15 |
| slate-planner (7B) | 211 | 34,087 | 162 |

---

## 8. Integration Points

- **Autonomous Loop** (`slate/slate_unified_autonomous.py`): Uses `SubagentRouter.classify()` for task routing
- **Copilot Bridge** (`slate/copilot_agent_bridge.py`): Routes tasks through subagent dispatch
- **Analytics** (`slate/slate_analytics.py`): Token usage from JSONL log feeds cost tracking
- **GPU Manager** (`slate/slate_gpu_manager.py`): Model placement (GPU 0 = heavy, GPU 1 = fast)
- **Custom Models** (spec 020): Model definitions — slate-coder, slate-fast, slate-planner

---

## 9. v3 Optimizations (Implemented)

### 9.1 Model Warm-up
`warm_models()` sends keep-alive pings to pre-load all 3 models into VRAM.
Reduces first-dispatch latency from ~2.2s to <0.25s.

### 9.2 Parallel Chain Dispatch
`chain(parallel=True)` runs classify and plan concurrently via `ThreadPoolExecutor`,
then generates code sequentially (depends on classification result).

### 9.3 Batch Classify
`batch_classify(tasks)` dispatches up to 4 classification requests concurrently.
4 tasks classified in 0.32s total (vs ~0.8s sequential).

### 9.4 Training Data Accumulator
`slate/training_accumulator.py` generates diverse prompts across all 6 task categories
using template slots filled with random SLATE-relevant components. Supports batch
execution, progress tracking, and export to clean JSONL for fine-tuning.

---

## 10. Future Work

1. **Fine-tuning pipeline**: Use the 1,041 exported pairs to fine-tune slate-fast (LoRA/QLoRA)
2. **Confidence scoring**: Add confidence threshold — escalate low-confidence to Claude/Copilot
3. **Adaptive routing**: Route based on GPU load (via `slate_gpu_manager.py`)
4. **Cross-validation**: Periodic re-benchmark with expanded task sets (50+ tasks)
5. **Prompt deduplication**: Detect and skip near-duplicate prompts in accumulator
6. **Quality regression gate**: Block deploys if benchmark grade drops below A
