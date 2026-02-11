# Specification: Natural Theme System with Procedural Gradient
<!-- Auto-generated from specs/006-natural-theme-system/spec.md -->
<!-- Generated: 2026-02-11T06:14:55.718177+00:00 -->

| Property | Value |
|----------|-------|
| **Spec Id** | 006-natural-theme-system |
| **Status** | completed |
| **Created** | 2026-02-07 |
| **Completed** | 2026-02-07 |
| **Inspiration** | https://www.awwwards.com/ |
| **Primary Reference** | Awwwards (https://www.awwwards.com/) |

## Contents

- [Overview](#overview)
- [Design Inspiration Source](#design-inspiration-source)
- [Procedural Theme System](#procedural-theme-system)
  - [Theme Slider Concept](#theme-slider-concept)
  - [CSS Variable Interpolation](#css-variable-interpolation)
  - [Natural Color Palette](#natural-color-palette)
- [Component Architecture](#component-architecture)
  - [Linux-Style Modular Structure](#linux-style-modular-structure)
  - [Widget Categories](#widget-categories)
- [Hardware Control Interface](#hardware-control-interface)
  - [GPU Panel](#gpu-panel)
  - [Benchmark Display](#benchmark-display)
- [Docker Integration Panel](#docker-integration-panel)
- [Typography System](#typography-system)
- [Spacing System](#spacing-system)
- [Animation System](#animation-system)
- [Responsive Breakpoints](#responsive-breakpoints)
- [Implementation Files](#implementation-files)
  - [New Files](#new-files)
  - [Modified Files](#modified-files)
- [API Endpoints (New)](#api-endpoints-new)
- [Accessibility Requirements](#accessibility-requirements)
- [Files Modified](#files-modified)

---

## Overview

Complete UI overhaul of the SLATE dashboard implementing a modern natural theme system with:
- Procedural dark/light mode slider (0=dark, 1=light)
- Natural color palette with organic tones
- Hardware control interfaces with real-time benchmarks
- Docker and integration panels
- Linux-style modular component architecture

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement a modern natural theme system, Include procedural dark/light mode slider, Use natural color palette with organic tones
> **Implementation Notes**: Consider using CSS variables for theme customization, WebSocket for real-time benchmark updates.
> **Risks**: Compatibility issues across different browsers and platforms, Performance degradation with real-time benchmarks, Complexity in maintaining a modular component architecture

</details>

## Design Inspiration Source

**Primary Reference**: Awwwards (https://www.awwwards.com/)

Key design patterns extracted:
- CSS Grid-heavy approach with auto-fill/auto-fit
- Fluid typography using `clamp()` functions
- Glassmorphism with layered `rgba()` backgrounds
- Smooth `.3s` transitions for micro-interactions
- Modular CSS variables for white-label customization
- Container queries for component-level responsiveness

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement CSS Grid-heavy approach with auto-fill/auto-fit, Use fluid typography with `clamp()` functions, Apply glassmorphism with layered `rgba()` backgrounds
> **Implementation Notes**: Leverage modern CSS techniques and tools like CSS Grid, clamp(), rgba(), and container queries.
> **Risks**: Browser compatibility issues with newer CSS features, Performance impact of excessive use of transitions and animations, Complexity in maintaining modular CSS variables

</details>

## Procedural Theme System

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement a procedural theme system, Include natural themes with procedural gradients
> **Implementation Notes**: This section builds upon the existing Natural Theme System, adding procedural gradient generation.
> **Risks**: Complexity of procedural gradient algorithm might impact performance, User preference for simpler or static themes could lead to lower adoption

</details>

### Theme Slider Concept

```
0.0 ────────────────────── 0.5 ────────────────────── 1.0
DARK                      NEUTRAL                    LIGHT
#0a0f0a                   #4a524a                    #f5f7f5
```

The slider value (0-1) interpolates ALL theme colors procedurally:
- Background colors
- Text colors
- Border colors
- Shadow intensities
- Glassmorphism opacity

> *AI Note*: Implement a theme slider that procedurally interpolates all theme colors based on the slider value.

### CSS Variable Interpolation

```css
:root {
  --theme-value: 0.2; /* 0=dark, 1=light */

  /* Computed from theme-value */
  --bg-primary: color-mix(in oklch, #0a0f0a calc((1 - var(--theme-value)) * 100%), #f5f7f5);
  --text-primary: color-mix(in oklch, #f5f7f5 calc((1 - var(--theme-value)) * 100%), #1a1f1a);
}
```

> *AI Note*: This section defines CSS variables and calculates theme-related colors based on a theme value.

### Natural Color Palette

| Variable | Value | Usage |
|----------|-------|-------|
| `--status-success` | #22c55e | Success/Online |
| `--status-warning` | #eab308 | Warning/Caution |
| `--status-error` | #ef4444 | Error/Offline |
| `--status-info` | #3b82f6 | Information |

> *AI Note*: This section specifies a natural color palette for status indicators.

## Component Architecture

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define component architecture for the theme system, Implement procedural gradient generation
> **Implementation Notes**: Consider using a component-based approach, such as React components.
> **Risks**: Compatibility issues with different browsers and platforms, Performance overhead from complex gradient calculations

</details>

### Linux-Style Modular Structure

```
┌─────────────────────────────────────────────────────────────┐
│ HEADER (sticky)                                             │
│ ┌─────────┬─────────────────────────┬────────────────────┐  │
│ │ Logo    │ S.L.A.T.E.              │ Theme Slider [═══] │  │
│ └─────────┴─────────────────────────┴────────────────────┘  │
├─────────────────────────────────────────────────────────────┤
│ NAVIGATION (collapsible sidebar - Linux file manager style) │
│ ┌───────────┐ ┌──────────────────────────────────────────┐  │
│ │ Dashboard │ │                                          │  │
│ │ Hardware  │ │  MAIN CONTENT AREA                       │  │
│ │ Docker    │ │  (modular widget grid)                   │  │
│ │ Workflows │ │                                          │  │
│ │ Tasks     │ │                                          │  │
│ │ GitHub    │ │                                          │  │
│ │ AI        │ │                                          │  │
│ │ Settings  │ │                                          │  │
│ └───────────┘ └──────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

> *AI Note*: This section specifies the layout structure of the application, following a Linux-style modular design.

### Widget Categories

- Theme configuration
- Integration toggles
- API key management
- System preferences

> *AI Note*: This section outlines the necessary features for widget categorization.

## Hardware Control Interface

<details>
<summary>AI Analysis</summary>

> **Requirements**: Design a hardware control interface, Integrate with natural theme system and procedural gradient
> **Implementation Notes**: This section requires knowledge of hardware interfacing and integration with existing software systems.
> **Risks**: Compatibility issues with existing hardware, Integration challenges with the natural theme system

</details>

### GPU Panel

```
┌─────────────────────────────────────────────┐
│ GPU 0: RTX 5070 Ti                    [72°C]│
│ ▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░  65% GPU  │
│ ▓▓▓▓▓▓▓▓░░░░░░░░░░░░  42% VRAM │
│ Memory: 6.8 / 16 GB                         │
├─────────────────────────────────────────────┤
│ GPU 1: RTX 5070 Ti                    [68°C]│
│ ▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░  52% GPU  │
│ ▓▓▓▓▓▓░░░░░░░░░░░░░░  35% VRAM │
│ Memory: 5.2 / 16 GB                         │
├─────────────────────────────────────────────┤
│ [Run Benchmark] [Balance Load] [Cool Down]  │
└─────────────────────────────────────────────┘
```

> *AI Note*: This section displays GPU hardware info and provides user interactions for managing GPU usage.

### Benchmark Display

```
┌─────────────────────────────────────────────┐
│ BENCHMARK RESULTS                           │
│ ─────────────────────────────────────────── │
│ Inference Speed: 45.2 tokens/sec            │
│ Memory Bandwidth: 448 GB/s                  │
│ FP16 Performance: 28.3 TFLOPS               │
│ Power Efficiency: 0.85 tok/W                │
│ ─────────────────────────────────────────── │
│ Last Run: 2026-02-07 10:30:00               │
│ [View History] [Export Report]              │
└─────────────────────────────────────────────┘
```

> *AI Note*: Display benchmark results with relevant metrics and controls.

## Docker Integration Panel

```
┌─────────────────────────────────────────────┐
│ CONTAINERS                                  │
├─────────────────────────────────────────────┤
│ ● slate-dashboard     Running    8080:8080  │
│ ● ollama              Running   11434:11434 │
│ ○ chromadb            Stopped    8000:8000  │
│ ● foundry-local       Running    5272:5272  │
├─────────────────────────────────────────────┤
│ COMPOSE PROJECTS                            │
├─────────────────────────────────────────────┤
│ 📁 slate-stack        3/4 containers        │
│ 📁 ai-services        2/2 containers        │
├─────────────────────────────────────────────┤
│ [Start All] [Stop All] [Prune] [Compose Up] │
└─────────────────────────────────────────────┘
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Display running containers and their status, Show exposed ports for each container, List Compose projects with the number of containers
> **Implementation Notes**: Use Docker SDK or API to fetch container and project information.
> **Risks**: Docker daemon might not be running or accessible, Inaccurate or outdated container/project data due to asynchronous updates

</details>

## Typography System

Using fluid scaling with `clamp()`:

```css
:root {
  /* Fluid Typography Scale */
  --font-xs: clamp(0.625rem, 0.5rem + 0.5vw, 0.75rem);
  --font-sm: clamp(0.75rem, 0.625rem + 0.5vw, 0.875rem);
  --font-base: clamp(0.875rem, 0.75rem + 0.5vw, 1rem);
  --font-lg: clamp(1rem, 0.875rem + 0.5vw, 1.125rem);
  --font-xl: clamp(1.125rem, 1rem + 0.5vw, 1.25rem);
  --font-2xl: clamp(1.25rem, 1rem + 1vw, 1.5rem);
  --font-3xl: clamp(1.5rem, 1.25rem + 1vw, 2rem);
  --font-display: clamp(2rem, 1.5rem + 2vw, 3rem);

  /* Font Families */
  --font-mono: 'Consolas', 'Monaco', 'Courier New', monospace;
  --font-sans: 'Segoe UI', 'Inter', system-ui, sans-serif;
}
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement fluid scaling using `clamp()` for typography, Define font sizes from `--font-xs` to `--font-display`, Set default font families for monospace and sans-serif
> **Implementation Notes**: Use CSS custom properties (variables) to define font sizes and families.
> **Risks**: Browser compatibility issues with `clamp()`, Potential performance impact due to frequent recalculation of font sizes on resize

</details>

## Spacing System

```css
:root {
  --space-xs: 0.25rem;   /* 4px */
  --space-sm: 0.5rem;    /* 8px */
  --space-md: 1rem;      /* 16px */
  --space-lg: 1.5rem;    /* 24px */
  --space-xl: 2rem;      /* 32px */
  --space-2xl: 3rem;     /* 48px */
  --gutter: 1.5rem;      /* Grid gutter */
}
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define space sizes for xs, sm, md, lg, xl, and 2xl, Set grid gutter size
> **Implementation Notes**: Using CSS custom properties (variables) to define spacing system.

</details>

## Animation System

```css
:root {
  --transition-fast: 0.15s ease;
  --transition-base: 0.25s ease;
  --transition-slow: 0.4s ease;
  --transition-spring: 0.5s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@media (prefers-reduced-motion: reduce) {
  :root {
    --transition-fast: 0s;
    --transition-base: 0s;
    --transition-slow: 0s;
    --transition-spring: 0s;
  }
}
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define CSS variables for different transition speeds and easing functions, Implement media query to reduce motion for users who prefer reduced motion
> **Implementation Notes**: Use CSS custom properties (variables) and media queries for dynamic styling.

</details>

## Responsive Breakpoints

```css
/* Mobile first */
--bp-sm: 640px;   /* Small tablets */
--bp-md: 768px;   /* Tablets */
--bp-lg: 1024px;  /* Laptops */
--bp-xl: 1280px;  /* Desktops */
--bp-2xl: 1536px; /* Large screens */
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define responsive breakpoints for mobile-first design, Include breakpoints for small tablets, tablets, laptops, desktops, and large screens
> **Implementation Notes**: Use CSS custom properties (variables) to define breakpoints.

</details>

## Implementation Files

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement natural theme system, Implement procedural gradient
> **Implementation Notes**: Consider using CSS variables for themes and SVG filters for gradients.
> **Risks**: Compatibility issues with older browsers, Performance impact due to complex gradients

</details>

### New Files

- `src/frontend/theme.js` - Theme slider logic
- `src/frontend/components/` - Modular components
- `src/frontend/styles/variables.css` - CSS variables
- `docs/specs/design-inspiration.json` - Dependency tracking

> *AI Note*: This section outlines new files required for implementing the Natural Theme System with Procedural Gradient.

### Modified Files

- `agents/slate_dashboard_server.py` - Complete HTML/CSS/JS overhaul
- `.slate_identity/theme.css` - Updated with procedural system

> *AI Note*: This section details two modified files: agents/slate_dashboard_server.py and .slate_identity/theme.css.

## API Endpoints (New)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/theme` | GET/POST | Get/Set theme value |
| `/api/docker/containers` | GET | List Docker containers |
| `/api/docker/images` | GET | List Docker images |
| `/api/docker/compose` | GET | List compose projects |
| `/api/docker/action` | POST | Container actions |
| `/api/benchmark/run` | POST | Run GPU benchmark |
| `/api/benchmark/history` | GET | Benchmark history |

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement API endpoints for theme management, Create endpoints to list Docker containers, images and compose projects, Implement endpoint for container actions
> **Implementation Notes**: Ensure proper authentication and authorization for API endpoints. Consider rate limiting and caching mechanisms.
> **Risks**: Inconsistent data formats between Docker APIs and our application, Performance issues with GPU benchmarking endpoint, Security vulnerabilities in API endpoints

</details>

## Accessibility Requirements

- WCAG AAA compliance (16:1 contrast minimum in dark mode)
- Full keyboard navigation
- Screen reader support with ARIA labels
- Respect `prefers-reduced-motion`
- Respect `prefers-color-scheme` as default

<details>
<summary>AI Analysis</summary>

> **Requirements**: WCAG AAA compliance (16:1 contrast minimum in dark mode), Full keyboard navigation, Screen reader support with ARIA labels
> **Implementation Notes**: Ensure color contrast meets WCAG AAA standards, implement full keyboard navigation and screen reader compatibility using ARIA roles and properties.
> **Risks**: Meeting WCAG AAA compliance may require extensive testing and adjustments, Implementing full keyboard navigation might impact existing UI interactions

</details>

## Files Modified

1. `agents/slate_dashboard_server.py` - Main dashboard overhaul
2. `.slate_identity/theme.css` - Theme system
3. `docs/specs/design-inspiration.json` - Awwwards dependency
4. New API endpoints for Docker/benchmark control

<details>
<summary>AI Analysis</summary>

> **Requirements**: Update `agents/slate_dashboard_server.py`, Modify `.slate_identity/theme.css`, Update `docs/specs/design-inspiration.json`
> **Implementation Notes**: New API endpoints need to be created and integrated with Docker/benchmark control.
> **Risks**: Incompatibility issues due to theme system changes, Potential downtime during dashboard overhaul, Dependency on external design inspiration data

</details>

---
*Source: [specs/006-natural-theme-system/spec.md](../../../specs/006-natural-theme-system/spec.md)*
