# Spec 022: SLATE Brand Identity System
<!-- Auto-generated from specs/022-slate-brand-identity/spec.md -->
<!-- Generated: 2026-02-11T06:59:42.943827+00:00 -->

## Contents

- [Overview](#overview)
- [Brand Architecture](#brand-architecture)
  - [Brand Essence](#brand-essence)
  - [Visual Identity](#visual-identity)
  - [Brand Touchpoints](#brand-touchpoints)
  - [GitHub Pages Structure (v6.0)](#github-pages-structure-v60)
  - [AI Agent Colors](#ai-agent-colors)
  - [Token System Integration](#token-system-integration)
  - [Design Token Distribution](#design-token-distribution)
- [Implementation Requirements](#implementation-requirements)
- [Success Criteria](#success-criteria)

---

## Overview

Define the complete SLATE brand identity system that unifies all visual, verbal, and interactive touchpoints across the SLATE ecosystem: dashboard, GitHub Pages, wiki, VS Code extensions, documentation, and 3D avatar representation.

<details>
<summary>AI Analysis</summary>

> **Requirements**: Unify visual identity across all touchpoints, Include verbal and interactive elements, Cover dashboard, GitHub Pages, wiki, VS Code extensions, documentation, and 3D avatar representation
> **Implementation Notes**: This will involve creating a comprehensive style guide that covers colors, typography, imagery, and other visual elements. It should also include guidelines for verbal communication and interactive de
> **Risks**: Ensuring consistency across multiple platforms and touchpoints, Managing updates and changes to the identity system, Potential resistance to change from stakeholders

</details>

## Brand Architecture

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define brand architecture, Align with SLATE Brand Identity System
> **Implementation Notes**: Review existing branding guidelines and ensure consistency across platforms.
> **Risks**: Inconsistencies in branding, Delay if branding system not finalized

</details>

### Brand Essence

```
SLATE = Synchronized Living Architecture for Transformation and Evolution
```

| Attribute | Value |
|-----------|-------|
| **Personality** | Precise, evolving, watchmaker-crafted, transparent |
| **Voice** | Technical yet approachable, systems-thinking, progress-oriented |
| **Aesthetic** | Watchmaker + Blueprint + Living System |
| **Philosophy** | "Systems evolve with progress" — beauty from function |

> *AI Note*: This section outlines the brand essence for SLATE, including personality attributes, voice characteristics, aesthetic elements, and philosophy.

### Visual Identity

| Icon Type | Style | Usage |
|-----------|-------|-------|
| **Gear** | Rotating when active | Processing indicators |
| **Jewel** | Color-coded gem | Status indicators |
| **Circuit** | Blueprint line art | System connections |
| **Flow** | Animated dash-array | Data paths |

> *AI Note*: This section specifies the design and usage of four distinct icon types for various functional purposes.

### Brand Touchpoints

| Surface | Brand Expression |
|---------|-----------------|
| **GitHub Profile** | Logo, description, topics, social preview |
| **GitHub Pages** | AI agent integration messaging, unified design system |
| **GitHub Wiki** | Branded sidebar, headers, navigation |
| **GitHub Projects** | Branded column headers, labels |
| **Dashboard** | Full watchmaker theme + schematic background |
| **VS Code** | SLATE Dark theme + schematic background |
| **Documentation** | Wordmark header + design tokens |
| **CLI Output** | Branded ASCII art + color codes |
| **3D Avatar** | TRELLIS.2 generated interactive representation |

> *AI Note*: This section outlines the brand expression requirements for various touchpoints, including GitHub profile, pages, projects, documentation, CLI output, and a 3D avatar.

### GitHub Pages Structure (v6.0)

The pages are organized to communicate SLATE's core value: AI agent orchestration.

| Page | Purpose | Key Messaging |
|------|---------|---------------|
| **index.html** | Landing page | AI agent integration (Claude Code, Copilot, Antigravity) |
| **how-it-works.html** | Deep dive | Architecture, agent roles, local AI infrastructure |
| **status.html** | System status | Live metrics, GPU, services |
| **brand.html** | Design system | Tokens, colors, typography |
| **tech-tree.html** | Progress | Feature completion, roadmap |
| **avatar.html** | 3D avatar | TRELLIS.2 integration |
| **components.html** | UI library | Reusable components |

> *AI Note*: This section outlines the structure and purpose of each page on SLATE's GitHub Pages.

### AI Agent Colors

Each integrated AI agent has a designated brand color:

```css
--agent-claude: #D4A27A;      /* Claude Code (Anthropic) */
--agent-copilot: #6CC644;     /* GitHub Copilot */
--agent-antigravity: #4285F4; /* Antigravity (Google/Gemini) */
--agent-ollama: #1E88E5;      /* Ollama (local) */
--agent-foundry: #7B1FA2;     /* Foundry Local */
```

> *AI Note*: Define brand colors for integrated AI agents using CSS custom properties.

### Token System Integration

The brand identity connects to the SLATE Token System for:
- Service identity verification (branded token prefixes: `slsvc_`, `slagt_`, etc.)
- Plugin authentication with brand-consistent naming
- API access with rate-limited brand endpoints

> *AI Note*: This section outlines the integration requirements with the SLATE Token System for brand identity verification, plugin authentication, and API access.

### Design Token Distribution

Design tokens are distributed to all surfaces:

```
design-tokens.json (source of truth)
    |
    +-- design-tokens.css     (web surfaces)
    +-- design_tokens.py      (Python generation)
    +-- theme.css              (.slate_identity)
    +-- theme-locked.css       (.slate_identity)
    +-- VS Code theme          (plugins/slate-copilot)
    +-- GitHub Pages            (docs/pages/)
    +-- Wiki templates          (docs/wiki/)
```

> *AI Note*: Design tokens are distributed to all surfaces with design-tokens.json as the source of truth.

## Implementation Requirements

1. **Brand Guidelines Document** — Complete visual style guide
2. **Token Distribution Pipeline** — Auto-update all surfaces when tokens change
3. **Social Preview Generator** — Programmatic GitHub social preview images
4. **Wiki Branding** — Styled sidebar, headers, and page templates
5. **CLI Branding** — ANSI-colored output matching brand palette
6. **3D Avatar Pipeline** — TRELLIS.2 integration for 3D brand representation

<details>
<summary>AI Analysis</summary>

> **Requirements**: Create a complete visual style guide, Auto-update all surfaces when tokens change, Generate programmatic GitHub social preview images
> **Implementation Notes**: Design system approach recommended for consistency.
> **Risks**: Inconsistency in branding across platforms, Compatibility issues with external tools (TRELLIS.2), Potential performance impact due to auto-updates

</details>

## Success Criteria

- All GitHub surfaces use consistent branding
- Design tokens propagate to all surfaces automatically
- Wiki pages follow brand template
- VS Code theme matches dashboard theme
- 3D avatar renders correctly in web viewers
- Brand guidelines document complete and versioned

<details>
<summary>AI Analysis</summary>

> **Requirements**: Consistent branding across all GitHub surfaces, Automatic propagation of design tokens to all surfaces, Wiki pages adhere to brand template
> **Implementation Notes**: This section requires coordination with UI/UX designers, developers, and documentation teams. It may involve updates to CSS stylesheets, GitHub's wiki templates, VS Code themes, and the creation/maint
> **Risks**: Inconsistencies in branding implementation across different surfaces, Difficulties in maintaining design tokens synchronization, Delays in updating Wiki pages or VS Code theme due to dependencies on other teams' work

</details>

---
*Source: [specs/022-slate-brand-identity/spec.md](../../../specs/022-slate-brand-identity/spec.md)*
