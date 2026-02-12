# Spec 028: SLATE Phaser Dashboard — Interactive UI + ML Workflow Learning

- **Spec ID**: 028-phaser-dashboard
- **Status**: Specified
- **Created**: 2026-02-10
- **Revised**: 2026-02-11 (pivot from dungeon game to interactive dashboard)
- **Author**: Claude Opus 4.6
- **Dependencies**: 007 (Design System), 012 (Watchmaker Dashboard), 013 (Engineering Drawing Theme)
- **Spec-Kit**: Yes

---

## 1. Overview

**The Forge of SLATE is now the SLATE interactive dashboard** — a Phaser 3 application that replaces the deprecated FastAPI HTML dashboard with a real-time, GPU-accelerated UI rendered entirely in Phaser's WebGL pipeline. The system targets three deployment surfaces:

1. **GitHub Pages** — public-facing system status and tech tree visualization
2. **Discord Activity** — embedded dashboard inside the slate.git Discord server
3. **Local Dashboard** — full-featured control panel at `127.0.0.1:8090`

The ML Workflow Learning system captures user interaction patterns (clicks, navigation sequences, task execution order, time-on-scene) and trains a local Ollama model to predict, suggest, and automate common workflows.

### What Changed (Pivot from v1)

| v1 (Deprecated) | v2 (Current) |
|------------------|--------------|
| Dungeon crawler game | Interactive dashboard UI |
| D&D d20 combat | Real-time system monitoring |
| NPC dialogue trees | Agent status panels |
| Skill tree (game) | Tech tree visualization (real) |
| Permadeath saves | Workflow state persistence |
| Game scenes (6) | Dashboard scenes (7) |
| Enemy templates | Service health monitors |
| Pre-baked game content | Live API data + offline cache |
| Comic book prequel (spec 043) | Deprecated |

### What's Kept

- `slate-phaser-sdk/` — SlatePlugin, SlateAPIClient, SlateDesignTokens (untouched)
- `config.ts` — SLATE design tokens, AI endpoint config (kept, game constants removed)
- `BootScene.ts` — AI connection check (kept, expanded)
- `PreloadScene.ts` — Loading bar, asset init (kept, repurposed)
- Vite build pipeline + GitHub Pages output
- Phaser 3.88.2 + TypeScript + Vite stack

### What's Gutted

- `GameScene.ts`, `CombatScene.ts`, `GameOverScene.ts`, `MainMenuScene.ts` — replaced
- `types.ts` — PlayerState, EnemyState, RoomDef — replaced with dashboard types
- `SlateAIPlugin.ts` — NPC dialogue, epitaph, narration — replaced with WorkflowMLPlugin
- `SpriteGenerator.ts`, `AudioManager.ts` — removed (no game audio/sprites)
- All D&D mechanics (dice, combat, enemies, inventory)
- `docs/pages/comic/` — deprecated comic book content

---

## 2. Architecture

### 2.1 Scene Graph

```
BootScene (connection check, token validation)
  └→ PreloadScene (load dashboard config, cache API data)
       └→ HubScene (main dashboard — system overview)
            ├→ WorkflowScene (task queue, workflow execution, guided wizard)
            ├→ AgentScene (agent roster, GPU allocation, status)
            ├→ TechTreeScene (interactive tech tree, spec lifecycle)
            ├→ InferenceScene (model status, inference testing, benchmarks)
            ├→ AnalyticsScene (token usage, costs, SAT scores, honesty audit)
            └→ ControlPanelScene (orchestrator controls, K8s, Docker, Discord)
```

### 2.2 Deployment Targets

| Target | URL | Mode | Backend |
|--------|-----|------|---------|
| **Local** | `127.0.0.1:8090` | Full | Live SLATE API at `:8080` |
| **GitHub Pages** | `synchronizedlivingarchitecture.github.io/S.L.A.T.E/forge/` | Read-only | Cached status JSON |
| **Discord Activity** | Embedded in slate.git voice/text | Full (tunneled) | Cloudflare tunnel to local |
| **Phaser.io** | `slate.files.show` | Read-only | Cached status JSON |
| **itch.io** | `slate-dashboard.itch.io` | Read-only | Cached status JSON |

### 2.3 Data Flow

