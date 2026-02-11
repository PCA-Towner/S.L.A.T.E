# Specification: SLATE Generative Onboarding UI
<!-- Auto-generated from specs/010-slate-generative-onboarding/spec.md -->
<!-- Generated: 2026-02-11T06:18:59.301173+00:00 -->

| Property | Value |
|----------|-------|
| **Spec Id** | 010-slate-generative-onboarding |
| **Status** | completed |
| **Created** | 2026-02-07 |
| **Author** | Claude Opus 4.5 |

## Contents

- [Overview](#overview)
- [Goals](#goals)
- [Architecture](#architecture)
  - [VSCode Extension Components](#vscode-extension-components)
  - [Python Backend](#python-backend)
- [Design System (Spec 007 Alignment)](#design-system-spec-007-alignment)
  - [Color Palette](#color-palette)
  - [Typography](#typography)
- [Guided Install Flow](#guided-install-flow)
  - [7 Steps](#7-steps)
  - [AI Narration Examples](#ai-narration-examples)
- [UI Components](#ui-components)
  - [Hero Section](#hero-section)
  - [Guided Mode Overlay](#guided-mode-overlay)
- [Generative UI Engine](#generative-ui-engine)
  - [System Analysis](#system-analysis)
  - [AI Narration](#ai-narration)
  - [Animation Hints](#animation-hints)
- [Files Created](#files-created)
  - [TypeScript (VSCode Extension)](#typescript-vscode-extension)
  - [Python (Backend)](#python-backend)
  - [Package.json Updates](#packagejson-updates)
- [Testing](#testing)
  - [TypeScript Compilation](#typescript-compilation)
  - [System Analysis](#system-analysis)
  - [AI Narration](#ai-narration)
- [Success Metrics](#success-metrics)
- [Integration Points](#integration-points)
  - [With Spec 008 (Guided Experience)](#with-spec-008-guided-experience)
  - [With Spec 009 (Roadmap Awareness)](#with-spec-009-roadmap-awareness)
  - [With @slate Participant](#with-slate-participant)

---

## Overview

Full GUI development for the SLATE VSCode extension with AI-driven generative onboarding, brochure-style UI, and automated install processes powered by local Ollama inference.

<details>
<summary>AI Analysis</summary>

> **Requirements**: Full GUI development for the SLATE VSCode extension, AI-driven generative onboarding, Brochure-style UI
> **Implementation Notes**: Utilize Ollama inference engine for AI-driven features.
> **Risks**: Integration challenges with VSCode extension platform, Performance issues due to AI processing, Ensuring user privacy and data security with AI interactions

</details>

## Goals

1. **Brochure-Style Hero** - Product-quality landing experience in VSCode sidebar
2. **7-Step Guided Install** - Automated system setup with zero user decisions
3. **AI Narration** - Real-time AI-generated guidance via local Ollama
4. **Generative Components** - Dynamic UI based on system state
5. **Design Token Alignment** - Consistent with spec-007 engineering theme

<details>
<summary>AI Analysis</summary>

> **Requirements**: Create a product-quality landing experience for VSCode sidebar, Implement an automated system setup with zero user decisions, Integrate real-time AI-generated guidance using local Ollama
> **Implementation Notes**: This section requires expertise in VSCode extensions, automation scripting, AI integration, and UI/UX design. Familiarity with the Ollama library is necessary.
> **Risks**: Complexity in integrating AI narration with local Ollama, Potential performance issues due to dynamic UI updates, Design token alignment might require frequent updates

</details>

## Architecture

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define architecture for SLATE Generative Onboarding UI
> **Implementation Notes**: Consider scalability, performance, and maintainability
> **Risks**: Incompatibility with existing systems, Complexity leading to development delays

</details>

### VSCode Extension Components

| Component | File | Description |
|-----------|------|-------------|
| GuidedInstallWebview | `slateGuidedInstallView.ts` | Main onboarding UI |
| ControlBoard | `slateControlBoardView.ts` | Dev cycle + learning |
| Dashboard | `slateDashboardView.ts` | FastAPI iframe embed |

> *AI Note*: This section outlines the components required for SLATE Generative Onboarding UI.

### Python Backend

| Module | Description |
|--------|-------------|
| `slate_generative_ui.py` | AI narration + system analysis |
| `guided_workflow.py` | Step execution engine |
| `guided_mode.py` | State management |

> *AI Note*: Develop Python backend modules to handle AI narration, step execution, and state management for SLATE Generative Onboarding UI.

## Design System (Spec 007 Alignment)

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define alignment for Design System
> **Implementation Notes**: Use consistent units and measurements across the system.
> **Risks**: Inconsistency in alignment leading to visual discrepancies, Difficulty in maintaining consistency across updates

</details>

### Color Palette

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
```

> *AI Note*: This section specifies a color palette for the SLATE Generative Onboarding UI, including primary brand colors and status semantics.

### Typography

```css
--font-display: 'Segoe UI', 'Inter', system-ui, sans-serif;
--font-mono: 'Cascadia Code', 'JetBrains Mono', 'Consolas', monospace;
```

> *AI Note*: This section specifies default fonts for display and monospace/monochrome text using CSS custom properties.

## Guided Install Flow

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define guided install flow, Include onboarding UI
> **Implementation Notes**: Use SLATE framework for generative onboarding UI.
> **Risks**: Compatibility issues with SLATE, UI design may require iterations

</details>

### 7 Steps

```
1. WELCOME          → Hero display, value proposition
2. SYSTEM SCAN      → Detect Python, GPU, Ollama, Docker, GitHub
3. CORE SERVICES    → Configure venv, deps, dashboard, orchestrator
4. AI BACKENDS      → Verify Ollama, check models, test inference
5. INTEGRATIONS     → GitHub auth, Docker, MCP server, runner
6. VALIDATION       → Health check, GPU access, workflow test
7. COMPLETE         → Summary, AI recommendations, next steps
```

> *AI Note*: This section outlines a seven-step guided installation flow for the SLATE Generative Onboarding UI.

### AI Narration Examples

Generated by local Ollama (mistral-nemo):

**Welcome:**
> "Hello Developer! Welcome to your new AI playground. No cloud costs here - let's rock with dual GPU power!"

**AI Backends:**
> "Exciting news! Configuring Ollama for local AI means you can now run powerful models locally, avoiding API costs while keeping all the capabilities!"

**Complete:**
> "Congratulations! Your SLATE system is fully operational. Try '@slate /run' in VS Code to get started!"

> *AI Note*: Generate engaging AI narrations for SLATE's guided installation flow.

## UI Components

<details>
<summary>AI Analysis</summary>

> **Requirements**: Design reusable UI components, Ensure consistency across the onboarding process
> **Implementation Notes**: Use a component-based approach with React or Vue.js.
> **Risks**: Inconsistent styling across components, Difficulty in maintaining and updating components

</details>

### Hero Section

```
┌─────────────────────────────────────────────────────────────────┐
│                        ✷ Starburst Logo ✷                       │
│                                                                 │
│                       S . L . A . T . E .                       │
│             Synchronized Living Architecture for                │
│               Transformation and Evolution                      │
│                                                                 │
│        ┌──────────┐    ┌──────────┐    ┌──────────┐           │
│        │ 2x GPU   │    │ 100%     │    │ $0       │           │
│        │ 5070 Ti  │    │ Local AI │    │ Cloud    │           │
│        └──────────┘    └──────────┘    └──────────┘           │
│                                                                 │
│               [  Start Guided Setup  ]                          │
│               [    Advanced Mode     ]                          │
│                                                                 │
│    ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐             │
│    │  🧠 AI │  │  ⚡GPU  │  │ 🤖Agent│  │ 📦 CI  │             │
│    │ Local  │  │  Dual  │  │ Agentic│  │ Runner │             │
│    └────────┘  └────────┘  └────────┘  └────────┘             │
└─────────────────────────────────────────────────────────────────┘
```

> *AI Note*: The Hero Section displays branding, features, and setup options for SLATE.

### Guided Mode Overlay

```
┌─────────────────────────────────────────────────────────────────┐
│    ●────●────●────◐────○────○────○      Step 4 of 7            │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────┐                                                       │
│  │  🤖  │  "Exciting news! Configuring Ollama for local AI..."  │
│  └──────┘                                                       │
├─────────────────────────────────────────────────────────────────┤
│  AI Backends                                    [Executing]      │
│  Setting up local AI inference                                  │
│                                                                 │
│  ◐ Verify Ollama connection          Ollama connected          │
│  ✓ Check installed models            5 models available        │
│  ○ Ensure mistral-nemo available                                │
│  ○ Test inference endpoint                                      │
├─────────────────────────────────────────────────────────────────┤
│             [Skip]                    [Exit]                     │
└─────────────────────────────────────────────────────────────────┘
```

> *AI Note*: This section outlines the guided mode overlay for setting up local AI inference using Ollama.

## Generative UI Engine

<details>
<summary>AI Analysis</summary>

> **Requirements**: Develop a generative UI engine
> **Implementation Notes**: This task involves creating an engine that generates user interfaces based on given parameters.
> **Risks**: Complexity of UI generation algorithm, Compatibility issues with different platforms

</details>

### System Analysis

```python
@dataclass
class SystemAnalysis:
    python_version: Optional[str]
    gpu_count: int
    gpu_models: List[str]
    total_vram_gb: float
    ollama_available: bool
    ollama_models: List[str]
    docker_available: bool
    github_authenticated: bool
    recommendations: List[str]
```

> *AI Note*: Define a class for system analysis with attributes for hardware, software availability, and recommendations.

### AI Narration

```python
async def generate_narration(step: OnboardingStep) -> str:
    """Generate AI narration via local Ollama."""
    prompt = f"Generate a brief, encouraging message for {step.title}..."
    response = await query_ollama(prompt, model="mistral-nemo")
    return response or fallback_narration[step]
```

> *AI Note*: Generates AI narration for onboarding steps using Ollama.

### Animation Hints

| Step | Animations |
|------|------------|
| Welcome | pulse-logo, fade-in-title, slide-up-cta |
| System Scan | scan-wave, detect-pulse, check-appear |
| Core Services | config-spin, service-stack, connect-lines |
| AI Backends | brain-pulse, model-load, inference-flow |
| Integrations | link-connect, sync-arrows, api-pulse |
| Validation | check-cascade, green-wave, success-burst |
| Complete | celebration-burst, confetti, glow-pulse |

> *AI Note*: This section specifies animations for each step of the SLATE Generative Onboarding UI.

## Files Created

<details>
<summary>AI Analysis</summary>

> **Requirements**: Files created for SLATE Generative Onboarding UI

</details>

### TypeScript (VSCode Extension)

| File | Lines | Description |
|------|-------|-------------|
| `slateGuidedInstallView.ts` | ~800 | Full guided install webview |

> *AI Note*: This section specifies the creation of a guided installation view for SLATE Generative Onboarding UI as a TypeScript file within a VSCode extension.

### Python (Backend)

| File | Lines | Description |
|------|-------|-------------|
| `slate_generative_ui.py` | ~450 | Generative UI engine |

> *AI Note*: Develop a Python backend for the SLATE Generative Onboarding UI's generative UI engine.

### Package.json Updates

- Added `slate.guidedInstall` view to sidebar
- Registered above Control Board and Dashboard

> *AI Note*: This section describes updates to package.json for integrating a guided installation view.

## Testing

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define testing strategy, Identify test cases, Implement automated tests
> **Implementation Notes**: Consider using popular testing frameworks like Jest or Mocha.
> **Risks**: Incomplete test coverage, Test suite maintenance overhead

</details>

### TypeScript Compilation

```bash
cd plugins/slate-copilot && npm run compile
# Compiles without errors
```

> *AI Note*: This section specifies compiling TypeScript files for the SLATE Generative Onboarding UI.

### System Analysis

```bash
python slate/slate_generative_ui.py --analyze-system
# Python: Python 3.11.9
# GPUs: 2 (NVIDIA GeForce RTX 5070 Ti, NVIDIA GeForce RTX 5070 Ti)
# VRAM: 31.8 GB
# Ollama: Available
# Models: slate-planner, slate-fast, slate-coder, llama3.2, nomic-embed-text
# Docker: Available
# GitHub: Authenticated
```

> *AI Note*: This section specifies system analysis using a Python script to verify GPU availability, Ollama model presence, Docker availability, and GitHub authentication.

### AI Narration

```bash
python slate/slate_generative_ui.py --narrate welcome
# [welcome] "Hello Developer! Welcome to your new AI playground..."
```

> *AI Note*: This section specifies the implementation of a welcome message using AI narration.

## Success Metrics

1. **Zero-Click Install** - User clicks "Start Guided Setup" and system configures itself
2. **AI Narration** - Real-time AI-generated guidance at each step
3. **System Detection** - 100% auto-detection of installed services
4. **Token Efficiency** - AI narration uses local Ollama (zero cloud cost)
5. **Design Consistency** - All UI matches spec-007 engineering theme

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement zero-click install for user convenience, Integrate real-time AI-generated guidance for each setup step, Achieve 100% auto-detection of installed services
> **Implementation Notes**: Leverage Ollama API for AI narration, ensure efficient token usage. Use automated service detection libraries.
> **Risks**: AI narration may have limited accuracy or understanding of user's context, Ollama API might have rate limits or downtime affecting user experience

</details>

## Integration Points

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define integration points for SLATE Generative Onboarding UI
> **Implementation Notes**: Identify existing APIs and systems to integrate with.
> **Risks**: Incompatibility between systems, Changes in external APIs affecting stability

</details>

### With Spec 008 (Guided Experience)

- Uses same step flow architecture
- Shares AI narration system
- Inherits brochure UI principles

> *AI Note*: Reuses architecture, AI narration, and UI principles from existing SLATE Generative Onboarding UI.

### With Spec 009 (Roadmap Awareness)

- Guided install sets initial dev cycle stage
- Connects to learning system on completion
- Initializes achievement tracking

> *AI Note*: This section outlines the initial setup and integration points for the SLATE Generative Onboarding UI.

### With @slate Participant

- "Start Guided Setup" available via `/install` command
- AI recommendations link to participant commands
- Completion suggests `@slate /run`

> *AI Note*: This section outlines the integration points for @slate participant during onboarding.

---
*Source: [specs/010-slate-generative-onboarding/spec.md](../../../specs/010-slate-generative-onboarding/spec.md)*
