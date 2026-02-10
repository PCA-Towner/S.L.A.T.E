# SLATE Workflow Analysis Report
# Generated: 2026-02-10T00:16:00-05:00 | Author: Gemini (Antigravity)

## Executive Summary

**Critical Finding**: 91 out of 100 recent workflow runs are **cancelled**. Only `Project Automation` and `Dependabot` have succeeded. The remaining 21+ workflows have **never succeeded** in the last 100 runs.

### Root Causes

| # | Issue | Severity | Affected Workflows |
|---|-------|----------|-------------------|
| 1 | **Push cascade storm** — Multiple rapid pushes trigger 13+ workflows at once, exhausting the single Windows runner (`slate-runner`, the only one with `gpu` label) | CRITICAL | All push-triggered |
| 2 | **Excessive schedule frequency** — `service-management.yml` runs every 15min, `project-automation.yml` every 30min, monopolizing the runner queue | HIGH | Service Mgmt, Project Auto |
| 3 | **Docker runners lack `gpu` label** — 4 Docker Linux runners are online but can't serve GPU-requiring jobs | HIGH | All GPU jobs |
| 4 | **Concurrency storm** — `cancel-in-progress: true` on CI/Integration workflows causes rapid cancellations during push bursts | HIGH | CI, Integration, Docker |
| 5 | **Overlapping workflow scope** — Multiple workflows do the same validation (e.g., CI + Slate Integration + Nightly all run tests) | MEDIUM | CI, Slate, Nightly |
| 6 | **34 active workflows** — Too many workflows competing for 1 GPU runner | MEDIUM | All |
| 7 | **K8s Deploy cascades from Docker Build** — `workflow_run` trigger creates chained failures | MEDIUM | K8s Deploy |

## Runner Analysis

| Runner | OS | Status | Labels | Notes |
|--------|-----|--------|--------|-------|
| `slate-runner` | Windows | Online/Busy | self-hosted, Windows, X64, slate, gpu, cuda, gpu-2, blackwell | **ONLY Windows GPU runner** |
| `slate-docker-cpu-1` | Linux | Online/Idle | self-hosted, X64, slate, Linux, cpu-only, docker | No GPU access |
| `slate-docker-cpu-2` | Linux | Online/Idle | self-hosted, X64, slate, Linux, cpu-only, docker | No GPU access |
| `slate-docker-gpu-0` | Linux | Online/Idle | self-hosted, X64, slate, gpu, cuda, Linux, docker, gpu-0 | Has GPU but is Linux |
| `slate-docker-gpu-1` | Linux | Online/Idle | self-hosted, X64, slate, gpu, cuda, Linux, docker | Has GPU but is Linux |

### Key Insight
- Jobs requiring `[self-hosted, slate, gpu]` can run on `slate-runner` (Windows), `slate-docker-gpu-0`, or `slate-docker-gpu-1` (Linux)
- Jobs requiring `[self-hosted, slate]` without `gpu` can run on ALL 5 runners
- **BUT**: All workflows use `shell: pwsh` default, which means Linux runners need PowerShell installed
- The Docker Linux runners CAN run `pwsh` as it's installed in the runner images

## Workflow Inventory (36 Total)

### Push-to-Main Triggered (13 workflows — THE STORM)
Every push to main triggers ALL of these simultaneously:

| Workflow | File | cancel-in-progress | Impact |
|----------|------|--------------------|--------|
| SLATE CI | ci.yml | true | Heavy — 12 jobs |
| SLATE Integration | slate.yml | true | Heavy — 10 jobs |
| SLATE Agentic AI | agentic.yml | false | Heavy — GPU needed |
| SLATE Stable Release | stable-release.yml | false | Heavy — multi-stage |
| CD Build & Deploy | cd.yml | false | Medium — EXE build |
| Docker Build | docker.yml | true | Medium |
| Docs Validation | docs.yml | true | Light |
| AI Maintenance | ai-maintenance.yml | false | Heavy |
| Instruction Sync | instructions.yml | false | Light |
| Pages Deploy | pages.yml | false | Light |
| CodeQL Analysis | codeql.yml | false | Medium |
| SLATE Workflow Hub | workflow-hub.yml | false | Heavy |
| Label Sync | label-sync.yml | true | Light |

### Schedule-Triggered
| Workflow | Frequency | Purpose |
|----------|-----------|---------|
| Service Management | Every 15 min | Health check — TOO FREQUENT |
| Project Automation | Every 30 min | KANBAN — TOO FREQUENT |
| Discussion Automation | Hourly | Discussion management |
| SLATE Agentic AI | Every 4 hours | Autonomous agent loop |
| SLATE Workflow Hub | Every 6 hours | Docs + pages + research |
| SLATE Nightly | Daily 4am | Full test suite |
| SLATE Stable Release | Daily 3:30am | Stability check |
| AI Maintenance | Daily | Maintenance |
| AI Training | Weekly | Model training |

### Event-Triggered (PR, Issues)
| Workflow | Trigger |
|----------|---------|
| SLATE PR Check | pull_request |
| Contributor PR | pull_request_target |
| Fork Validation | pull_request_target |
| SLATE Achievements | pull_request (closed) |
| Project Automation | issues, pull_request |
| Dependabot Auto-Merge | pull_request |

## Fix Plan

### Phase 1: Immediate (Stop the Bleeding)
1. **Reduce schedule frequency**: Service Management → every 2 hours, Project Automation → every 2 hours
2. **Add path filters**: Prevent unnecessary triggers on non-code pushes
3. **Fix concurrency groups**: Use smarter grouping to avoid cancel storms
4. **Distribute load**: Allow non-GPU jobs to use Docker Linux runners

### Phase 2: Workflow Consolidation
1. **Merge CI + Slate Integration**: They overlap significantly
2. **Add `paths-ignore` to more workflows**: Prevent doc-only pushes from triggering builds
3. **Gate cascading workflows**: K8s Deploy should check Docker Build success properly

### Phase 3: Runner Optimization
1. **Add `gpu` label to Docker GPU runners** (already done)
2. **Ensure `pwsh` works on Linux runners** (for cross-platform compatibility)
3. **Consider separating GPU and non-GPU work queues**