```
SLATE Python Backend (FastAPI :8080)
  │
  ├─ SlateAPIClient (HTTP fetch, 3s timeout)
  │    ├─ /api/status, /api/agents, /api/tasks, /api/tech-tree
  │    ├─ /api/system/gpu, /api/system/resources, /api/services
  │    ├─ /api/analytics, /api/specs, /api/modules
  │    ├─ /api/workflow-stats, /api/forks, /api/multirunner
  │    ├─ /api/discord/status, /api/kubernetes/status
  │    └─ /api/control-panel/state, /api/control-panel/execute/*
  │
  ├─ WebSocket (/ws) — real-time push for status changes
  │
  └─ ML Workflow API (new endpoints)
       ├─ POST /api/ml/workflow/record — capture interaction event
       ├─ GET  /api/ml/workflow/predict — suggest next action
       ├─ POST /api/ml/workflow/train — trigger local model training
       └─ GET  /api/ml/workflow/patterns — learned workflow patterns
```

### 2.4 ML Workflow Learning Pipeline

```
User Interaction (Phaser scenes)
  │
  ├─ Click events, navigation sequences, time-on-scene
  ├─ Task execution order, workflow selections
  ├─ Control panel actions, agent dispatches
  │
  └→ WorkflowRecorder (client-side buffer)
       │
       └→ POST /api/ml/workflow/record (batch every 30s)
            │
            └→ workflow_events.jsonl (append-only log)
                 │
                 ├→ Pattern Extractor (Python, runs on schedule)
                 │    ├─ Sequence mining (frequent subsequences)
                 │    ├─ Time-of-day clustering
                 │    └─ Context association (scene → action probability)
                 │
                 └→ Ollama Fine-tuning (weekly, GPU 1)
                      ├─ Base: mistral-nemo
                      ├─ Training: workflow_events.jsonl → prompt/completion pairs
                      └─ Output: slate-workflow-ml model
                           │
                           └→ GET /api/ml/workflow/predict
                                └→ "Based on your pattern: you usually run
                                    CI after editing slate/ files. Run CI now?"
```

### 2.5 Tech Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| **Renderer** | Phaser 3.88.2 (WebGL/Canvas) | GPU-accelerated, watchmaker aesthetic |
| **Language** | TypeScript | Strict mode |
| **Bundler** | Vite 6 | HMR dev, production build to `dist/` |
| **SDK** | `slate-phaser-sdk` | SlatePlugin, SlateAPIClient, design tokens |
| **Backend** | FastAPI (existing dashboard server) | ~100 API endpoints |
| **ML** | Ollama + mistral-nemo → slate-workflow-ml | Local, free, GPU-accelerated |
| **Realtime** | WebSocket (`/ws`) | Already implemented in dashboard server |
| **Discord** | Phaser Discord Activity template | `npm create @phaserjs/game@latest` option |
| **Deploy** | Vite `dist/` → GitHub Pages, Phaser.io, itch.io | Static builds |

---

## 3. Scene Specifications

### 3.1 HubScene (Main Dashboard)

The central dashboard — replaces the deprecated HTML glassmorphism UI.

**Layout**: Blueprint grid background with gear animations. Center: system health ring (Phaser arc graphics). Surround: 6 navigation nodes arranged in hexagonal pattern, each pulsing with status jewel colors.

**Data Sources**:
- `/api/status` — system health
- `/api/system/gpu` — GPU utilization bars
- `/api/system/resources` — CPU/memory
- `/api/services` — service health grid
- `/api/system/ollama` — model status

**Interactions**:
- Click navigation node → transition to subscene
- Hover node → tooltip with summary
- System health ring animates based on degraded/healthy/offline

**ML Learning**: Records which scenes user navigates to most, time spent, navigation order.

### 3.2 WorkflowScene (Task Queue + Guided Wizard)

**Data Sources**:
- `/api/tasks` — CRUD on current_tasks.json
- `/api/workflow-stats` — completion rates, velocity
- `/api/workflow/guide/*` — guided workflow wizard
- `/api/dispatch/{name}` — trigger GitHub Actions
- `/api/job-templates` — quick-submit templates

**Layout**: Kanban-style columns (pending, in_progress, completed) rendered as Phaser containers. Each task is a card with status jewel, title, agent assignment. Drag-and-drop to reassign.

**Interactions**:
- Drag task between columns
- Click task → detail panel (description, logs, agent)
- "New Task" button → guided wizard overlay
- "Dispatch" button → trigger workflow
- Quick-submit templates as shortcut buttons

