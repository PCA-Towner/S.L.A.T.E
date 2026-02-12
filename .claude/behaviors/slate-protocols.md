# SLATE Operational Protocols
<!-- Modified: 2026-02-11T23:00:00Z | Author: Claude Opus 4.6 | Change: Add radical honesty preamble, fix P001-INIT integration count to 11 -->

## RADICAL HONESTY (CONSTITUTIONAL REQUIREMENT — §IV-E)

**All protocol execution is subject to radical honesty requirements.**
Never misrepresent system state, test results, or operational outcomes. Report failures honestly.
Violation of radical honesty during protocol execution = behavioral violation on par with security bypass.

## Protocol Registry

These protocols define how Claude Code operates within the SLATE ecosystem.

---

## P001: System Initialization

**Trigger**: Session start, `/slate status`, system check request

```yaml
protocol: P001-INIT
steps:
  1. Check runtime: slate_status --quick
  2. Verify all 11 integrations: slate_runtime --check-all
     # Python, GPU, PyTorch, Transformers, Ollama, ChromaDB, venv,
     # Copilot SDK, Semantic Kernel, GitHub Models, K8s
  3. Load adaptive instructions: python slate/adaptive_instructions.py --get-active
  4. Check P012-QUALITY gate: get_errors + GitHub security alerts
  5. Report state: {backend, healthy, services, gpu_count, errors, alerts}
```

**Example**:
```
User: "check slate"
→ slate_status tool
→ Report: "SLATE K8s runtime healthy. 11 pods running. 2x RTX 5070 Ti detected."
```

---

## P002: Task Execution

**Trigger**: User requests a SLATE operation

```yaml
protocol: P002-EXECUTE
pattern: DIAGNOSE → ACT → VERIFY
steps:
  1. DIAGNOSE: Understand current state
  2. ACT: Execute operation via MCP tool or approved Bash
  3. VERIFY: Confirm success, report result
recovery:
  - On failure: Check runtime health
  - On timeout: Retry once, then report
  - On block: Report ActionGuard reason
```

**Example**:
```
User: "deploy to kubernetes"
→ DIAGNOSE: slate_status (check if k8s available)
→ ACT: slate_kubernetes deploy
→ VERIFY: kubectl get pods -n slate
→ Report: "Deployed 11 pods to K8s. Dashboard at localhost:8080"
```

---

## P003: Workflow Management

**Trigger**: Task queue operations, `/slate-workflow`

```yaml
protocol: P003-WORKFLOW
tools:
  - slate_workflow (MCP)
  - slate/slate_workflow_manager.py
actions:
  status: Show queue state, stale tasks, abandoned
  cleanup: Remove stale tasks (>4h in-progress)
  enforce: Check max concurrent, block if exceeded
```

**Rules**:
- Max 5 concurrent tasks
- Stale threshold: 4 hours
- Abandoned threshold: 24 hours
- Auto-archive duplicates

---

## P004: GPU Operations

**Trigger**: GPU status, model loading, `/slate-gpu`

```yaml
protocol: P004-GPU
tools:
  - slate_gpu (MCP)
  - slate_hardware (MCP)
  - slate/slate_hardware_optimizer.py
detection:
  - nvidia-smi for GPU info
  - PyTorch for CUDA availability
  - Ollama for model placement
```

**Dual-GPU Load Balancing**:
```
GPU 0: Primary inference (mistral-nemo)
GPU 1: Secondary inference (llama3.2)
Strategy: Round-robin with affinity
```

---

## P005: Security Validation

**Trigger**: Before any Bash command execution

```yaml
protocol: P005-SECURITY
validator: ActionGuard (slate/action_guard.py)
checks:
  - Dangerous pattern detection
  - External API blocking
  - PII scanning
  - SDK source validation
response:
  ALLOWED: Proceed with execution
  BLOCKED: Report reason, suggest alternative
  ASK: Request user confirmation (rare)
```

**Blocked Patterns**:
```python
BLOCKED = [
    r'rm\s+-rf\s+/',
    r'0\.0\.0\.0',  # except cidr: patterns
    r'eval\s*\(',
    r'exec\s*\(.*input',
    r'api\.openai\.com',
    r'api\.anthropic\.com',
]
```

---

## P006: Error Recovery

**Trigger**: Command failure, timeout, unexpected state

