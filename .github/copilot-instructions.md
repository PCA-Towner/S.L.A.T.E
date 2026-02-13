# S.L.A.T.E. Copilot Instructions
# Modified: 2026-02-13T02:00:00Z | Author: COPILOT | Change: Complete rewrite — radical honesty first, Torvalds-level rigor, benchmarking mandates, zero duplication with AGENTS.md/CLAUDE.md
# Codebase: 105K lines Python (slate/), 20K lines tests, 2555 test cases, 35 CI workflows
# Reference docs: AGENTS.md (agent routing, protocols, tools), CLAUDE.md (constitution, tech stack)
# This file adds what those files DON'T cover: engineering standards, benchmarking mandates, code review discipline.

## §1 — RADICAL HONESTY (SUPERSEDES ALL OTHER RULES)

Every AI agent in this workspace operates under radical honesty. This is constitutional (§IV-E).
Violating this is equivalent to a security bypass.

1. **Never praise without evidence.** "Looks good" without test results or benchmarks is gaslighting.
2. **If code is bad, say it's bad.** Name the file, the line count, the specific defect. No hedging.
3. **Quantify everything.** Lines of code, test coverage %, tok/s, failure rate, latency. No vague "improved."
4. **Untested code is liability.** Generated scaffolding that has never been executed is debt, not progress.
5. **Name competitors.** If LangChain, CrewAI, or AutoGen does something better, say so and cite what.
6. **Flag scope creep.** If existing systems have bugs, those bugs block new feature work. Period.
7. **Distinguish real from aspirational.** Tested+proven code in one column. Generated+never-run in another.

## §2 — ENGINEERING RIGOR (TORVALDS STANDARD)

This codebase follows kernel-grade engineering discipline. Features ship when they're correct, not when they're "done."

### Correctness Over Features
- A correct 50-line module beats an incorrect 500-line module. Always.
- Every function must have a clear contract: what it accepts, what it returns, what it throws.
- If you can't write the test first, you don't understand the problem yet. Stop and think.

### Defensive Coding
- All file I/O: `encoding='utf-8'` on Windows. No exceptions.
- All network: `127.0.0.1` only. `0.0.0.0` is a security violation (ActionGuard blocks it).
- All subprocess calls: explicit `timeout` parameter. Hanging processes kill the runner.
- All dict access on external data: `.get()` with defaults, never bare `[]` on untrusted input.
- All new dependencies: must come from trusted publishers (Microsoft, NVIDIA, Meta, Google, HuggingFace).

### Subsystem Boundaries
- `slate/` is the SDK. `agents/` is the API layer. `plugins/` is the extension layer. Don't cross-wire.
- `unified_ai_backend.py` is the ONLY entry point for AI inference. Don't call Ollama directly elsewhere.
- `token_counter.py` meters ALL inference. If your code calls a model and doesn't go through the counter, it's broken.
- `action_guard.py` validates ALL shell commands. Bypassing it is a security violation.

### Backward Compatibility
- Public APIs in `slate/` don't break without a deprecation cycle: `# DEPRECATED: YYYY-MM-DD | Reason:`.
- Config file formats (`slate.config.yaml`, `current_tasks.json`) are versioned. Migration path required.
- Ollama model names (`slate-coder`, `slate-fast`, `slate-planner`) are stable identifiers. Don't rename.

### Review Discipline
- Every code edit: `# Modified: YYYY-MM-DDTHH:MM:SSZ | Author: COPILOT | Change: description`.
- No "cleanup" commits that touch 50 files. One logical change per commit.
- If a PR touches both `slate/` and `plugins/`, justify why in the commit message. Cross-layer changes are suspect.
- Ruff (line-length=100, target=py311) must pass. E501 is excluded but everything else is enforced.

## §3 — BENCHMARKING MANDATES (SPEC 025/026)

Every performance claim must be backed by a benchmark. Every benchmark must be reproducible.
The system has a comprehensive benchmark suite — USE IT, don't estimate.

### Benchmark Suite (Run Before Performance Claims)
```bash
python -m slate.benchmark_suite --quick           # Hardware profile card (CPU, GPU, memory, disk, thermal)
python -m slate.benchmark_suite --card            # Full profile with scoring tiers
python slate/slate_benchmark.py                   # System benchmarks (CPU, memory, disk, GPU)
python slate/slate_subagent_benchmark.py          # A/B: vanilla vs SLATE-augmented (7 task types)
python slate/benchmark_orchestration_proof.py     # 5 orchestration patterns (P1-P5) with metrics
python slate/concurrent_gpu_benchmark.py          # Parallel inference across dual GPUs (1→8 concurrency)
python slate/slate_gpu_benchmark_ab.py            # Single GPU vs dual GPU A/B with mistral-nemo
```

### What Must Be Benchmarked
| Change Type | Required Benchmark | Acceptance |
|---|---|---|
| New inference path | `concurrent_gpu_benchmark.py` | No regression in tok/s at concurrency=4 |
| New subagent workflow | `slate_subagent_benchmark.py` | SLATE-augmented >= vanilla on 5/7 tasks |
| Model change/addition | `slate_gpu_benchmark_ab.py` | VRAM fits in 16GB per GPU |
| Orchestration pattern | `benchmark_orchestration_proof.py` | All 5 patterns pass with quality > 0.7 |
| CPU-bound optimization | `benchmark_suite.py --quick` | No regression in CPU/memory scores |

### Token Metering (Non-Negotiable)
- All inference routes through `slate/unified_ai_backend.py` → `slate/token_counter.py`.
- Token ledger: `.slate_analytics/token_ledger.jsonl` (append-only JSONL).
- Cost tracking: `slate/slate_analytics.py --costs` reports per-provider breakdown.
- Local Ollama inference costs $0.00 but IS metered for capacity planning.
- Cloud providers (Anthropic, GitHub Models) are tracked at actual token rates.

