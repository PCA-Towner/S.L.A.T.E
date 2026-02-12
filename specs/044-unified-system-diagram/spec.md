# Spec 044: Unified System Diagram — Mermaid-Style Tech Tree + System Map

<!-- Created: 2026-02-11 | Author: Claude Opus 4.6 -->
<!-- Status: specified -->
<!-- Category: visualization, interactive-learning -->
<!-- Related: spec-028 (Phaser Dashboard), spec-007 (Design System), spec-012 (Watchmaker Dashboard) -->

---

## 1. Overview

SLATE needs a **single unified diagram** that combines the tech tree, system architecture map, and development lifecycle into one interactive, navigable visualization. This replaces the fragmented views (separate tech tree page, separate architecture page, separate status page) with a **mermaid-style graph** rendered in Phaser 3 as part of the unified site.

### Problem Statement

Currently:
- Tech tree is a flat list of specs with status badges
- Architecture is a static block diagram
- System status is a separate dashboard scene
- Development lifecycle (spec → plan → tasks → implement → complete) is not visualized
- **No single view shows how everything relates**

### Solution

A **unified interactive graph** that shows:
1. **Specifications** as nodes (with lifecycle status colors)
2. **Services** as nodes (with health status)
3. **Dependencies** as directional edges (spec depends on spec, service depends on service)
4. **Development cycle** as flow paths (draft → specified → planned → tasked → implementing → complete)
5. **System map** as clusters (AI backends, GitHub integration, frontend, infrastructure)

The graph is both:
- **Mermaid-compatible** — can export as Mermaid markdown for GitHub rendering
- **Phaser-interactive** — rendered in the TechTreeScene with pan/zoom/click

---

## 2. Graph Schema

### 2.1 Node Types

| Type | Shape | Color | Examples |
|------|-------|-------|----------|
| `spec` | Rectangle with rounded corners | Status-colored border | Spec 028 (Phaser Dashboard) |
| `service` | Circle | Health-colored fill | Ollama, Dashboard, ChromaDB |
| `agent` | Hexagon | Role-colored | Claude Code, Copilot, Antigravity |
| `workflow` | Diamond | Phase-colored | CI, Nightly, AI Maintenance |
| `infrastructure` | Rectangle | Blueprint accent | K8s, Docker, GitHub Runner |
| `milestone` | Star/octagon | Gold when achieved | v1.0 Launch, 50% Test Coverage |

### 2.2 Edge Types

| Type | Style | Meaning |
|------|-------|---------|
| `depends_on` | Solid arrow | Hard dependency |
| `uses` | Dashed arrow | Runtime dependency |
| `produces` | Dotted arrow → | Data flow |
| `evolves_to` | Thick gradient arrow | Lifecycle progression |
| `integrates` | Double line | Bidirectional integration |

### 2.3 Cluster Groups

| Cluster | Contents |
|---------|----------|
| **AI Backends** | Ollama, Foundry Local, Claude Code, ML Pipeline |
| **Frontend** | Phaser Dashboard, GitHub Pages, Discord Activity |
| **Infrastructure** | K8s, Docker, GitHub Runner, Self-hosted Runner |
| **GitHub** | Actions, Boards, Discussions, Wiki, Pages |
| **Specs** | All 44+ specifications grouped by category |
| **Development Cycle** | Draft → Specified → Planned → Tasked → Implementing → Complete |

---

## 3. Mermaid Export Format

The graph must be exportable as Mermaid markdown for GitHub README/wiki rendering:

```
graph TD
    subgraph AI_Backends["AI Backends"]
        ollama["Ollama<br/>mistral-nemo"]
        foundry["Foundry Local<br/>ONNX"]
        claude["Claude Code<br/>Opus 4.6"]
        ml["ML Pipeline<br/>Workflow Learning"]
    end

    subgraph Frontend["Frontend"]
        phaser["Phaser Dashboard<br/>Spec 028"]
        pages["GitHub Pages"]
        discord["Discord Activity"]
    end

    subgraph Specs["Specifications"]
        s028["028 Phaser Dashboard"]
        s044["044 System Diagram"]
        s007["007 Design System"]
    end

    subgraph Lifecycle["Development Cycle"]
        draft --> specified --> planned --> tasked --> implementing --> complete
    end

    phaser -->|uses| ollama
    phaser -->|uses| foundry
    s028 -->|depends_on| s007
    s044 -->|depends_on| s028
```

---

## 4. Phaser Interactive Rendering

### 4.1 Rendering in TechTreeScene

The existing `TechTreeScene` in spec 028 is upgraded to render this unified graph:

- **Force-directed layout** — D3-inspired spring physics simulated in Phaser update loop
- **Cluster grouping** — colored bounding boxes around cluster groups
- **Pan/zoom** — pointer drag + scroll wheel (already implemented)
- **Click to inspect** — click a node to show detail panel (dependencies, status, description)
- **Edge animation** — animated dash pattern on edges showing data flow direction
- **Lifecycle highlight** — click a spec to see its lifecycle path highlighted

