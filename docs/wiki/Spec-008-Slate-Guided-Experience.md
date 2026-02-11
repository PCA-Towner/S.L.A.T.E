# SLATE Guided Experience & Brochure UI Specification
<!-- Auto-generated from specs/008-slate-guided-experience/spec.md -->
<!-- Generated: 2026-02-11T06:16:28.821396+00:00 -->

| Property | Value |
|----------|-------|
| **Spec Id** | 008-slate-guided-experience |
| **Status** | completed |
| **Created** | 2026-02-07 |
| **Completed** | 2026-02-07 |
| **Author** | Claude Opus 4.5 |

## Contents

- [Overview](#overview)
- [Design Philosophy](#design-philosophy)
  - [Brochure Site Principles](#brochure-site-principles)
  - [Guided Mode Principles](#guided-mode-principles)
- [Theme Specification (LOCKED)](#theme-specification-locked)
  - [Core Identity](#core-identity)
  - [Color System (Immutable)](#color-system-immutable)
  - [Typography (Immutable)](#typography-immutable)
  - [Spacing Scale (Immutable)](#spacing-scale-immutable)
- [Brochure UI Sections](#brochure-ui-sections)
  - [1. Hero Section](#1-hero-section)
  - [2. Feature Showcase Cards](#2-feature-showcase-cards)
  - [3. System Architecture (Blueprint)](#3-system-architecture-blueprint)
- [Guided Mode Specification](#guided-mode-specification)
  - [Mode States](#mode-states)
  - [Guided Flow Sequence](#guided-flow-sequence)
  - [AI Narration System](#ai-narration-system)
  - [Auto-Execution Engine](#auto-execution-engine)
- [API Endpoints for Guided Mode](#api-endpoints-for-guided-mode)
- [UI Components](#ui-components)
  - [GuidedModeOverlay](#guidedmodeoverlay)
  - [BrochureHero](#brochurehero)
- [Implementation Priority](#implementation-priority)
  - [Phase 1: Lock Theme Spec](#phase-1-lock-theme-spec)
  - [Phase 2: Brochure Elements](#phase-2-brochure-elements)
  - [Phase 3: Guided Mode Core](#phase-3-guided-mode-core)
  - [Phase 4: Guided Mode UI](#phase-4-guided-mode-ui)
  - [Phase 5: AI Integration](#phase-5-ai-integration)
- [Success Metrics](#success-metrics)
- [Theme Lock Declaration](#theme-lock-declaration)

---

## Overview

Transform the SLATE Dashboard into a **product brochure experience** with an **AI-driven guided mode** that actively executes setup steps for users, forcing them down an optimal configuration path.

<details>
<summary>AI Analysis</summary>

> **Requirements**: Transform SLATE Dashboard into a product brochure experience, Implement AI-driven guided mode for setup steps, Force users down an optimal configuration path
> **Implementation Notes**: Will require integration of AI/ML algorithms for guided mode and UI changes for brochure experience.
> **Risks**: Complexity in integrating AI/ML algorithms, Potential user resistance to being 'forced' down a specific path

</details>

## Design Philosophy

<details>
<summary>AI Analysis</summary>

> **Implementation Notes**: This section sets the design philosophy for the project and does not have direct implementation requirements.

</details>

### Brochure Site Principles

1. **Hero-First Design** - Large, impactful hero sections that sell SLATE's value
2. **Feature Showcases** - Visual demonstrations of capabilities before interaction
3. **Social Proof Elements** - System health, uptime, and capability metrics
4. **Progressive Disclosure** - Reveal complexity only when needed
5. **Call-to-Action Focus** - Every section drives toward the next action

> *AI Note*: Brochure site should follow principles of hero-first design, feature showcasing, social proof elements, progressive disclosure, and clear call-to-action focus.

### Guided Mode Principles

1. **AI-Driven Execution** - System performs actions, not just suggests them
2. **Forced Design Path** - Users follow the optimal setup sequence
3. **Zero-Decision Onboarding** - Smart defaults eliminate choice paralysis
4. **Real-Time Feedback** - AI narrates what it's doing and why
5. **Escape Hatches** - Advanced users can exit guided mode

> *AI Note*: Guided Mode Principles outline AI-driven, sequenced setup with smart defaults and real-time feedback.

## Theme Specification (LOCKED)

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define theme colors, fonts, and styles, Ensure consistency across Guided Experience and Brochure UI
> **Implementation Notes**: Use CSS variables for easy theming.
> **Risks**: Inconsistency in color and font usage across teams, Difficulty in maintaining theme changes across platforms

</details>

### Core Identity

```
Name: SLATE Engineering Blueprint Theme
Version: 3.0.0 (LOCKED)
Philosophy: Technical precision meets product elegance
```

> *AI Note*: Establish a core identity for the SLATE Engineering Blueprint Theme v3.0.0

### Color System (Immutable)

```css
/* Primary Brand */
--slate-primary: #B85A3C;         /* Anthropic-inspired warm rust */
--slate-primary-light: #D4785A;
--slate-primary-dark: #8B4530;

/* Blueprint Engineering */
--blueprint-bg: #0D1B2A;          /* Deep technical blue */
--blueprint-grid: #1B3A4B;        /* Subtle grid lines */
--blueprint-accent: #98C1D9;      /* Highlight color */
--blueprint-node: #E0FBFC;        /* Node backgrounds */

/* Status Semantics */
--status-active: #22C55E;         /* Green - connected/running */
--status-pending: #F59E0B;        /* Amber - in progress */
--status-error: #EF4444;          /* Red - failed/error */
--status-inactive: #6B7280;       /* Gray - stopped/offline */

/* Wizard Flow */
--step-active: #3B82F6;           /* Current step highlight */
--step-complete: #22C55E;         /* Completed checkmark */
--step-pending: #9CA3AF;          /* Future step muted */
```

> *AI Note*: This section specifies an immutable color system for SLATE Guided Experience & Brochure UI.

### Typography (Immutable)

```css
--font-display: 'Styrene A', 'Inter Tight', system-ui, sans-serif;
--font-body: 'Tiempos Text', 'Georgia', serif;
--font-mono: 'Cascadia Code', 'JetBrains Mono', 'Consolas', monospace;
```

> *AI Note*: Defines immutable font styles using CSS variables.

### Spacing Scale (Immutable)

```css
--space-xs: 4px;
--space-sm: 8px;
--space-md: 16px;
--space-lg: 24px;
--space-xl: 32px;
--space-2xl: 48px;
--space-3xl: 64px;
```

> *AI Note*: This section defines an immutable spacing scale using CSS custom properties.

## Brochure UI Sections

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define brochure UI sections, Align with SLATE guided experience
> **Implementation Notes**: Refer to the completed specification for detailed design.

</details>

### 1. Hero Section

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│     ████  S.L.A.T.E.  ████                                     │
│     Synchronized Living Architecture                            │
│     for Transformation and Evolution                            │
│                                                                 │
│     [  Start Guided Setup  ]    [  Advanced Mode  ]            │
│                                                                 │
│     ▼ Scroll to Explore                                        │
└─────────────────────────────────────────────────────────────────┘
```

> *AI Note*: Design and implement the hero section as specified.

### 2. Feature Showcase Cards

```
┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│   🧠 AI     │  │   ⚡ GPU    │  │   🤖 Agent  │  │   📦 Git   │
│   Local     │  │   Dual      │  │   Agentic   │  │   Actions  │
│   Inference │  │   Compute   │  │   Workflows │  │   Runner   │
│             │  │             │  │             │  │             │
│  Ollama +   │  │  RTX 5070   │  │  Claude +   │  │  Self-     │
│  Foundry    │  │  Ti x2      │  │  Copilot    │  │  Hosted    │
└─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘
```

> *AI Note*: Create feature showcase cards for AI, GPU, Agent, and Git features.

### 3. System Architecture (Blueprint)

```
┌─────────────────────────────────────────────────────────────────┐
│  ╔═══════════════════════════════════════════════════════════╗  │
│  ║  S.L.A.T.E. ARCHITECTURE BLUEPRINT                        ║  │
│  ╠═══════════════════════════════════════════════════════════╣  │
│  ║                                                           ║  │
│  ║     [Dashboard]──────[SLATE Core]──────[Ollama]          ║  │
│  ║          │                │                │              ║  │
│  ║          └────────┬───────┴────────┬──────┘              ║  │
│  ║                   │                │                      ║  │
│  ║          [GitHub Runner]    [Claude Code]                 ║  │
│  ║                   │                │                      ║  │
│  ║              [Docker]────────[GPU Cluster]               ║  │
│  ║                                                           ║  │
│  ╚═══════════════════════════════════════════════════════════╝  │
└─────────────────────────────────────────────────────────────────┘
```

> *AI Note*: The system architecture is designed as a blueprint with key components connected via APIs, using Docker and GPU clusters for scalability.

## Guided Mode Specification

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define guided mode functionality, Integrate with brochure UI specification
> **Implementation Notes**: Leverage existing UI components where possible.
> **Risks**: Compatibility issues with existing UI elements, Potential performance impact due to additional functionality

</details>

### Mode States

```python
class GuidedModeState:
    INACTIVE = "inactive"      # Standard dashboard mode
    INITIALIZING = "init"      # Scanning system
    EXECUTING = "executing"    # AI performing action
    WAITING = "waiting"        # Waiting for external process
    PAUSED = "paused"          # User intervention required
    COMPLETE = "complete"      # All steps finished
```

> *AI Note*: Define mode states for guided experience using Python.

### Guided Flow Sequence

```
1. WELCOME
   - Display hero with value proposition
   - AI: "Let me set up your SLATE environment..."
   - Auto-advance after 3 seconds

2. SYSTEM_SCAN
   - AI: "Scanning your system for installed services..."
   - Auto-detect: Python, GPU, Ollama, Docker, Claude Code
   - Display results with status badges
   - Auto-advance when scan complete

3. CORE_SERVICES
   - AI: "Configuring core SLATE services..."
   - Execute: Start dashboard server
   - Execute: Initialize orchestrator
   - Execute: Configure GPU scheduler
   - Auto-advance when all pass

4. AI_BACKENDS
   - AI: "Setting up local AI inference..."
   - Execute: Check Ollama connection
   - Execute: Verify models (mistral-nemo)
   - Execute: Test inference endpoint
   - Auto-advance when ready

5. INTEGRATIONS
   - AI: "Connecting external services..."
   - Execute: Verify GitHub authentication
   - Execute: Check Docker daemon
   - Execute: Validate MCP server
   - Auto-advance when connected

6. VALIDATION
   - AI: "Running comprehensive validation..."
   - Execute: Health check all services
   - Execute: Test workflow dispatch
   - Execute: Verify GPU access
   - Auto-advance when validated

7. COMPLETE
   - AI: "Your SLATE system is fully operational!"
   - Display system summary
   - Offer: "Continue to Dashboard" or "Run AI Task"
```

> *AI Note*: This section outlines the guided flow sequence for setting up and validating the SLATE system.

### AI Narration System

```python
class AIGuidanceNarrator:
    """AI voice that guides users through setup."""

    def narrate(self, action: str, status: str) -> str:
        """Generate contextual guidance text."""

    def explain_action(self, action: str) -> str:
        """Explain what the system is about to do."""

    def report_result(self, action: str, success: bool) -> str:
        """Report the outcome of an action."""

    def suggest_next(self) -> str:
        """Suggest the next step in the flow."""
```

> *AI Note*: Develop an AI-driven narration system for guiding users through setup.

### Auto-Execution Engine

```python
class GuidedExecutor:
    """Executes setup steps automatically."""

    async def execute_step(self, step: GuidedStep) -> StepResult:
        """Execute a guided mode step."""
        # 1. Announce action via AI narrator
        # 2. Execute the actual command/check
        # 3. Report result
        # 4. Auto-advance or pause for error

    async def recover_from_error(self, error: Exception) -> bool:
        """Attempt automatic error recovery."""
        # Use Ollama to diagnose and suggest fixes
```

> *AI Note*: Implement auto-execution engine for guided steps with automatic error recovery.

## API Endpoints for Guided Mode

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/guided/start` | POST | Start guided mode |
| `/api/guided/status` | GET | Get current guided state |
| `/api/guided/step` | GET | Get current step details |
| `/api/guided/advance` | POST | Force advance to next step |
| `/api/guided/pause` | POST | Pause guided execution |
| `/api/guided/resume` | POST | Resume guided execution |
| `/api/guided/exit` | POST | Exit guided mode |
| `/api/guided/narrate` | GET | Get AI narration for current state |

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement API endpoints for guided mode, Handle POST requests for starting, pausing, resuming, advancing, and exiting guided mode, Handle GET requests for retrieving current state, step details, and AI narration
> **Implementation Notes**: Ensure proper authentication and authorization for each endpoint. Implement rate limiting to prevent abuse.
> **Risks**: Inconsistent behavior across different clients due to varying network conditions, Security vulnerabilities if endpoints are not properly secured

</details>

## UI Components

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define reusable UI components, Ensure consistency across guided experience and brochure UI
> **Implementation Notes**: Use a component-based approach, maintain a design system for consistency.
> **Risks**: Inconsistency in component styling or behavior across different pages, Difficulty in maintaining and updating components

</details>

### GuidedModeOverlay

Full-screen overlay that takes control during guided mode.

```html
<div class="guided-overlay active">
    <div class="guided-header">
        <div class="guided-progress">Step 3 of 7</div>
        <button class="guided-exit">Exit Guided Mode</button>
    </div>

    <div class="guided-content">
        <div class="guided-narrator">
            <div class="narrator-avatar">🤖</div>
            <div class="narrator-text">
                "I'm now configuring your GPU scheduler for optimal
                dual-GPU load balancing..."
            </div>
        </div>

        <div class="guided-action">
            <div class="action-visual">
                <!-- Animated visualization of current action -->
            </div>
            <div class="action-status">
                <span class="status-dot active"></span>
                Configuring GPU Scheduler...
            </div>
        </div>
    </div>

    <div class="guided-footer">
        <div class="step-indicators">
            <span class="step complete">1</span>
            <span class="step complete">2</span>
            <span class="step active">3</span>
            <span class="step pending">4</span>
            <span class="step pending">5</span>
            <span class="step pending">6</span>
            <span class="step pending">7</span>
        </div>
    </div>
</div>
```

> *AI Note*: The GuidedModeOverlay section specifies a full-screen UI component for guided mode with progress tracking, narration, and interactive elements.

### BrochureHero

Marketing-style hero component.

```html
<section class="brochure-hero">
    <div class="hero-background">
        <!-- Animated blueprint grid -->
    </div>
    <div class="hero-content">
        <div class="hero-logo">
            <!-- Animated starburst logo -->
        </div>
        <h1 class="hero-title">S.L.A.T.E.</h1>
        <p class="hero-subtitle">
            Synchronized Living Architecture for<br>
            Transformation and Evolution
        </p>
        <div class="hero-stats">
            <div class="stat">
                <span class="stat-value">2x</span>
                <span class="stat-label">RTX 5070 Ti</span>
            </div>
            <div class="stat">
                <span class="stat-value">100%</span>
                <span class="stat-label">Local AI</span>
            </div>
            <div class="stat">
                <span class="stat-value">0</span>
                <span class="stat-label">Cloud Costs</span>
            </div>
        </div>
        <div class="hero-cta">
            <button class="cta-primary" onclick="startGuidedMode()">
                Start Guided Setup
            </button>
            <button class="cta-secondary" onclick="enterAdvancedMode()">
                Advanced Mode
            </button>
        </div>
    </div>
</section>
```

> *AI Note*: Create a marketing-style hero component for SLATE Guided Experience & Brochure UI Specification.

## Implementation Priority

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement features based on priority
> **Implementation Notes**: Priority levels should be clearly defined and communicated
> **Risks**: Misinterpretation of priorities, Delays due to high-priority tasks

</details>

### Phase 1: Lock Theme Spec

- [x] Define immutable color system
- [x] Define typography scale
- [x] Define spacing scale
- [x] Create design-tokens.py updates
- [ ] Generate locked CSS file

> *AI Note*: Phase 1 aims to create a consistent theme by defining immutable colors, typography scale, and spacing scale.

### Phase 2: Brochure Elements

- [ ] Hero section with animated background
- [ ] Feature showcase cards
- [ ] Stats/metrics display
- [ ] CTA buttons

> *AI Note*: Phase 2 focuses on implementing interactive and engaging brochure elements.

### Phase 3: Guided Mode Core

- [ ] GuidedModeState management
- [ ] Step execution engine
- [ ] AI narrator integration
- [ ] Auto-advance logic

> *AI Note*: Phase 3 focuses on implementing core functionalities for guided mode.

### Phase 4: Guided Mode UI

- [ ] Full-screen overlay
- [ ] Step progress indicators
- [ ] Narrator bubble
- [ ] Action visualizations

> *AI Note*: Phase 4 focuses on implementing UI elements for guided mode.

### Phase 5: AI Integration

- [ ] Ollama narration prompts
- [ ] Error diagnosis
- [ ] Recovery suggestions
- [ ] Contextual help

> *AI Note*: Phase 5 focuses on integrating AI functionalities using Ollama for narration, error diagnosis, recovery suggestions, and contextual help.

## Success Metrics

1. **Zero-Click Setup**: User can complete setup without manual configuration
2. **Sub-5-Minute Onboarding**: Full system ready in under 5 minutes
3. **100% Detection Rate**: All installed services auto-detected
4. **Graceful Degradation**: Missing services don't block progress
5. **Exit Accessibility**: Advanced users can exit at any point

<details>
<summary>AI Analysis</summary>

> **Requirements**: Zero-Click Setup, Sub-5-Minute Onboarding, 100% Detection Rate
> **Implementation Notes**: Implement user-friendly setup process with automatic detection of services and graceful handling of missing ones.
> **Risks**: Complexity in implementing zero-click setup, Ensuring consistent performance across different systems for sub-5-minute onboarding, Potential false positives/negatives impacting detection rate

</details>

## Theme Lock Declaration

```
╔═══════════════════════════════════════════════════════════════╗
║                    THEME SPECIFICATION LOCK                    ║
╠═══════════════════════════════════════════════════════════════╣
║                                                               ║
║  Version: 3.0.0                                               ║
║  Status: LOCKED                                               ║
║  Date: 2026-02-07                                             ║
║                                                               ║
║  The following are immutable:                                 ║
║  - Primary color palette                                      ║
║  - Blueprint engineering colors                               ║
║  - Status semantic colors                                     ║
║  - Typography families                                        ║
║  - Spacing scale values                                       ║
║                                                               ║
║  Improvements must be additive, not breaking.                 ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Primary color palette is immutable, Blueprint engineering colors are immutable, Status semantic colors are immutable
> **Implementation Notes**: This section locks the theme specification version at 3.0.0 as of February 7, 2026.
> **Risks**: Breaking changes may occur if improvements are not additive, Difficulty in maintaining consistency with locked specifications

</details>

---
*Source: [specs/008-slate-guided-experience/spec.md](../../../specs/008-slate-guided-experience/spec.md)*
