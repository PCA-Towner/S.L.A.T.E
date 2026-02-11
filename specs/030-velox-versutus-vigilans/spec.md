# Spec 030: Velox Versutus Vigilans — SLATE Efficiency & Operational Doctrine
# Modified: 2026-02-11T01:15:00Z | Author: COPILOT | Change: Initial specification for SLATE operational motto and efficiency systems

- **Spec ID**: 030-velox-versutus-vigilans
- **Status**: Specified
- **Created**: 2026-02-11
- **Author**: Daniel Perry / ClaudeCode (Opus 4.6)
- **Priority**: Critical
- **Dependencies**: 018-kubernetes-infrastructure, 025-slate-user-permissions-onboarding, 026-slate-ethics-security, 029-slate-hierarchy-architecture
- **Spec-Kit**: Yes

---

## 1. Overview

**Velox · Versutus · Vigilans** — *Swift, Clever, Vigilant*

This is the operational motto of S.L.A.T.E. It is not decorative — it is a system-level contract.
Every SLATE subsystem, agent, workflow, spec, and protocol MUST embody these three pillars.
This specification codifies the motto into enforceable efficiency standards, measurable KPIs,
and architectural patterns that permeate every layer of the SLATE stack.

### Motto Declaration

```
╔═══════════════════════════════════════════════════════════════════════════╗
║                                                                           ║
║          V E L O X   ·   V E R S U T U S   ·   V I G I L A N S          ║
║                                                                           ║
║               Swift         Clever          Vigilant                      ║
║                                                                           ║
║   "The architecture moves fast, thinks smartly, and watches always."     ║
║                                                                           ║
╚═══════════════════════════════════════════════════════════════════════════╝
```

### Motto Integration Points

| Surface | Implementation |
|---------|---------------|
| Dashboard header | Motto displayed in brand bar |
| CLI banner | Shown on `slate_status.py --quick` |
| Docker LABEL | `LABEL org.slate.motto="Velox versutus vigilans"` |
| K8s annotations | `slate.dev/motto: "Velox versutus vigilans"` |
| GitHub repo description | Appended to repo tagline |
| Spec headers | Referenced in all new specs |
| Agent system prompts | Embedded in instruction loader |
| CI badge | Motto badge in README |

---

## 2. VELOX — Swift (Efficiency & Speed)

SLATE operations must be fast. Not "fast enough" — fast by design.

### 2.1 Response Time Budgets

| Operation | Budget | Enforcement |
|-----------|--------|-------------|
| `slate_status.py --quick` | < 2s | CI test |
| `slate_runtime.py --check-all` | < 5s | CI test |
| Dashboard initial load | < 1.5s | Lighthouse CI |
| Agent task classification | < 500ms | Benchmark suite |
| Ollama inference (slate-fast) | > 250 tok/s | GPU benchmark |
| Ollama inference (slate-coder) | > 80 tok/s | GPU benchmark |
| Spec-kit processing (single) | < 10s | Spec-kit timer |
| CI pipeline (full) | < 5 min | Workflow timer |
| K8s pod startup | < 30s | Health check |
| ChromaDB semantic search | < 1s per query | Benchmark |

### 2.2 Efficiency Patterns (Enforced)

| Pattern | Description | Where Applied |
|---------|-------------|---------------|
| **Lazy loading** | Load modules/data only when needed | Dashboard, agents, ML pipeline |
| **Connection pooling** | Reuse HTTP/DB connections | Ollama, ChromaDB, GitHub API |
| **Batch processing** | Group related operations | Spec-kit bulk, ChromaDB indexing |
| **Caching** | Cache expensive computations | GPU status, model lists, token counts |
| **Parallel execution** | Run independent tasks concurrently | CI jobs, multi-runner, agent dispatch |
| **Early termination** | Stop when answer is known | One-shot detector (P011), ActionGuard |
| **Delta updates** | Only process changes, not full state | ChromaDB re-index, adaptive instructions |
| **Streaming** | Stream large outputs instead of buffering | Ollama inference, log tailing |