### 4.2 Data Source

The graph data comes from:
- `.slate_tech_tree/tech_tree.json` — spec nodes and dependencies
- `/api/status` — service health
- `/api/agents` — agent status
- `/api/services` — service list
- `specs/*/spec.md` — lifecycle status parsed from frontmatter

### 4.3 Graph JSON Schema

```json
{
    "nodes": [
        {
            "id": "spec-028",
            "type": "spec",
            "label": "Phaser Dashboard",
            "status": "implementing",
            "cluster": "frontend",
            "metadata": { "spec_num": 28, "category": "ui" }
        },
        {
            "id": "svc-ollama",
            "type": "service",
            "label": "Ollama",
            "status": "running",
            "cluster": "ai_backends",
            "metadata": { "port": 11434, "models": ["mistral-nemo"] }
        }
    ],
    "edges": [
        { "from": "spec-028", "to": "spec-007", "type": "depends_on" },
        { "from": "spec-028", "to": "svc-ollama", "type": "uses" }
    ],
    "clusters": [
        { "id": "ai_backends", "label": "AI Backends", "color": "#98C1D9" },
        { "id": "frontend", "label": "Frontend", "color": "#B85A3C" }
    ]
}
```

---

## 5. Interactive Learning Integration

This spec directly supports the learning flow (LearnScene in spec 028):

### 5.1 Guided Exploration

- Users can click "Explore Architecture" in LearnScene → navigates to the unified graph
- Guided tour mode: highlights nodes sequentially with explanatory tooltips
- **Development cycle walkthrough**: animates a spec moving through its lifecycle stages

### 5.2 System Understanding

- Hovering over a cluster shows a tooltip explaining what that subsystem does
- Clicking a service node shows its health status and dependent specs
- Dependency chains are visually traceable (click spec → highlight all upstream deps)

### 5.3 Progress Tracking

- Completed specs have solid fill, in-progress have animated border, pending are dimmed
- Overall completion percentage shown in graph title
- Milestones marked as special nodes that light up when all dependencies are complete

---

## 6. ArcVX Documentation Support

Per SLATE spec requirement, this spec includes ArcVX-related documentation:

### 6.1 Graph Export Formats

| Format | Use Case | Tool |
|--------|----------|------|
| **Mermaid** | GitHub markdown rendering | Built-in export |
| **SVG** | Static documentation | Phaser snapshot → SVG conversion |
| **JSON** | Machine-readable | Direct graph data export |
| **ArcVX** | Architecture documentation | Graph → ArcVX diagram format |

### 6.2 ArcVX Mapping

The unified graph can be exported in ArcVX format for architecture documentation tools:
- Nodes → ArcVX components
- Edges → ArcVX relationships
- Clusters → ArcVX domains
- Lifecycle → ArcVX process flow

---

## 7. Requirements

### Functional Requirements

- **FR-001**: Render unified graph with all node types (spec, service, agent, workflow, infrastructure, milestone)
- **FR-002**: Export graph as Mermaid markdown
- **FR-003**: Pan, zoom, and click interaction on graph nodes
- **FR-004**: Cluster grouping with colored boundaries
- **FR-005**: Edge animation showing data flow direction
- **FR-006**: Detail panel on node click (deps, status, description)
- **FR-007**: Lifecycle path highlighting for specs
- **FR-008**: Guided tour mode for learning integration
- **FR-009**: Real-time status updates from API (service health, spec lifecycle)
- **FR-010**: Export as SVG, JSON, and ArcVX formats

### Non-Functional Requirements

- **NFR-001**: Graph renders at 60fps minimum with 100+ nodes
- **NFR-002**: Force layout settles within 2 seconds
- **NFR-003**: Mermaid export matches visual layout
- **NFR-004**: Follows SLATE design tokens (colors, fonts, grid)

---

## 8. Success Criteria

- **SC-001**: Unified graph shows all specs, services, and agents in one view
- **SC-002**: Mermaid export produces valid markdown that renders on GitHub
- **SC-003**: Pan/zoom works smoothly at 244Hz target
- **SC-004**: Guided tour explains system architecture to new users
- **SC-005**: Lifecycle animation shows spec progression path

---

## 9. Verification Checklist

- [ ] Graph renders with correct node types and colors
- [ ] All 44+ specs visible as nodes
- [ ] Service health colors update in real-time
- [ ] Cluster boundaries render correctly
- [ ] Edge animations show flow direction
- [ ] Click on node shows detail panel
- [ ] Mermaid export is valid
- [ ] Guided tour mode works in LearnScene
- [ ] ArcVX export format documented
- [ ] Performance: 100+ nodes at 60fps+
