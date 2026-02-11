# Spec 035 — Analytics, Alignment Metrics & Cost Transparency
# Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Restructure from loose spec-026-analytics-alignment-metrics.md into proper directory (035)
# Original Author: Gemini (Antigravity) | Original Date: 2026-02-09T17:40:00-05:00

## Status: ACTIVE
## Version: v3.0.0-stable
## Priority: P0 — Required for stable release pipeline
## Spec ID: 035-analytics-alignment-metrics

---

## 1. Overview

This spec defines the analytics, alignment metrics, and cost transparency
systems required for SLATE's stable release pipeline. These are **objective,
machine-readable metrics** that enable:

- Custom installers to validate their deployment matches the reference system
- Users to understand exactly what resources SLATE consumes
- Developers to track token usage, API billing, and compute costs
- The morph-distance system to enforce drift tolerance

### VVV Doctrine Alignment

| Pillar | Application |
|--------|------------|
| **VELOX** (Swift) | Analytics API responses < 100ms p95; alignment scans < 5s |
| **VERSUTUS** (Clever) | Morph distance auto-adjusts recommendations based on deployment type |
| **VIGILANS** (Vigilant) | Token usage tracked per-provider; cost anomalies flagged in real-time |

---

## 2. Development Reference System

The following hardware is the **canonical development system** on which SLATE
v3.0.0-stable is built, tested, and benchmarked. Custom installs should compare
against these specs for compatibility assessment.

### 2.1 Hardware Specification

| Component       | Specification                                        |
|----------------|------------------------------------------------------|
| **CPU**         | Intel Core Ultra 9 285K — 24 cores / 24 threads, 3.7 GHz base |
| **GPU 0**       | NVIDIA GeForce RTX 5070 Ti — 16 GB GDDR7, PCIe Gen5 x8 |
| **GPU 1**       | NVIDIA GeForce RTX 5070 Ti — 16 GB GDDR7, PCIe Gen5 x8 |
| **Total VRAM**  | 32 GB GDDR7 (dual GPU)                              |
| **RAM**         | 64 GB DDR5-6000 (4× 16 GB Team Group UD5-6000, running at 6333 MT/s) |
| **Motherboard** | ASUS ProArt Z890-CREATOR WIFI                        |
| **Storage**     | WD_BLACK SN850X 1 TB NVMe (primary) + Samsung T7 Shield 2 TB (external) |
| **OS**          | Windows 11 (Build 26200) — WSL2 for Docker/K8s      |
| **GPU Driver**  | NVIDIA 581.42                                        |

### 2.2 Software Stack

| Component        | Version / Configuration                    |
|-----------------|--------------------------------------------|
| **Python**       | 3.11.x (venv)                             |
| **CUDA**         | 12.8 (via NVIDIA container toolkit)       |
| **Docker**       | Docker Desktop + K3s (WSL2)               |
| **Ollama**       | Latest (dual-GPU load balancing)          |
| **Node.js**      | 22.x LTS                                 |
| **VS Code**      | Latest + SLATE Copilot Extension v5.3.0  |

### 2.3 Recommended AI Model

| Purpose              | Recommended Model          | Rationale                    |
|---------------------|----------------------------|------------------------------|
| **Primary Agent**    | Claude Opus 4.6            | Best-in-class reasoning, code generation, and multi-step planning. Recommended for professional systems development. |
| **Local Inference**  | Ollama (slate-fast, etc.)  | Zero-cost local AI for routine tasks |
| **Code Completion**  | GitHub Copilot             | Real-time inline completions |

> **Installer Recommendation**: For production SLATE deployments requiring
> continuous professional systems development, we recommend **Claude Opus 4.6**
> as the primary architect agent. It provides the highest quality code generation,
> architectural reasoning, and multi-agent coordination capabilities.

---

## 3. Alignment Metrics System

### 3.1 Metric Categories

| Metric                  | Weight | Description                                     |
|------------------------|--------|-------------------------------------------------|
| **Version Consistency** | 40%    | All SLATE files reference correct version        |
| **File Completeness**   | 20%    | All identity files present and valid             |
| **Docker Alignment**    | 40%    | Container files match local source exactly       |

### 3.2 Grading Scale

| Grade | Score Range | Meaning                                          |
|-------|-------------|--------------------------------------------------|
| A+    | ≥ 95%       | Fully aligned — production ready                 |
| A     | ≥ 90%       | Minor cosmetic differences only                  |
| B+    | ≥ 85%       | Small drift — review recommended                 |
| B     | ≥ 80%       | Moderate drift — update needed                   |
| C     | ≥ 70%       | Significant drift — rebuild recommended          |
| D     | ≥ 60%       | Major drift — deployment not recommended         |
| F     | < 60%       | Critical misalignment — system may not function  |

### 3.3 Identity Files (tracked for alignment)

These files define the "identity" of a SLATE release. All must be version-aligned:

```
AGENTS.md
pyproject.toml
Dockerfile / Dockerfile.cpu
docker-compose.yml
agents/slate_dashboard_server.py
slate_web/dashboard_template.py
docs/pages/*.html
docs/pages/css/watchmaker.css
plugins/slate-copilot/src/slateUnifiedDashboardView.ts
```

### 3.4 Morph Distance Levels

Users can configure how far their SLATE instance drifts from the stable release:

| Level          | Max Drift | Auto-Update | Sync on Pull | Use Case              |
|----------------|-----------|-------------|--------------|------------------------|
| **Locked**     | 0 files   | Yes         | Yes          | Production mirrors     |
| **Conservative** | 5 files | Yes         | Yes          | Enterprise deployments |
| **Moderate**   | 25 files  | No          | No           | Active development     |
| **Experimental** | ∞       | No          | No           | Research / forking     |

---

## 4. Analytics & Cost Transparency

### 4.1 Token Usage Tracking

SLATE tracks all token usage across all AI providers:

```json
{
  "period": "2026-02-09",
  "providers": {
    "anthropic": {
      "model": "claude-opus-4.6",
      "input_tokens": 0,
      "output_tokens": 0,
      "cache_read_tokens": 0,
      "cache_write_tokens": 0,
      "cost_usd": 0.00
    },
    "ollama": {
      "models": ["slate-fast", "slate-coder"],
      "input_tokens": 0,
      "output_tokens": 0,
      "cost_usd": 0.00,
      "note": "Local inference — $0 cost"
    },
    "github_copilot": {
      "completions": 0,
      "chat_turns": 0,
      "cost_usd": 0.00,
      "billing": "subscription"
    }
  },
  "totals": {
    "total_tokens": 0,
    "total_cost_usd": 0.00,
    "local_percentage": 100.0
  }
}
```

### 4.2 Cost Model

| Provider         | Pricing Model                    | Rate                           |
|-----------------|----------------------------------|--------------------------------|
| **Anthropic**    | Per-token (input/output)         | $15/MTok in, $75/MTok out      |
| **Ollama**       | Local inference                  | $0.00 (electricity only)       |
| **GitHub Copilot** | Monthly subscription           | $10-39/mo depending on plan    |
| **OpenAI**       | Per-token (if used)              | See openai.com/pricing         |
| **Infrastructure** | Electricity + hardware amort. | ~$0.22/hr (dual-GPU amortized) |

### 4.3 Analytics Data Points

The following data points are collected and exposed via `/api/analytics`:

| Category           | Metrics                                               |
|-------------------|-------------------------------------------------------|
| **Token Flow**     | Input tokens, output tokens, cache hits, by provider  |
| **Request Volume** | Requests/min, requests/day, by endpoint               |
| **Billing**        | Cost per provider, cumulative daily/monthly           |
| **Performance**    | Tokens/sec, latency p50/p95/p99, TTFT               |
| **Resource Usage** | GPU utilization, VRAM usage, CPU, RAM                 |
| **Alignment**      | Version score, Docker score, composite grade          |

### 4.4 Dashboard Integration

Analytics are displayed in:
- **Dashboard Overview** — Quick cost summary widget
- **Dashboard Analytics section** — Full breakdown with charts
- **`/api/analytics`** — JSON API for programmatic access
- **`docs/pages/status.html`** — Public status page with cost transparency

---

## 5. API Endpoints

| Endpoint                    | Method | Description                          |
|----------------------------|--------|--------------------------------------|
| `/api/analytics`           | GET    | Full analytics data                  |
| `/api/analytics/tokens`    | GET    | Token usage breakdown                |
| `/api/analytics/costs`     | GET    | Cost analysis by provider            |
| `/api/analytics/system`    | GET    | System resource usage                |
| `/api/alignment`           | GET    | Alignment metrics report             |
| `/api/alignment/morph`     | POST   | Set morph distance level             |
| `/api/system/specs`        | GET    | Development system specifications    |

---

## 6. Implementation Files

| File                              | Purpose                              |
|----------------------------------|--------------------------------------|
| `slate/slate_alignment.py`        | Alignment metrics engine             |
| `slate/slate_analytics.py`        | Analytics collection & API           |
| `agents/slate_dashboard_server.py`| API endpoints & dashboard            |
| `.slate_analytics/`               | Analytics data storage               |
| `.slate_config/morph_config.json` | Morph distance configuration         |
| `.slate_alignment/`               | Alignment reports                    |

---

## 7. Dependencies

| Spec | Relationship |
|------|-------------|
| 014 — Watchmaker Design System | Dashboard analytics UI styling |
| 025 — User Permissions & Onboarding | Permission-gated analytics access |
| 026 — Ethics & Security | Cost transparency aligns with ethical AI principles |
| 030 — VVV Doctrine | VIGILANS pillar — cost monitoring as vigilance |

---

## 8. Success Criteria

- [ ] Alignment metrics engine (`slate_alignment.py`) grades A+ on reference system
- [ ] Token usage tracking records all provider interactions
- [ ] Cost transparency API endpoints return valid JSON
- [ ] Morph distance levels configurable via API and CLI
- [ ] Dashboard displays analytics widgets with real-time data
- [ ] Development reference system specs exposed via `/api/system/specs`
- [ ] Analytics data persisted to `.slate_analytics/` directory

---

## 9. References

- Spec 014: Watchmaker Design System
- Spec 025: User Permissions & Onboarding
- Spec 026: Ethics & Security
- Spec 030: Velox Versutus Vigilans
- `slate/slate_alignment.py`: Alignment metrics implementation
- `slate/slate_analytics.py`: Analytics collection implementation
- `Dockerfile`: Docker image specification
