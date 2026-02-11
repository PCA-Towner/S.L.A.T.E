# Specification: SLATE Interface Systems

**Spec ID**: 042-interface-systems
**Status**: active
**Created**: 2026-02-11
**Author**: Gemini (Antigravity)
**Dependencies**: Spec 007 (Design System), Spec 032 (Landing Page Marketing), Spec 038 (Brochure Security)

<!-- Modified: 2026-02-11T09:49:00-05:00 | Author: Gemini (Antigravity) -->
<!-- Other AIs: Add date+time+marker comments to any changes you make -->

## Overview

Consolidated specification for all SLATE user-facing interface systems. This spec unifies the brochure website, local dashboard web app, and shared design infrastructure into a single reference document.

### Interface Landscape

| Interface | Type | Served From | Audience |
|-----------|------|-------------|----------|
| **Brochure Website** | Static HTML | GitHub Pages | Public (developers, evaluators) |
| **Local Dashboard** | FastAPI + HTML | 127.0.0.1 | Local operator |
| **CLI** | Terminal | Local shell | Developers |
| **IDE Extensions** | VS Code | IDE | Developers |

## 1. Brochure Website

### Site Map

| Page | File | Purpose |
|------|------|---------|
| **Landing** | `docs/pages/index.html` | Hero, features, agents, quickstart, CTA |
| **How It Works** | `docs/pages/how-it-works.html` | Architecture flow diagram |
| **Status/Capabilities** | `docs/pages/status.html` | Feature status matrix |
| **Tech Tree** | `docs/pages/tech-tree.html` | Development roadmap |
| **Brand** | `docs/pages/brand.html` | Design system showcase |
| **Components** | `docs/pages/components.html` | UI component gallery |
| **Learn Center** | `docs/pages/learn/index.html` | Interactive lessons |

### Design System (v7.0)

```
Brand Colors:
  --sl-copper:        #B87333    (primary accent)
  --sl-copper-light:  #D4956B    (hover/emphasis)
  --sl-copper-glow:   #E8A84C    (gradient endpoint)
  --sl-accent:        #5D9CEC    (secondary accent)

Agent Colors:
  --agent-claude:      #D4A27A   (Anthropic bronze)
  --agent-copilot:     #6CC644   (GitHub green)
  --agent-antigravity: #4285F4   (Google blue)

Surfaces:
  --sl-bg:            #050505    (root background)
  --sl-surface-glass: rgba(30,30,30,0.45)  (glassmorphism)
  --sl-text:          #E8E2DE    (primary text)

Typography:
  Sans:  Inter (400-800)
  Mono:  JetBrains Mono (400-500)

Motion:
  --ease-out:    cubic-bezier(0, 0, 0.2, 1)
  --ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1)
```

### Neuroscience Framework (Spec 032)

| Window | Brain Region | Section | Technique |
|--------|-------------|---------|-----------|
| 0-8s | Amygdala | Hero | Animated SVG orbs, immediate value prop |
| 8-20s | Prefrontal Cortex | Features | 5 feature cards (Miller's Law) |
| 20-40s | Hippocampus | Agents + Arch | Memory formation via agent cards + flow diagram |
| 40-60s | Motor Cortex | Quick Start | 3-step code block (action trigger) |
| Exit | | Peak-End CTA | "Start with a blank slate. End with something extraordinary." |

### Security Rules (Spec 038)

**MUST NOT expose on public pages:**
- Port numbers (e.g., `:11434`, `:8080`)
- Specific hardware (GPU model, CPU, RAM amounts)
- API endpoints or paths
- Localhost references
- Internal service names or architecture details

**Replacement strategy:**
| Internal | Public Label |
|----------|-------------|
| `localhost:11434` | "Local LLM" |
| `RTX 4090` | "GPU" |
| `/api/v1/task` | "Orchestration API" |

## 2. Local Dashboard

### Architecture

```
slate_dashboard_server.py (FastAPI, 9165 lines)
  └── slate_web/dashboard_template.py (HTML builder, 5200+ lines)
      └── slate_web/design_system.py (token generator)
```

### CSS Animation Phases

| Phase | Content | Lines |
|-------|---------|-------|
| 1 | Reset, layout, grid, glassmorphism cards | ~800 |
| 2 | Schematic widget library (compact, modal, status) | ~350 |
| 3 | Watchmaker 3D (perspective, z-layers, gears, jewels) | ~350 |
| 4 | Animation system (gear speed tiers, flow lines, shimmer) | ~200 |
| 5 | Information architecture (breadcrumbs, tiers, drill-down) | ~250 |
| 6 | Entrance animations (staggered fadeIn, copper reveal, skeleton) | ~70 |

### Widget Catalog

| Widget | CSS Class | Purpose |
|--------|-----------|---------|
| Watchmaker Card | `.watchmaker-card` | 3D hover with depth tracking |
| Status Jewel | `.status-jewel` | Gem-like radial gradient indicators |
| GPU Workbench | `.gpu-workbench` | Dual GPU meter bars + task list |
| Health Ring | `.health-ring` | Connected service status nodes |
| Service Constellation | `.constellation-view` | SVG network topology |
| Task Pipeline | `.task-pipeline-viz` | Stage-by-stage progress flow |
| Schematic Hero | `.schematic-hero` | Full-width SVG system diagram |
| Schematic Compact | `.schematic-compact` | Sidebar thumbnail widget |

### Entrance Animation Classes

| Class | Effect | Use |
|-------|--------|-----|
| `.entrance-stagger` | Children cascade in (50ms delay each) | Grid containers |
| `.entrance-copper` | Fade-in with copper border flash | Important cards |
| `.skeleton` | Shimmer gradient sweep | Loading placeholders |
| `.skeleton-text` | 12px height text placeholder | Metric labels |
| `.skeleton-metric` | 32px height number placeholder | Large values |
| `.skeleton-bar` | Full-width bar placeholder | Progress bars |

## 3. Shared Design Infrastructure

### Token Generation Flow

```
design_system.py::SlateDesignTokens.generate_tokens("dark")
  → dict of CSS custom properties
  → injected into dashboard_template.py f-string
  → served as inline <style> block
```

### SVG Asset Generators

| Generator | File | Output |
|-----------|------|--------|
| `SlateLogoGenerator.generate()` | `design_system.py` | Starburst logo SVG |
| `GeometricPatternGenerator.constellation_grid()` | `design_system.py` | Background pattern SVG |
| Brochure hero orbs | `index.html` (inline CSS) | Animated orbital CSS |

## 4. Accessibility

- All animations respect `@media (prefers-reduced-motion: reduce)`
- Semantic HTML5 elements used throughout
- ARIA labels on interactive elements
- Color contrast meets WCAG AA on dark surfaces
- Mobile-first responsive breakpoints: 480px, 768px, 1024px

## 5. Performance Budget

| Metric | Target | Current |
|--------|--------|---------|
| Brochure page weight | < 50KB | 42.7KB ✅ |
| Dashboard template | < 250KB | 189.7KB ✅ |
| First Contentful Paint | < 1.5s | N/A (local) |
| External requests (brochure) | 1 (Google Fonts) | 1 ✅ |
| External requests (dashboard) | 0 | 0 ✅ |
