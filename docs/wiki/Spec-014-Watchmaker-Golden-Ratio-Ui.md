# Spec 014: Watchmaker Golden Ratio UI — Guided Operations Overhaul
<!-- Auto-generated from specs/014-watchmaker-golden-ratio-ui/spec.md -->
<!-- Generated: 2026-02-11T06:40:37.147422+00:00 -->

| Property | Value |
|----------|-------|
| **Status** | implementing |
| **Priority** | P0 (Core System Ethos) |
| **Created** | 2026-02-07 |
| **Author** | Copilot |
| **Depends On** | 007, 010, 012, 013 |

## Contents

- [Overview](#overview)
- [Core Ethos](#core-ethos)
- [The Watchmaker Principles (Exhaustive)](#the-watchmaker-principles-exhaustive)
  - [1. PRECISION — The Horologist's Eye](#1-precision-the-horologists-eye)
  - [2. MECHANISM — The Visible Engine](#2-mechanism-the-visible-engine)
  - [3. DEPTH — The Layered Movement](#3-depth-the-layered-movement)
  - [4. FUNCTION — Purpose-Driven Design](#4-function-purpose-driven-design)
  - [5. CRAFT — Beauty in Technical Precision](#5-craft-beauty-in-technical-precision)
- [The Golden Ratio System](#the-golden-ratio-system)
  - [φ (Phi) = 1.6180339887...](#φ-phi-16180339887)
- [Unified Color Palette (Token Unification)](#unified-color-palette-token-unification)
- [Guided Operations Paradigm](#guided-operations-paradigm)
  - [Principle: Buttons > Prompts](#principle-buttons-prompts)
  - [Operation Groups](#operation-groups)
  - [Prompt Ingestion in Onboarding](#prompt-ingestion-in-onboarding)
- [Schematic Design Principles](#schematic-design-principles)
  - [Engineering Drawing Standards (from Spec 013)](#engineering-drawing-standards-from-spec-013)
  - [Watchmaker Craft Details](#watchmaker-craft-details)
- [Application Surfaces](#application-surfaces)
- [Version](#version)

---

## Overview

This specification unifies SLATE's visual identity around two core metaphors:

1. **The Watchmaker** — Precision craftsmanship, visible mechanisms, layered depth
2. **The Golden Ratio (φ = 1.618...)** — Mathematical harmony governing all proportions

It also introduces a paradigm shift: **Guided Operations** — the interface distills
complex system management into buttons, choices, and visual feedback, reducing reliance
on typed prompts.

<details>
<summary>AI Analysis</summary>

> **Requirements**: Unify SLATE's visual identity around two core metaphors, Implement 'The Watchmaker' metaphor with precision craftsmanship, visible mechanisms, layered depth, Implement 'The Golden Ratio' metaphor governing all proportions
> **Implementation Notes**: Design and implement visual elements based on the given metaphors. Integrate Guided Operations into existing system management interfaces.
> **Risks**: Difficulty in translating metaphors into practical design elements, Potential resistance to change from users accustomed to current interface

</details>

## Core Ethos

> **"Like a master horologist, every component has purpose. Like the golden ratio,
> every proportion has harmony. The system guides the operator — not the other way around."**

<details>
<summary>AI Analysis</summary>

> **Requirements**: Design user interface with purpose and harmony, Ensure system guides operator, not the other way around
> **Implementation Notes**: Incorporate principles of horology and golden ratio into UI design.
> **Risks**: Difficulty in maintaining usability while adhering to strict design principles, Potential user resistance to guided operations

</details>

## The Watchmaker Principles (Exhaustive)

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement guided operations overhaul for Watchmaker Golden Ratio UI
> **Implementation Notes**: This section is currently being implemented.

</details>

### 1. PRECISION — The Horologist's Eye

- Pixel-perfect alignment on 8px grid (ISO engineering module)
- No decorative elements without functional purpose
- Typography measured to mathematical ratios
- Component sizes derived from φ (golden ratio)

> *AI Note*: This section outlines the precision and aesthetic guidelines for UI elements, emphasizing alignment, functional purpose, mathematical ratios, and golden ratio.

### 2. MECHANISM — The Visible Engine

- Users see the system working (rotating gears = active processes)
- Data flows rendered as animated traces (ISO 128 line types)
- Status shown as "jewels" (watch bearing stones = health indicators)
- Connection threads between components (spring-like connections)

> *AI Note*: This section specifies the visual representation of system activities and status.

### 3. DEPTH — The Layered Movement

- Information in discoverable layers (Surface → Mechanism → Components → Internals → Core)
- Z-depth perspective for 3D card effects
- Progressive disclosure: overview first, details on interaction

> *AI Note*: This section outlines the layered movement approach for presenting information and applying Z-depth perspective.

### 4. FUNCTION — Purpose-Driven Design

- Every UI element maps to a SLATE operation
- Buttons replace prompts for common operations
- Visual feedback confirms every action
- No dead-end screens

> *AI Note*: Ensure every UI element maps to a SLATE operation, uses buttons for common actions, provides visual feedback, and avoids dead-end screens.

### 5. CRAFT — Beauty in Technical Precision

- The aesthetic emerges from functional perfection
- Copper/bronze tones reflect engineering materials
- Blueprint grid reflects engineering heritage
- Polish effects suggest machined surfaces

> *AI Note*: This section outlines the aesthetic guidelines for the Watchmaker Golden Ratio UI, emphasizing functional perfection and engineering heritage.

## The Golden Ratio System

<details>
<summary>AI Analysis</summary>

> **Requirements**: Overhaul guided operations for watchmaker golden ratio UI, Status is currently 'implementing'
> **Implementation Notes**: This section focuses on updating the user interface of a specific tool, requiring knowledge of both UI design and the underlying system.
> **Risks**: Incomplete or unclear specifications leading to delays, Compatibility issues with existing systems

</details>

### φ (Phi) = 1.6180339887...

Applied throughout the design:

```
┌─────────────────────────────────────────────────────────────────┐
│ GOLDEN RATIO PROPORTIONS                                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Typography Scale (φ-derived):                                  │
│  ├── Display:   34px  (21 × φ)                                  │
│  ├── Headline:  21px  (13 × φ)                                  │
│  ├── Title:     16px  (base × φ⁰·³)                             │
│  ├── Body:      13px  (8 × φ)                                   │
│  ├── Label:     11px                                             │
│  └── Caption:    8px  (base unit)                                │
│                                                                 │
│  Spacing Scale (Fibonacci/φ):                                   │
│  1, 2, 3, 5, 8, 13, 21, 34, 55, 89 pixels                      │
│                                                                 │
│  Layout Ratios:                                                 │
│  ├── Hero split: 61.8% / 38.2%                                  │
│  ├── Sidebar: 38.2% width (of available space)                  │
│  ├── Content margins: Fibonacci progression                     │
│  └── Card aspect: 1.618:1                                       │
│                                                                 │
│  Animation Timing (φ-based):                                    │
│  ├── Flash:    100ms  (φ⁻⁴ seconds)                             │
│  ├── Quick:    200ms  (φ⁻³)                                     │
│  ├── Normal:   350ms  (φ⁻²)                                     │
│  ├── Smooth:   550ms  (φ⁻¹)                                     │
│  └── Dramatic: 900ms  (φ⁰)                                     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

> *AI Note*: Apply Golden Ratio proportions consistently across typography, spacing, layout, and animation timing.

## Unified Color Palette (Token Unification)

All 4 systems (Extension, VS Code Theme, GitHub Pages, Schematic SDK) MUST use
these exact values:

| Token | Value | Usage |
|-------|-------|-------|
| `primary` | `#B87333` | Brand copper, active elements |
| `primary-light` | `#C9956B` | Hover states, highlights |
| `primary-dark` | `#8B5E2B` | Pressed states, borders |
| `accent` | `#D4A054` | Gold accent, control flow |
| `success` | `#22C55E` | Active/healthy (jewel green) |
| `warning` | `#D4A054` | Pending/caution (jewel amber) |
| `error` | `#C47070` | Fault/error (jewel red) |
| `info` | `#7EA8BE` | Data flow (trace blue) |
| `surface` | `#0a0a0a` | Root background |
| `surface-variant` | `#111111` | Container background |
| `text-primary` | `#F5F0EB` | Primary text (warm white) |
| `text-secondary` | `#A8A29E` | Secondary text (warm gray) |
| `text-tertiary` | `#78716C` | Muted text (dim) |
| `copper-trace` | `#B87333` | Signal traces (ISO 128) |
| `data-trace` | `#7EA8BE` | Data flow traces |
| `power-trace` | `#C47070` | Power traces |
| `control-trace` | `#D4A054` | Control traces |
| `ground-trace` | `#78716C` | Ground/inactive traces |
| `blueprint-bg` | `#0D1B2A` | Blueprint sections |

<details>
<summary>AI Analysis</summary>

> **Requirements**: All systems must use exact color values provided, Each token has a specific usage
> **Implementation Notes**: Implement a unified color palette across all systems with clear mapping of tokens to colors and usages.
> **Risks**: Inconsistency in color implementation across systems, Difficulty in maintaining consistency during updates or changes

</details>

## Guided Operations Paradigm

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement guided operations paradigm, Overhaul existing UI
> **Implementation Notes**: This section focuses on enhancing user experience through guided operations, requiring careful design and integration with the existing Watchmaker Golden Ratio UI.
> **Risks**: Compatibility issues with existing UI, User resistance to change

</details>

### Principle: Buttons > Prompts

The sidebar should function like a **mission control panel**:
- Every SLATE operation accessible via button/click
- Operations grouped into logical categories
- Visual feedback for running/completed operations
- Prompt input available but not required for common tasks

> *AI Note*: Sidebar should function as a mission control panel with all SLATE operations accessible via buttons and optional prompts.

### Operation Groups

| Group | Operations | Visual |
|-------|-----------|--------|
| **Health** | Status, Runtime, Systems Check | Status jewels |
| **Services** | Start/Stop, Dashboard, Ollama | Toggle switches |
| **AI** | Models, Inference, Training | GPU meter |
| **CI/CD** | Dispatch, Monitor, Cancel | Workflow ring |
| **Workflow** | Status, Cleanup, Enforce | Task bar |
| **Security** | Scan, Audit, PII Check | Shield indicator |
| **Agents** | Registry, Health, Autonomous | Agent cards |

> *AI Note*: This section outlines the organization of operations into distinct groups with corresponding visual indicators.

### Prompt Ingestion in Onboarding

New Step 8 in guided install:
```
8. PROMPT SETUP   → Configure @slate prompt preferences
   - Import custom system prompts
   - Set default @slate command mode
   - Configure guided vs. free-form preference
   - Link to AGENTS.md for agent routing
```

> *AI Note*: Add a new step to the guided install process for configuring @slate prompt preferences.

## Schematic Design Principles

<details>
<summary>AI Analysis</summary>

> **Requirements**: Follow Schematic Design Principles, Apply Golden Ratio UI principles
> **Implementation Notes**: Ensure consistency with existing design guidelines and maintain visual harmony.
> **Risks**: Inconsistency with existing design elements, Difficulty in achieving perfect golden ratio implementation

</details>

### Engineering Drawing Standards (from Spec 013)

- ISO 128 line types for connections
- IEC 60617 symbols for components
- ASME Y14.44 reference designators
- PCB silkscreen labeling conventions

> *AI Note*: This section outlines the engineering drawing standards to be used in the project.

### Watchmaker Craft Details

- Gear SVG for spinning/processing indicators
- Jewel dots for status (inspired by watch jewel bearings)
- Mainspring coil for load indicators
- Balance wheel oscillation for activity pulses
- Escapement tick-tock for rate limiting
- Crown/winder icon for configuration access

> *AI Note*: Design and implement UI elements inspired by watchmaking mechanisms for guided operations overhaul.

## Application Surfaces

| Surface | Changes |
|---------|---------|
| `slateUnifiedDashboardView.ts` | New guided ops panel, φ tokens, prompt step |
| `slate-dark-color-theme.json` | Exhaustive token coverage, schematic scopes |
| `schematic_sdk/theme.py` | Unified palette, φ proportions |
| `docs/pages/index.html` | Token alignment (already close) |
| `package.json` | Version bump to 4.0.0 |

<details>
<summary>AI Analysis</summary>

> **Requirements**: Update `slateUnifiedDashboardView.ts` with new guided ops panel, φ tokens, and prompt step, Update `slate-dark-color-theme.json` for exhaustive token coverage and schematic scopes, Update `schematic_sdk/theme.py` for unified palette and φ proportions
> **Implementation Notes**: This section involves updates across multiple files, requiring careful coordination and testing.
> **Risks**: Breaking changes due to version bump, Inconsistent token alignment across surfaces, Compatibility issues with existing themes and palettes

</details>

## Version

**Extension Version**: 4.0.0 (major overhaul)
**Theme Version**: 2.0.0

---

*This specification is a core SLATE ethos document. All visual systems must comply.*

<details>
<summary>AI Analysis</summary>

> **Requirements**: All visual systems must comply with this specification, Extension Version should be 4.0.0, Theme Version should be 2.0.0
> **Implementation Notes**: Ensure all visual systems adhere to the specified versions.
> **Risks**: Non-compliance by visual systems, Incompatibility issues due to version changes

</details>

---
*Source: [specs/014-watchmaker-golden-ratio-ui/spec.md](../../../specs/014-watchmaker-golden-ratio-ui/spec.md)*