### 2.3 Resource Efficiency

| Resource | Target | Monitoring |
|----------|--------|------------|
| CPU idle | < 5% when no tasks | `slate_benchmark.py` |
| GPU VRAM usage | < 80% per GPU | `slate_gpu_manager.py` |
| Memory footprint (dashboard) | < 200MB | Process monitoring |
| Disk I/O (ChromaDB) | < 50MB/s sustained | Benchmark suite |
| Network (local only) | < 10MB/s sustained | No external traffic |
| Python startup | < 500ms per script | Import profiling |
| Docker image size | < 4GB | `docker images` check |

### 2.4 Anti-Patterns (Blocked)

| Anti-Pattern | Why Blocked | Detection |
|-------------|-------------|-----------|
| Polling loops < 1s interval | CPU waste | Code review, lint |
| Loading all models at startup | VRAM waste | GPU manager audit |
| Full-codebase ChromaDB re-index on every change | Disk/CPU waste | Delta-only policy |
| Synchronous Ollama calls in UI thread | Blocks UI | Async enforcement |
| Re-reading instruction files every tool call | I/O waste | Cache with TTL |
| Unbounded log growth | Disk waste | Log rotation policy |

---

## 3. VERSUTUS — Clever (Intelligence & Adaptability)

SLATE must be smart. Not brute-force — architecturally intelligent.

### 3.1 Adaptive Systems

| System | Intelligence | Spec Reference |
|--------|-------------|----------------|
| **Adaptive Instructions** | K8s-driven mode switching (NORMAL/DEGRADED/EMERGENCY) | Instruction Layer |
| **Agent Routing** | Pattern-based task classification to optimal agent | `slate.config.yaml` |
| **GPU Load Balancing** | Dual-GPU model placement based on workload | Spec 019 |
| **One-Shot Detection** | Skip DIAGNOSE/VERIFY for trivial tasks (P011) | `one_shot_detector.py` |
| **Energy-Aware Scheduling** | Schedule GPU work during off-peak energy | Spec 025 |
| **Deep Magic Integrator** | Classify and protect arcane code automatically | DMI |
| **Morph System** | Fork customization with upstream sync protection | Spec 025 |
| **Feature Flags** | Gradual rollout of new capabilities | `feature_flags.py` |

### 3.2 Smart Defaults

SLATE must work out of the box with zero configuration. Every setting has an intelligent default.

| Setting | Smart Default | Rationale |
|---------|--------------|-----------|
| Runtime backend | `auto` (K8s → Docker → local) | Best available |
| GPU assignment | heavy_inference → GPU 0, quick_tasks → GPU 1 | Workload separation |
| Model selection | Task complexity → model size mapping | Cost/quality balance |
| Permission tier | Tier 3 (Developer) | Safe but productive |
| Morph tolerance | Conservative | Protect user customizations |
| Log level | INFO (production), DEBUG (development) | Noise reduction |
| CI concurrency | 2 parallel jobs | Balance speed vs resources |

### 3.3 Self-Healing

| Failure | Recovery | Mechanism |
|---------|----------|-----------|
| Ollama unresponsive | Auto-restart + model reload | Orchestrator health check |
| K8s pod crash | Auto-restart via deployment controller | K8s restart policy |
| Stale tasks (>4h) | Auto-flag + cleanup | Workflow manager |
| GPU OOM | Unload lowest-priority model | GPU manager |
| ChromaDB corruption | Re-index from codebase | ChromaDB recovery |
| Runner disconnect | Fallback to local execution | Runner fallback |
| Dashboard crash | Auto-restart via supervisor | Orchestrator |

### 3.4 Intelligent Caching Strategy

