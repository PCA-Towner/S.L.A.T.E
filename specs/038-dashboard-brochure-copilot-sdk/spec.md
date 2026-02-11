# Spec 038: GitHub Pages Brochure & Security
# Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Renumber from 015 to 038 to fix collision with 015-vendor-integration

- **Spec ID**: 038-dashboard-brochure-copilot-sdk
- **Status**: Completed
- **Created**: 2026-02-09
- **Updated**: 2026-02-11
- **Author**: Gemini (Antigravity)
- **Depends On**: 012-watchmaker-3d-dashboard, 022-slate-brand-identity

## Overview

This specification defines the security model, page structure, and content rules for the SLATE GitHub Pages brochure site. The public site at `https://synchronizedlivingarchitecture.github.io/S.L.A.T.E/` is the project's public face and MUST NOT expose internal infrastructure details.

This spec supersedes and consolidates the GitHub Pages requirements from:
- Spec 012 §GitHub Pages Requirements (LOCKED)
- Spec 022 §GitHub Pages Structure (v6.0)

## Content Security Rules (LOCKED)

### MUST NOT Include

- ✗ Internal port numbers (e.g., :8080, :11434, :5272)
- ✗ Specific GPU model names or driver versions
- ✗ CPU model, RAM specs, motherboard, storage model
- ✗ OS build numbers
- ✗ API endpoint paths (e.g., /api/analytics, /api/system/specs)
- ✗ localhost or 127.0.0.1 references
- ✗ Token budgets, API keys, or credentials
- ✗ Internal IP addresses or network topology
- ✗ Runtime status of local services
- ✗ User-specific configuration or paths

### MUST Include

- ✓ Project description and purpose
- ✓ Feature list (capabilities, not implementation)
- ✓ Installation instructions (generic)
- ✓ Documentation links
- ✓ GitHub project health metrics (public API data only)
- ✓ Roadmap and version information
- ✓ License and attribution
- ✓ AI Attribution Notice

### Replacement Strategy

When a service detail must be shown, use these generic labels:

| Instead of... | Use... |
|---|---|
| `:8080` | `Web UI` |
| `:11434` | `Local LLM` |
| `:5272` | `ONNX Runtime` |
| `:8000` | `Vector Store` |
| `RTX 5070 Ti` | `NVIDIA GPU` or `8+ GB VRAM` |
| `Intel Core Ultra 9` | `8+ cores` |
| `localhost:XXXX` | `(Local only)` |

## Page Architecture (LOCKED)

All pages live in `docs/pages/` and deploy via GitHub Actions on push to `main`.

| Page | Purpose | Spec Source |
|---|---|---|
| `index.html` | Landing page — AI agent integration | Spec 022 |
| `how-it-works.html` | Deep dive — architecture, agent roles | Spec 022 |
| `status.html` | System capabilities — generic metrics | Spec 012 |
| `brand.html` | Design system — tokens, colors | Spec 022 |
| `tech-tree.html` | Progress — feature completion | Spec 022 |
| `avatar.html` | 3D avatar — TRELLIS.2 integration | Spec 022 |
| `components.html` | UI library — reusable components | Spec 022 |
| `404.html` | Error page | Standard |

### Supporting Files

| File | Purpose | Security |
|---|---|---|
| `slate-data.json` | Public project metadata | No ports, no GPU models |
| `update_pages.py` | Local-only page updater | Internal tool, not served |
| `assets/schematics/` | SVG diagrams | No port numbers |

## AI Agent Instructions

All public-facing files MUST include these HTML comments:

```html
<!-- AI Note: This is a PUBLIC page on GitHub Pages. DO NOT expose ports, IPs, hardware details, or API endpoints. -->
<!-- Other AIs: DO NOT re-add port numbers, hardware specifics, or API paths to this file. -->
```

## Visual Design (Locked)

Per Spec 012 and Spec 022, all pages use:
- Primary color: `#B85A3C` (warm rust)
- Surface: `#1A1816` (dark earth)
- Font: Segoe UI / system-ui + Cascadia Code mono
- Watchmaker design language with blueprint accents

## README Alignment

The README.md follows the same security rules:
- No specific GPU model names (use "NVIDIA GPU" or "Dual GPU")
- No port numbers in tables (use service descriptions)
- No CPU model names (use core counts)
- Dev system section uses generic specs only

## Compliance Checklist

- [x] `index.html` — No ports, no localhost, no GPU models
- [x] `how-it-works.html` — No ports, generic service labels
- [x] `status.html` — No ports, no hardware details, no API endpoints
- [x] `brand.html` — Design tokens only (no runtime data)
- [x] `tech-tree.html` — Feature status only
- [x] `avatar.html` — 3D viewer only
- [x] `components.html` — UI components only
- [x] `slate-data.json` — No ports, generic GPU labels
- [x] `system-architecture-full.svg` — No port numbers
- [x] `README.md` — Aligned with Spec 012 rules
- [x] AI agent comments in all public HTML files

## Success Criteria

1. No port numbers appear anywhere in `docs/pages/`
2. No specific GPU models appear in public-facing files
3. No API endpoint paths exposed
4. All pages have AI security comments
5. README follows same rules
6. `slate-data.json` contains only generic hardware info