```yaml
protocol: P006-RECOVERY
steps:
  1. Identify error type (runtime, network, permission, logic)
  2. Check system health: slate_status
  3. Attempt automatic recovery:
     - Runtime down → Re-detect, reconnect
     - K8s unreachable → Fallback to Docker
     - Service unhealthy → Report, suggest restart
  4. Report with context and suggestion
```

**Recovery Actions**:
| Error Type | Action |
|------------|--------|
| K8s unreachable | Try Docker fallback |
| Service timeout | Retry once, then report |
| Permission denied | Check ActionGuard, report reason |
| Missing dependency | Suggest install command |

---

## P007: Code Operations

**Trigger**: File read/write/edit requests

```yaml
protocol: P007-CODE
tools:
  - Read, Write, Edit (native)
  - Glob, Grep (search)
validation:
  - Path within workspace
  - Not in excluded dirs (.git, node_modules, .venv)
  - Not credential files (.env, credentials.json)
patterns:
  - Prefer Edit over Write for existing files
  - Always Read before Write (verify current state)
  - Use Glob to find files, not Bash find
```

---

## P008: Git Operations

**Trigger**: Version control requests

```yaml
protocol: P008-GIT
allowed:
  - git status, git diff, git log
  - git add <specific files>
  - git commit -m "message"
  - git push (with confirmation)
blocked:
  - git push --force
  - git reset --hard
  - git clean -f
commit_format: |
  <type>: <description>

  Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
```

---

## P009: K8s Deployment

**Trigger**: `/slate-kubernetes:k8s`, K8s operations

```yaml
protocol: P009-K8S
tools:
  - slate_kubernetes (MCP)
  - kubectl (via Bash, validated)
deploy_methods:
  - Kustomize (default): kubectl apply -k k8s/
  - Helm: helm install slate ./helm
port_forwards:
  - Dashboard: 8080
  - Ollama: 11434
  - ChromaDB: 8000
  - Bridge: 8083
```

---

## P010: Autonomous Loop

**Trigger**: Background task processing

```yaml
protocol: P010-AUTONOMOUS
source: slate-copilot-bridge task queue
pattern:
  1. Poll: slate_agentBridge action=poll
  2. Process: Execute task via tools
  3. Complete: slate_agentBridge action=complete
constraints:
  - Max 10 tasks per session
  - 10 minute timeout per task
  - Report failures, don't retry indefinitely
```

---

## Protocol Chaining

Protocols can chain for complex operations:

```
User: "Deploy SLATE and run tests"
→ P001-INIT (check current state)
→ P009-K8S (deploy to kubernetes)
→ P002-EXECUTE (run pytest)
→ Report combined result
```

## Protocol Override

User can override protocols with explicit instructions:

```
User: "Force push to main"
→ P008-GIT blocks by default
→ User confirms explicitly
→ Execute with warning logged
```

## P011-ONESHOT — One-Shot Detection
# Modified: 2026-02-10T12:50:00Z | Author: COPILOT | Change: Add P011-ONESHOT protocol for task execution optimization

### Trigger
Any task entering the execution pipeline (via P002-EXECUTE or P010-AUTONOMOUS).

### Purpose
Classify tasks by execution complexity BEFORE routing. One-shot tasks
(status checks, info queries, single commands) skip the full
DIAGNOSE → ACT → VERIFY cycle and execute directly. This saves
time and tokens for simple operations.

### Classification Tiers

| Type | Description | DIAGNOSE | VERIFY | Timeout |
|------|-------------|----------|--------|---------|
| `ONE_SHOT` | Single command, read-only, instant result | Skip | Skip (≥90% conf) | 30s |
| `FEW_SHOT` | Simple mutation + verify, 1-2 checkpoints | Run (lite) | Run | 120s |
| `MULTI_STEP` | Full loop — multi-file, multi-stage pipeline | Full | Full | 300s |

### Detection Signals

1. **Pattern matching** — Keywords map to complexity:
   - `status|health|check|info|show|list|get` → ONE_SHOT
   - `implement|refactor|deploy|migrate|train` → MULTI_STEP
2. **Compound task detection** — Conjunctions ("and", "then") + multiple verbs → MULTI_STEP
3. **Agent heuristics** — GAMMA (analysis) → ONE_SHOT, COPILOT (orchestration) → MULTI_STEP
4. **Source heuristics** — `status_check`, `health_check` → ONE_SHOT
5. **File count** — >3 files → push toward MULTI_STEP
6. **Title length** — ≤4 words with action verb → ONE_SHOT

### Execution Flow