```
┌─────────────────────────────────────────────────────────────────────┐
│                    VERSUTUS CACHE HIERARCHY                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   L1: In-Memory (per-process)          TTL: 30s                    │
│       GPU status, model list, system info                          │
│                                                                     │
│   L2: File-Based (workspace)           TTL: 5 min                  │
│       Instruction state, spec-kit results, task queue              │
│                                                                     │
│   L3: ChromaDB (persistent)            TTL: 24h                   │
│       Codebase embeddings, semantic search index                   │
│                                                                     │
│   L4: K8s ConfigMap (cluster)          TTL: 5 min (CronJob sync)  │
│       Active instructions, agent prompts, tool configs             │
│                                                                     │
│   Cache Invalidation:                                              │
│       File change → L2 invalidate                                  │
│       Git push → L3 re-index (CronJob)                            │
│       System event → L1 + L4 refresh                              │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 4. VIGILANS — Vigilant (Security & Observability)

SLATE must watch. Not paranoid — systematically vigilant.

### 4.1 Security Vigilance (Layered)

| Layer | Guard | What It Watches | Ref |
|-------|-------|----------------|-----|
| 1 | ActionGuard | Command patterns, blocked operations | `action_guard.py` |
| 2 | SDK Source Guard | Package publishers, dependency integrity | `sdk_source_guard.py` |
| 3 | PII Scanner | Credentials, tokens, personal info | `pii_scanner.py` |
| 4 | Deep Magic Integrator | Arcane code modifications | `deep_magic_integrator.py` |
| 5 | K8s RBAC | Service account permissions | K8s manifests |
| 6 | Network Policy | Pod-to-pod communication | K8s NetworkPolicy |
| 7 | Container Isolation | Process sandboxing | Docker/K8s |
| 8 | Constitution | Immutable ethical boundaries | Spec 026 |

### 4.2 Observability Stack

| Signal | Source | Storage | Dashboard |
|--------|--------|---------|-----------|
| **Metrics** | Prometheus scrape (port 9090) | Prometheus TSDB | Grafana |
| **Logs** | Structured JSON logging | File + K8s stdout | Dashboard log viewer |
| **Traces** | OpenTelemetry spans | Jaeger/local | Trace viewer |
| **Alerts** | Grafana alerting rules | Alert manager | Slack/Discord/Dashboard |
| **Audit** | ActionGuard + PII Scanner | `slate_logs/` | Security audit panel |
| **Health** | K8s probes + SLATE health checks | K8s etcd | Dashboard health grid |

### 4.3 Monitoring Cadences

| Check | Frequency | Tool | Alert Threshold |
|-------|-----------|------|----------------|
| System health | Every 60s | `slate_status.py` | Any integration down |
| GPU temperature | Every 30s | `nvidia-smi` | > 85°C |
| GPU VRAM | Every 30s | `slate_gpu_manager.py` | > 90% used |
| K8s pod health | Every 15s | K8s liveness probes | Pod restart > 3 |
| Stale tasks | Every 30 min | `slate_workflow_manager.py` | Age > 4h |
| ChromaDB health | Every 5 min | `slate_chromadb.py` | Collection missing |
| Runner heartbeat | Every 60s | `slate_runner_manager.py` | No heartbeat > 5 min |
| Security scan | Every commit | ActionGuard hooks | Any blocked pattern |
| Instruction sync | Every 5 min | K8s CronJob | ConfigMap drift |
| Disk space | Every 10 min | OS monitor | < 10% free |

### 4.4 Incident Response (Automated)

```
Event Detected → Classify Severity → Route Response → Execute → Report
                      │
          ┌───────────┼───────────────┐
          ▼           ▼               ▼
      LOW           MEDIUM          HIGH
   Log + continue   Alert + adapt   Emergency mode
                    (DEGRADED)      (EMERGENCY)
                                    Auto-recovery
                                    Notify operator