**ML Learning**: Records task creation patterns, dispatch sequences, which templates are used, time between task creation and dispatch.

### 3.3 AgentScene (Agent Roster + GPU Allocation)

**Data Sources**:
- `/api/agents` — agent list with GPU/status
- `/api/system/gpu` — per-GPU memory/utilization
- `/api/multirunner` — runner allocation
- `/api/forks` — fork intelligence

**Layout**: Agent cards arranged in grid. Each card shows agent name, role, GPU assignment, status (active/idle/offline) with animated status jewel. GPU utilization bars below each agent.

**Interactions**:
- Click agent → detail panel with patterns, recent tasks
- GPU allocation controls (drag agent to GPU)
- Runner management controls

**ML Learning**: Records agent selection patterns, GPU allocation preferences.

### 3.4 TechTreeScene (Interactive Tech Tree)

**Data Sources**:
- `/api/tech-tree` — node graph with completion status
- `/api/specs` — spec lifecycle status
- `/api/modules` — module registry

**Layout**: Force-directed graph (Phaser physics-based node layout). Completed nodes glow green (jewel-active), in-progress amber (jewel-pending), locked gray (jewel-inactive). Connections rendered as animated stroke-dasharray lines.

**Interactions**:
- Pan/zoom with mouse drag + scroll
- Click node → spec detail panel
- Hover connection → show dependency
- Filter by status, branch, priority

**ML Learning**: Records which specs user views, navigation paths through tree.

### 3.5 InferenceScene (Model Testing + Benchmarks)

**Data Sources**:
- `/api/system/ollama` — loaded models
- `/api/system/lmstudio` — LM Studio status
- `/api/benchmark/history` — benchmark results
- `/api/benchmark/run` — trigger benchmark
- `/api/slate/ai/*` — AI operations

**Layout**: Model list with status indicators. Inference prompt input with response panel. Benchmark results as bar charts (Phaser graphics).

**Interactions**:
- Select model → inference prompt panel
- Run benchmark → animated progress bar
- Compare model performance (side-by-side charts)

**ML Learning**: Records which models are tested, prompt patterns, benchmark frequency.

### 3.6 AnalyticsScene (Token Usage + Metrics)

**Data Sources**:
- `/api/analytics` — general analytics
- `/api/analytics/tokens` — token consumption
- `/api/analytics/costs` — cost tracking
- `/api/analytics/sat` — SAT scores
- `/api/analytics/honesty` — honesty audit results
- `/api/alignment` — alignment morph data

**Layout**: Charts rendered with Phaser graphics. Line charts for token usage over time. Bar charts for cost breakdown. Gauge for SAT score.

**Interactions**:
- Toggle time range (24h, 7d, 30d)
- Click metric → drill-down detail
- Export data button

### 3.7 ControlPanelScene (Orchestrator + K8s + Docker + Discord)

**Data Sources**:
- `/api/control-panel/state` — panel state
- `/api/control-panel/execute/*` — action execution
- `/api/control-panel/sequence/*` — multi-step sequences
- `/api/kubernetes/status` — K8s services
- `/api/docker/containers` — Docker status
- `/api/discord/status` — Discord bot
- `/api/slate/deploy/*` — deployment actions

**Layout**: Grid of action buttons styled as watchmaker mechanism controls. K8s/Docker service status panels. Discord bot status with recent activity.

**Interactions**:
- Click action → execute with confirmation overlay
- Start/stop sequences (multi-step operations)
- K8s service scaling controls
- Discord bot toggle

**ML Learning**: Records action execution order, sequences used, recovery actions after errors.

---

## 4. Discord Activity Integration

### 4.1 Setup

The Phaser CLI provides a Discord Activity template:

```bash
npm create @phaserjs/game@latest slate-dashboard-discord
# Select: Discord Activities (Single Player)
```

This scaffolds:
- `client/` — Phaser app with Discord SDK integration
- `server/` — OAuth2 server for Discord auth
- Vite config with Discord proxy settings

### 4.2 Architecture

```
Discord Client (iframe sandbox)
  └→ Phaser Dashboard (same scenes as local)
       └→ Cloudflare Tunnel → 127.0.0.1:8080 (SLATE backend)
```

For development: `cloudflared tunnel --url http://localhost:8090`
For production: persistent Cloudflare Tunnel with static domain

