# Spec 022: SLATE Brand Identity System
<!-- Auto-generated from specs/022-slate-brand-identity/spec.md -->
<!-- Generated: 2026-02-10T06:46:03.404970+00:00 -->

## Contents

- [Overview](#overview)
- [Brand Architecture](#brand-architecture)
  - [Brand Essence](#brand-essence)
  - [Visual Identity](#visual-identity)
  - [Brand Touchpoints](#brand-touchpoints)
  - [Token System Integration](#token-system-integration)
  - [Design Token Distribution](#design-token-distribution)
- [Implementation Requirements](#implementation-requirements)
- [Success Criteria](#success-criteria)

---

## Overview

Define the complete SLATE brand identity system that unifies all visual, verbal, and interactive touchpoints across the SLATE ecosystem: dashboard, GitHub Pages, wiki, VS Code extensions, documentation, and 3D avatar representation.

## Brand Architecture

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

### Visual Identity

| Icon Type | Style | Usage |
|-----------|-------|-------|
| **Gear** | Rotating when active | Processing indicators |
| **Jewel** | Color-coded gem | Status indicators |
| **Circuit** | Blueprint line art | System connections |
| **Flow** | Animated dash-array | Data paths |

### Brand Touchpoints

| Surface | Brand Expression |
|---------|-----------------|
| **GitHub Profile** | Logo, description, topics, social preview |
| **GitHub Pages** | Full brand with glassmorphism theme |
| **GitHub Wiki** | Branded sidebar, headers, navigation |
| **GitHub Projects** | Branded column headers, labels |
| **Dashboard** | Full watchmaker theme + schematic background |
| **VS Code** | SLATE Dark theme + schematic background |
| **Documentation** | Wordmark header + design tokens |
| **CLI Output** | Branded ASCII art + color codes |
| **3D Avatar** | TRELLIS.2 generated interactive representation |

### Token System Integration

The brand identity connects to the SLATE Token System for:
- Service identity verification (branded token prefixes: `slsvc_`, `slagt_`, etc.)
- Plugin authentication with brand-consistent naming
- API access with rate-limited brand endpoints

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

## Implementation Requirements

1. **Brand Guidelines Document** — Complete visual style guide
2. **Token Distribution Pipeline** — Auto-update all surfaces when tokens change
3. **Social Preview Generator** — Programmatic GitHub social preview images
4. **Wiki Branding** — Styled sidebar, headers, and page templates
5. **CLI Branding** — ANSI-colored output matching brand palette
6. **3D Avatar Pipeline** — TRELLIS.2 integration for 3D brand representation

## Success Criteria

- All GitHub surfaces use consistent branding
- Design tokens propagate to all surfaces automatically
- Wiki pages follow brand template
- VS Code theme matches dashboard theme
- 3D avatar renders correctly in web viewers
- Brand guidelines document complete and versioned

---
*Source: [specs/022-slate-brand-identity/spec.md](../../../specs/022-slate-brand-identity/spec.md)*