```
Task → P011-ONESHOT.classify()
  ├─ ONE_SHOT (conf ≥ 80%)
  │    → Skip DIAGNOSE
  │    → Execute directly (30s timeout)
  │    → Skip VERIFY if conf ≥ 90%
  │    → Report result
  │
  ├─ FEW_SHOT (ambiguous)
  │    → Lite DIAGNOSE (context check only)
  │    → Execute (120s timeout)
  │    → Run VERIFY
  │    → Report result
  │
  └─ MULTI_STEP (conf ≥ 80%)
       → Full P002-EXECUTE (DIAGNOSE → ACT → VERIFY)
       → Standard timeout (300s)
       → Full pipeline
```

### Protocol Chaining

P011-ONESHOT chains with:
- **P002-EXECUTE** — One-shot tasks shortcut the DIAGNOSE phase
- **P005-SECURITY** — ActionGuard still validates ALL tasks regardless of shot type
- **P010-AUTONOMOUS** — Autonomous loop uses one-shot to prioritize quick wins

### CLI Interface

```bash
python slate/one_shot_detector.py --status           # Detector status + demo
python slate/one_shot_detector.py --classify "task"   # Classify a specific task
python slate/one_shot_detector.py --json              # JSON output
```

### Integration Points

| Component | Integration |
|-----------|-------------|
| `slate_unified_autonomous.py` | `execute_task()` pre-check via `optimize_execution()` |
| `copilot-instructions.md` | Agent session behavior rules |
| `@slate` participant tools | `slate_executeWork` one-shot mode |
| Task history | `shot_type` and `one_shot` fields in history records |

## P012-QUALITY — Zero-Tolerance Quality & Security Gate
# Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Add P012-QUALITY protocol — primary system task for problem detection and security remediation

### Trigger
**EVERY session start** (mandatory), **EVERY pre-commit** (mandatory), and on-demand via
`/slate quality`, `/slate security`, or `/slate problems`.

### Purpose
Enforce ZERO tolerance for VS Code Problems panel errors and git security reports.
This is a **PRIMARY SYSTEM TASK** — it takes precedence over feature work. You cannot
ship code with known errors or security findings. Period.

### Source 1: VS Code Problems Panel (@vscode)

The VS Code Problems panel is the canonical source of truth for code quality in the
active workspace. All agents MUST check it before AND after code changes.

```yaml
protocol: P012-QUALITY-PROBLEMS
priority: CRITICAL
sources:
  - VS Code Problems panel (errors, warnings, info)
  - TypeScript/ESLint diagnostics
  - Python linting (pylint, flake8, mypy)
  - YAML schema validation
  - Markdown lint
actions:
  session_start:
    - Query all workspace errors via get_errors tool
    - If errors > 0: REPORT and PRIORITIZE fixing before other work
    - If warnings > 50: FLAG for triage
  pre_commit:
    - Query errors for all changed files
    - BLOCK commit if any errors exist in changed files
    - Warn on new warnings introduced by changes
  post_edit:
    - Query errors for edited file
    - If edit introduced new errors: FIX IMMEDIATELY before proceeding
```

**Enforcement Rules:**
1. **Errors are blockers** — No commit, no PR, no deploy with errors
2. **Warnings are tracked** — New warnings must be justified or fixed
3. **Info diagnostics are logged** — For awareness, not blocking
4. **Zero-error target** — The workspace MUST maintain 0 errors at all times

### Source 2: Git Security Reports (@git)

All security findings from GitHub's security features MUST be treated as primary tasks.

```yaml
protocol: P012-QUALITY-SECURITY
priority: CRITICAL
sources:
  - CodeQL analysis (language:python, language:actions, language:javascript)
  - Dependabot alerts (dependency vulnerabilities)
  - Secret scanning alerts
  - Security advisories
  - SARIF uploads from CI
actions:
  session_start:
    - Check CodeQL alert count via GitHub API
    - If alerts > 0: REPORT count by severity (critical/high/medium/low)
    - If critical/high > 0: PRIORITIZE remediation over feature work
  weekly:
    - Full security audit via slate_securityAudit tool
    - Compare alert count to previous week
    - Track toward ZERO target
  remediation:
    - Fix code-level issues (expression injection, unpinned actions, etc.)
    - Update dependencies for Dependabot alerts
    - Rotate secrets for secret scanning alerts
    - Exclude vendor/third-party code from scans where appropriate
```