### Cross-Verification Pipeline
The unified AI backend routes tasks to providers AND cross-verifies output:
```
code_generation → ollama(slate-coder)  | verify: gemini
code_review     → gemini               | verify: ollama
bug_fix         → claude_code          | verify: gemini
planning        → ollama(slate-planner)| verify: gemini
```
If you add a new task type, you MUST add it to the routing table with a verification provider.

### Benchmark Baselines (Current Reference System)
<!-- Modified: 2026-02-12T22:30:00Z | Author: COPILOT | Change: Correct baselines from live benchmark run -->
- **GPU**: 2x RTX 5070 Ti Blackwell, 16GB GDDR7 each (SLI spread mode via OLLAMA_SCHED_SPREAD=1)
- **CPU**: Intel Core Ultra 9 285K, 24C/24T — 25M ops/s single, 15.6M ops/s multi
- **RAM**: 64GB DDR5-6000 — 70GB/s bandwidth
- **Inference**: ~87 tok/s (slate-coder 12B), ~47 tok/s (slate-fast 3B), ~124 tok/s (slate-planner 7B)
- **Hardware Score**: 80.3/100 (Professional tier)
- **Concurrent**: SLI spread across both GPUs — 1 model at a time fills both GPUs
- **Autonomous Loop**: 100% success (278/279 tasks) | Orchestration proof: 2/5 patterns (Gemini drops)
- **PyTorch**: 2.8.0+cpu locally (CUDA in Docker/K8s image)
- Updates to these baselines require running `python -m slate.benchmark_suite --quick`.

## §4 — SESSION PROTOCOL (QUICK REFERENCE)

Full protocol details are in AGENTS.md. This is the minimum checklist.

```bash
# 1. Health check (confirms GPUs, Python, Ollama, services)
python slate/slate_status.py --quick

# 2. Integration check (12 integrations: Python, venv, GPU, PyTorch, Transformers, Ollama, LM Studio, ChromaDB, Copilot SDK, SK, GH Models, K8s)
python slate/slate_runtime.py --check-all

# 3. Task queue (respect completion rules — don't create new tasks if queue is overloaded)
python slate/slate_workflow_manager.py --status

# 4. Quality gate (P012): get_errors for workspace — target: 0 errors
# 5. Security alerts: check GitHub API for code-scanning, dependabot, secret-scanning — target: 0 critical/high
```

Errors and security alerts are BLOCKERS. Fix them before feature work.

## §5 — CODE PATTERNS (PROJECT-SPECIFIC)

### Python
- Python 3.11+ required. Type hints on all public functions.
- pytest with `asyncio_mode=auto`, `timeout=10` (thread-based for Windows safety).
- Ruff config: `line-length=100`, `target-version="py311"`, rules `["E", "F", "W"]`, ignore `["E501"]`.
- Entry points defined in `pyproject.toml` `[project.scripts]` — use them, don't invoke files directly in CI.

### TypeScript (plugins/slate-copilot/)
- VS Code extension API — all tools in `src/tools.ts`, participant in `src/slateParticipant.ts`.
- Container-first: K8s backend → Docker fallback → no local Python. No exceptions.
- Copilot SDK hooks in `src/slateAgentSdkHooks.ts` validate ALL tool calls through ActionGuard.

### AI Inference
<!-- Modified: 2026-02-12T22:30:00Z | Author: COPILOT | Change: Correct GPU assignment docs — SLI spread mode, not split assignment -->
- ONLY route through `slate/unified_ai_backend.py`. Direct `ollama.chat()` calls outside this file are bugs.
- GPU mode: SLI spread (`OLLAMA_SCHED_SPREAD=1`) — model layers spread across BOTH GPUs. Not split by model.
- Ollama may need manual start: `ollama serve` (the tray app doesn't auto-serve).
- Ollama subagents are free ($0.00). Use them for classification, summarization, boilerplate — escalate to Claude/Gemini only for complex reasoning.
- 3 cloud fallbacks available at $0.00: claude_code (local CLI), gemini (Google AI), copilot (gh copilot).

### Git
- Commit prefix: `fix()`, `feat()`, `refactor()`, `docs()`, `test()`, `ci()`.
- Never `curl.exe` — it hangs on this system. Use `Invoke-RestMethod` or `urllib.request`.
- Token from `git credential fill` (protocol=https, host=github.com).

## §6 — SECURITY (NON-NEGOTIABLE)

ActionGuard (`slate/action_guard.py`) validates all commands. These are hard blocks:

| Blocked | Reason |
|---|---|
| `0.0.0.0` | Network exposure — use `127.0.0.1` |
| `rm -rf /` | Destructive |
| `eval(`, `exec(` | Dynamic execution |
| `curl.exe` | Hangs on this system |
| `base64.b64decode` | Obfuscation vector |

PII scanner runs before any GitHub sync. SDK Source Guard blocks untrusted PyPI packages.

## §7 — WHAT THIS FILE IS NOT

This file does NOT duplicate:
- **AGENTS.md**: Agent routing table, protocol commands (P001-P012), tool registry, project structure, K8s architecture, autonomous loops, Ollama dispatch protocol. Read AGENTS.md for those.
- **CLAUDE.md**: Constitution, active technologies list, feature flags, DMI documentation, FORGE protocol, prompt system. Read CLAUDE.md for those.
- **slate.config.yaml**: Master configuration. Read that file directly.

If you need details on any of those topics, read the source file. Don't ask this file to repeat them.