```

| Severity | Examples | Response |
|----------|----------|----------|
| LOW | Single task stale, minor cache miss | Log, auto-cleanup |
| MEDIUM | Service degraded, GPU thermal throttle | Alert, mode switch to DEGRADED |
| HIGH | Cluster unreachable, security violation | EMERGENCY mode, auto-recovery, operator alert |
| CRITICAL | Data corruption, ethical boundary breach | Full stop, audit log, require manual intervention |

---

## 5. Cross-Pillar Integration

The three pillars are not independent — they reinforce each other:

```
        VELOX (Swift)
           ╱    ╲
          ╱      ╲
    Fast security    Fast intelligence
    checks enable    decisions enable
    real-time        rapid adaptation
    vigilance        to workload
          ╲      ╱
           ╲    ╱
   VIGILANS ──── VERSUTUS
  (Vigilant)    (Clever)
     │               │
     └───────────────┘
     Smart monitoring
     reduces alert
     noise → faster
     response
```

### Integration Examples

| Scenario | Velox | Versutus | Vigilans |
|----------|-------|----------|----------|
| New task arrives | < 500ms classification | Route to optimal agent | Log decision, audit trail |
| Security scan | < 100ms per pattern | Skip known-safe patterns | Block violations immediately |
| GPU workload | Instant model assignment | Load-balance across GPUs | Monitor thermals continuously |
| Spec processing | Batch for throughput | AI-assisted analysis | Validate compliance |
| K8s deployment | < 30s pod startup | Rolling update strategy | Health probes from second 1 |

---

## 6. Compliance Checklist

Every SLATE component must pass the VVV (Velox-Versutus-Vigilans) compliance check:

### Per-Component Audit

```yaml
component: <name>
velox:
  response_time: <ms>        # Must be under budget
  resource_usage: <metrics>   # Must be under target
  anti_patterns: []           # Must be empty
versutus:
  smart_defaults: true        # Zero-config works
  self_healing: true          # Auto-recovers from failures
  adaptive: true              # Adjusts to conditions
vigilans:
  logging: structured         # JSON structured logs
  health_check: implemented   # Liveness + readiness
  security_scan: passing      # ActionGuard clean
  monitoring: integrated      # Metrics exported
```

### CI Integration

Add to `ci.yml`:
```yaml
vvv-compliance:
  name: "VVV Compliance Check"
  runs-on: [self-hosted, slate]
  steps:
    - name: Velox — Performance Budget
      run: python slate/slate_benchmark.py --budgets
    - name: Versutus — Smart Defaults
      run: python slate/slate_runtime.py --check-all --strict
    - name: Vigilans — Security Scan
      run: python slate/action_guard.py --scan-all
```

---

## 7. Motto in Agent System Prompts

All agent instruction templates must include the motto context:

```python
MOTTO_CONTEXT = """
Operating under SLATE doctrine: Velox versutus vigilans (Swift, Clever, Vigilant).
- VELOX: Minimize latency, maximize throughput, respect resource budgets.
- VERSUTUS: Use intelligent defaults, adapt to conditions, self-heal on failure.
- VIGILANS: Log all decisions, enforce security boundaries, monitor continuously.
"""
```

This context is injected by `instruction_loader.py` into every agent prompt.

---

## 8. Implementation Phases

| Phase | Deliverable | Timeline |
|-------|-------------|----------|
| 1 | Motto integration (dashboard, CLI, Docker, K8s) | Week 1 |
| 2 | Performance budgets + CI enforcement | Week 1-2 |
| 3 | Caching strategy implementation | Week 2 |
| 4 | Observability stack (metrics, logs, traces) | Week 2-3 |
| 5 | VVV compliance checker tool | Week 3 |
| 6 | Agent prompt injection | Week 3 |
| 7 | Full audit of all 30+ components | Week 4 |

---

## 9. Success Criteria

| Metric | Target | Measurement |
|--------|--------|-------------|
| All response times under budget | 100% | CI benchmark suite |
| Zero anti-patterns in codebase | 0 violations | Lint + code review |
| All agents include motto context | 100% | Instruction loader audit |
| VVV compliance for all components | 100% pass | VVV checker tool |
| Mean time to recovery (MTTR) | < 60s | Incident log analysis |
| Security scan clean | 0 violations | ActionGuard audit |
| Dashboard Lighthouse score | > 90 | Lighthouse CI |
| Mobile Lighthouse score | > 85 | Lighthouse CI (mobile) |