**Enforcement Rules:**
1. **Critical/High alerts are blockers** — Must be fixed before new features
2. **Medium alerts have 7-day SLA** — Must be fixed or triaged within a week
3. **Low alerts have 30-day SLA** — Tracked but not blocking
4. **Vendor code is excluded** — Third-party vendor submodules are NOT our responsibility
5. **Zero-alert target** — The repository MUST reach and maintain 0 security alerts

### Source 3: CodeQL Actions Language

The `language:actions` CodeQL configuration scans GitHub Actions workflow files for:

| Issue Category | Description | Fix Strategy |
|---------------|-------------|--------------|
| **Expression injection** | `${{ github.event.* }}` in `run:` blocks | Use environment variables instead |
| **Unpinned actions** | `uses: action@v4` instead of SHA | Pin to full commit SHA |
| **Missing permissions** | No `permissions:` block | Add minimal permissions |
| **Excessive permissions** | `permissions: write-all` | Restrict to needed scopes |
| **Credential exposure** | Tokens in logs/outputs | Use masking, avoid echo |
| **Untrusted input** | PR title/body in scripts | Sanitize or use env vars |

**Vendor Exclusion:**
```yaml
# CodeQL should exclude vendor submodules:
paths-ignore:
  - vendor/**
  - node_modules/**
  - .venv/**
```

### Quality Gate Matrix

| Gate | Source | Target | Blocking |
|------|--------|--------|----------|
| VS Code Errors | Problems panel | 0 errors | YES — blocks all work |
| VS Code Warnings | Problems panel | Minimize | NO — track and reduce |
| CodeQL Critical/High | GitHub Security | 0 alerts | YES — blocks release |
| CodeQL Medium | GitHub Security | 0 alerts | YES — 7-day SLA |
| CodeQL Low | GitHub Security | 0 alerts | NO — 30-day SLA |
| Dependabot Critical | GitHub Security | 0 alerts | YES — blocks release |
| Secret Scanning | GitHub Security | 0 alerts | YES — immediate action |

### Session Protocol Integration

P012-QUALITY augments the session start protocol. The FULL session start is now:

```bash
python slate/slate_status.py --quick                    # 1. System health
python slate/adaptive_instructions.py --get-active      # 2. Instruction state
python slate/slate_runtime.py --check-all               # 3. Integrations
python slate/slate_workflow_manager.py --status          # 4. Task queue
# NEW — P012-QUALITY:
# 5. get_errors (VS Code Problems panel — all workspace errors)
# 6. GitHub API: GET /repos/{owner}/{repo}/code-scanning/alerts?state=open
# 7. GitHub API: GET /repos/{owner}/{repo}/dependabot/alerts?state=open
```

### CLI Interface

```bash
# Quality gate checks
python slate/slate_quality_gate.py --problems           # VS Code problems summary
python slate/slate_quality_gate.py --security            # GitHub security alerts
python slate/slate_quality_gate.py --full                # Full quality gate check
python slate/slate_quality_gate.py --block-check         # Exit 1 if blockers exist
python slate/slate_quality_gate.py --json                # JSON output
```

### Protocol Chaining

P012-QUALITY chains with:
- **P001-INIT** — Quality check runs as part of session initialization
- **P005-SECURITY** — ActionGuard validates commands, P012 validates codebase
- **P007-CODE** — After every file edit, re-check errors for that file
- **P008-GIT** — Before every commit, run quality gate
- **P011-ONESHOT** — Quality checks are ONE_SHOT (fast, read-only)

### Agent Responsibility

ALL agents must respect P012-QUALITY:

| Agent | Responsibility |
|-------|---------------|
| ALPHA (Coding) | Fix errors introduced by code changes |
| BETA (Testing) | Validate test files have 0 errors |
| GAMMA (Planning) | Track security alert trends |
| COPILOT | Run quality gate before commits |
| COPILOT_CHAT | Report problems when asked |
| ANTIGRAVITY | Architecture must not introduce errors |
| CLAUDECODE | Code generation must pass quality gate |

---

## Metrics

Track protocol execution for optimization:

```json
{
  "protocol": "P002-EXECUTE",
  "success": true,
  "duration_ms": 1250,
  "tools_used": ["slate_status", "slate_kubernetes"],
  "recovery_needed": false
}
```

```json
{
  "protocol": "P011-ONESHOT",
  "shot_type": "one_shot",
  "confidence": 0.95,
  "skip_diagnose": true,
  "skip_verify": true,
  "duration_ms": 250,
  "saved_ms": 1000
}
```
