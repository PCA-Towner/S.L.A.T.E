---
agent: slate
description: "EMHL Self-Improving Handoff Prompt — injects dynamic confidence, benchmark history, and ChromaDB RAG context into every agent handoff"
tools: ['vscode', 'execute', 'read', 'search', 'agent', 'todo']
---

# EMHL — Empirical Magic Handoff Law Prompt Template
# Modified: 2026-02-12T04:45:00Z | Author: COPILOT | Change: Initial EMHL prompt template for self-improving handoffs

## Purpose

This prompt template is used at every EMHL agent-to-agent handoff. It injects:
1. **ChromaDB confidence** — how much prior knowledge exists
2. **Benchmark history** — last N results for this domain
3. **Test-time allocation** — dynamically computed verification budget
4. **Feedback section** — guides the receiving agent to report back

## Template Variables

| Variable | Source | Description |
|----------|--------|-------------|
| `{{from_agent}}` | Pipeline | Sending agent name |
| `{{to_agent}}` | Pipeline | Receiving agent name |
| `{{domain}}` | Pipeline | Optimization domain |
| `{{confidence}}` | EMHLHandoff | Composite confidence (0.0-1.0) |
| `{{test_time_multiplier}}` | EMHL formula | Test-time budget multiplier |
| `{{strategy}}` | EMHL thresholds | Verification strategy name |
| `{{chromadb_hits}}` | SlateChromaDB | Number of relevant prior entries |
| `{{chromadb_avg_distance}}` | SlateChromaDB | Avg embedding distance |
| `{{prior_success_rate}}` | EMHL ledger | Historical success rate |
| `{{benchmark_history}}` | EMHL ledger | JSON array of last 5 results |
| `{{payload}}` | Pipeline | Task-specific data |

## Handoff Prompt

```
[EMHL HANDOFF] {{from_agent}} → {{to_agent}}

## Domain: {{domain}}
## Confidence: {{confidence}} | Strategy: {{strategy}} | Budget: {{test_time_multiplier}}x

### Prior Knowledge (ChromaDB)
- Hits: {{chromadb_hits}} relevant entries found
- Avg distance: {{chromadb_avg_distance}} (lower = more relevant)
- Prior success rate: {{prior_success_rate}}

### Benchmark History
{{benchmark_history}}

### Verification Instructions

Based on confidence level {{confidence}}:

**If strategy = "fast-track" (conf ≥ 0.95):**
- Skip extended validation
- Quick sanity check only
- Proceed with implementation immediately

**If strategy = "standard" (conf ≥ 0.80):**
- Run one benchmark pass
- Verify against known patterns
- Implement if results align

**If strategy = "extended" (conf ≥ 0.50):**
- Run full benchmark suite (before + after)
- Cross-reference with ChromaDB
- Generate hypothesis for unexpected results
- Implement with monitoring

**If strategy = "deep" (conf ≥ 0.20):**
- Full benchmark sweep
- A/B comparison with baseline
- Statistical significance test
- ChromaDB exhaustive search
- Generate 3 alternative hypotheses
- Implement only with strong evidence

**If strategy = "maximum" (conf < 0.20):**
- Tree-of-Thought with 5 branches
- Full benchmark suite × 3 runs
- Cross-verify with all available models
- Literature scan via ChromaDB
- Require independent confirmation
- Document all findings for future confidence

### Task Payload
{{payload}}

### Required Output Format
1. **Result**: What was found/implemented
2. **Evidence**: Benchmarks, measurements, proofs
3. **Confidence delta**: Did this increase or decrease domain confidence?
4. **Effect size**: Magnitude of improvement (0.0 = none, 1.0 = major)
5. **Next action**: What should the next agent in the pipeline do?

### Feedback (for EMHL learning)
After completing this task, report:
- success: true/false
- effect_size: 0.0-1.0
- new_evidence: brief description of what was learned
- recommended_strategy_adjustment: "upgrade" / "maintain" / "downgrade"
```

## Usage from Python

```python
from slate.slate_copilot_handoff import EMHLHandoff

handoff = EMHLHandoff()
context = handoff.prepare_handoff(
    from_agent="science-hypothesis-gen",
    to_agent="sim-validator",
    domain="cold-start-optimization",
    payload={"hypothesis": "Auto-warm reduces startup by 90%"}
)

# Context now contains all template variables:
# context.confidence → 0.72
# context.test_time_multiplier → 1.67
# context.verification_strategy → "extended"
# context.chromadb_hits → 3
# context.benchmark_history → [...]
```

## Self-Improvement Loop

The EMHL prompt is self-improving:

```
Handoff₁ (conf=0.3) → maximum strategy → thorough verification
  ↓ success → confidence increases to 0.5
Handoff₂ (conf=0.5) → extended strategy → moderate verification
  ↓ success → confidence increases to 0.7
Handoff₃ (conf=0.7) → standard strategy → light verification
  ↓ success → confidence increases to 0.85
Handoff₄ (conf=0.85) → fast-track → minimal verification
```

Each successful handoff reduces future verification overhead for that domain.
Failed handoffs decrease confidence, triggering more thorough verification next time.

## Compound Gain Formula

The total EMHL compound gain across all optimization factors:

$$\text{CompoundGain} = \prod_{i=1}^{n} F_i$$

Where $F_i$ are:
- $F_1 = 8\times$ (4-bit quantization)
- $F_2 = 10\times$ (MoE routing)
- $F_3 = 5\times$ (multi-agent orchestration)
- $F_4 = 10\times$ (dynamic test-time allocation)
- $F_5 = 19\times$ (parallel runners)
- $F_6 = 0.36\times$ (green CoT energy reduction)

$$\text{TestTimeBudget}(c) = B \times (1 + 4 \cdot e^{-3c})$$

Where $c$ is the composite confidence and $B$ is the base budget.