### 4.3 Scope Limitations

Discord Activity mode runs a **subset** of scenes:
- HubScene (read-only system status)
- TechTreeScene (read-only visualization)
- AnalyticsScene (read-only metrics)
- WorkflowScene (read-only task view, no execution)

Control actions (ControlPanelScene, task dispatch) are **disabled** in Discord to prevent untrusted users from executing system commands.

---

## 5. ML Workflow Learning System

### 5.1 Event Schema

```typescript
interface WorkflowEvent {
    timestamp: string;        // ISO 8601
    session_id: string;       // Ephemeral session token
    scene: string;            // Current scene key
    action: string;           // 'navigate' | 'click' | 'dispatch' | 'create_task' | 'execute'
    target: string;           // What was acted on
    context: Record<string, unknown>; // Scene-specific metadata
    duration_ms?: number;     // Time since last action
}
```

### 5.2 Pattern Types

| Pattern | Example | Prediction |
|---------|---------|-----------|
| **Navigation sequence** | Hub → Workflow → dispatch CI → Hub | "You usually run CI after checking workflow" |
| **Time-of-day** | 9am: check status → review agents | "Morning routine: status check, agent review" |
| **Post-error recovery** | Error seen → ControlPanel → restart | "Service X failed. Restart?" |
| **Task bundling** | Create 3 tasks → dispatch all → check | "Bundle and dispatch these 3 tasks?" |
| **Scene dwell time** | 10min on TechTree, 30s on Analytics | "Focus mode: Tech Tree (skip Analytics?)" |

### 5.3 Training Pipeline

1. **Collect**: `workflow_events.jsonl` — append-only, local only, no PII
2. **Extract**: Python script mines frequent subsequences, clusters by time
3. **Format**: Convert patterns to prompt/completion pairs for fine-tuning
4. **Train**: `ollama create slate-workflow-ml` from mistral-nemo base
5. **Serve**: Inference via `/api/ml/workflow/predict`
6. **Display**: Prediction appears as subtle suggestion bar in HubScene

### 5.4 Privacy

- No user identity stored (session_id is ephemeral, no login required)
- No PII in events (only scene names, action types, timestamps)
- Training data stays local (never uploaded, never synced)
- Model stays local (never distributed)

---

## 6. Requirements

### Functional Requirements

- **FR-001**: Dashboard MUST be built with Phaser 3.88.2 + Vite + TypeScript
- **FR-002**: Dashboard MUST operate in connected (live API) and offline (cached JSON) modes
- **FR-003**: All 7 scenes MUST render with SLATE design tokens (colors, typography, grid)
- **FR-004**: HubScene MUST display real-time system health from `/api/status`
- **FR-005**: WorkflowScene MUST support task CRUD and workflow dispatch
- **FR-006**: TechTreeScene MUST render interactive node graph from `/api/tech-tree`
- **FR-007**: WebSocket connection MUST provide real-time status updates
- **FR-008**: ML Workflow Recorder MUST capture interaction events client-side
- **FR-009**: ML training pipeline MUST run locally on Ollama with no cloud dependency
- **FR-010**: Discord Activity MUST work as read-only dashboard in Discord iframe
- **FR-011**: GitHub Pages build MUST produce deployable static files from `dist/`
- **FR-012**: Offline mode MUST display last-cached data with visual offline indicator
- **FR-013**: All game code (combat, enemies, NPC dialogue, dice) MUST be removed
- **FR-014**: `slate-phaser-sdk` MUST be preserved unchanged as the API bridge

### Non-Functional Requirements

- **NFR-001**: Initial load < 3 seconds on GitHub Pages
- **NFR-002**: API polling interval configurable (default 10s)
- **NFR-003**: WebSocket reconnect with exponential backoff
- **NFR-004**: ML event buffer flushes every 30s (no network spam)
- **NFR-005**: Phaser chunk split from app code in Vite build (manualChunks)
- **NFR-006**: Target 244 Hz (244 fps) sustained rendering on dual RTX 5070 Ti
- **NFR-007**: Tactile feedback on all interactive elements (scale tweens, glow pulses, click depress, hover lift, screen shake on errors)
- **NFR-008**: AI-generated visual assets (particle textures, background schematics, node icons) via local Ollama/TRELLIS.2
- **NFR-009**: FPS counter and performance overlay (toggle with F12) showing frame time, draw calls, GPU memory
- **NFR-010**: Entire GitHub Pages site served by the Phaser app (no static HTML pages) — single SPA with hash routing
- **NFR-011**: Neuroscience-informed UX — tactile feedback, reward loops, and visual pleasure designed per dopamine/serotonin response research

### References

- **[PMC] The Neuroscience of Happiness and Pleasure** — Kringelbach, M.L. & Berridge, K.C. (2010). Informs NFR-007 (tactile feedback) and NFR-011 (reward response design). Dopaminergic reward signals from visual feedback loops (hover → glow → click → confirmation → satisfaction cycle). Applied to: status jewel color changes, gear rotation persistence, transition animations, ML prediction confidence displays.
- **[Phaser 3.88.2]** — https://phaser.io/phaser3 — GPU-accelerated 2D rendering engine
- **[SLATE Design Tokens v3.1.0]** — `.slate_identity/design-tokens.json` — locked brand identity

---

## 7. Unified Site Architecture (v2.1 — All Pages in Phaser)

The **entire GitHub Pages site** is one Phaser application. No static HTML pages remain.

### 7.1 Public Scenes (replacing old HTML pages)

| Scene | Replaces | Hash Route | Content |
|-------|----------|------------|---------|
| `LandingScene` | `index.html` | `#landing` | Hero, agent logos, feature pillars, CTA |
| `AboutScene` | `how-it-works.html`, `architecture.html` | `#about` | Architecture diagram, agent roles, stats |
| `BrandScene` | `brand.html`, `components.html` | `#brand` | Design tokens, colors, typography, grid |
| `LearnScene` | `learn/index.html` | `#learn` | Quick start, topic cards, resources |

### 7.2 Hash Routing

All navigation uses `window.location.hash` for deep linking:
- `#landing`, `#about`, `#brand`, `#learn` — public scenes
- `#hub`, `#workflow`, `#agents`, `#techtree`, `#inference`, `#analytics`, `#control` — dashboard scenes
- Old URLs redirect via minimal HTML files (meta refresh + JS redirect)

### 7.3 SEO Strategy

- Root `index.html` contains full meta tags, OG/Twitter cards, structured data (JSON-LD)
- Hidden `.seo-content` div with semantic HTML for crawlers that don't execute JS
- Old page URLs redirect to hash routes (preserves existing SEO equity)

---

## 8. Success Criteria

- **SC-001**: Dashboard loads and displays system status within 3 seconds
- **SC-002**: All 13 scenes (4 public + 7 dashboard + Boot + Preload) are navigable and render correct data
- **SC-003**: Task CRUD operations work through WorkflowScene
- **SC-004**: Tech tree renders with correct node status colors
- **SC-005**: Discord Activity embeds and shows read-only dashboard
- **SC-006**: ML workflow recorder captures events and stores locally
- **SC-007**: After 1 week of usage, ML system predicts at least 3 workflow patterns
- **SC-008**: Zero game code remains in the codebase (no combat, no dice, no NPCs)
- **SC-009**: GitHub Pages root `index.html` IS the Phaser app (single SPA)
- **SC-010**: Offline mode displays cached data with clear offline indicator
- **SC-011**: All old page URLs redirect correctly via hash routing
- **SC-012**: SEO meta tags, OG cards, and structured data present in root HTML

---

## 9. Verification Checklist

- [ ] All game code removed (GameScene, CombatScene, enemies, dice, NPC dialogue)
- [ ] 7 dashboard scenes implemented and navigable
- [ ] `slate-phaser-sdk` unchanged and functioning
- [ ] HubScene shows live system status
- [ ] WorkflowScene supports task CRUD
- [ ] TechTreeScene renders interactive graph
- [ ] InferenceScene shows model status and benchmarks
- [ ] AnalyticsScene displays token/cost metrics
- [ ] ControlPanelScene executes orchestrator actions
- [ ] WebSocket real-time updates working
- [ ] ML workflow recorder capturing events
- [ ] Discord Activity template integrated
- [ ] GitHub Pages build produces working static site
- [ ] Offline mode with cached data and indicator
- [ ] All colors match SLATE design tokens
- [ ] `npm run dev` starts Vite HMR dev server
- [ ] `npm run build` produces deployable `dist/`

---

*spec-kit generated | S.L.A.T.E. — It's always better with a blank SLATE*
