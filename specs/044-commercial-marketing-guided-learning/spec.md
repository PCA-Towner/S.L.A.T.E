# Spec 044: Commercial Marketing & Guided Learning — Full Design Spec
# Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Initial creation
# NOTE: All AIs modifying this file must add a dated comment.

- **Spec ID**: 044-commercial-marketing-guided-learning
- **Status**: In Progress
- **Created**: 2026-02-11
- **Author**: Gemini (Antigravity)
- **Depends On**: 007-slate-design-system, 022-slate-brand-identity, 032-landing-page-marketing, 017-claude-agent-sdk

## Overview

This specification defines SLATE's commercial-grade landing experience: a Phaser-rendered marketing page that serves triple duty as:

1. **Marketing landing page** — Converts visitors to users via neuroscience-based persuasion flow
2. **Onboarding installer** — Guides users through SLATE setup via gamified learning
3. **SDK control surface** — Integrates Claude Code, GitHub Copilot, and Antigravity SDKs

The design uses **100% translucent glassmorphism** for all cards and UI elements, with SLATE's full design token palette for accents, borders, and effects.

## Market Research

### Target Market
- **Primary**: AI-assisted developers (JavaScript/TypeScript/Python) who use 2+ AI tools
- **Secondary**: DevOps engineers managing AI agent infrastructure
- **Tertiary**: Open source enthusiasts interested in AI orchestration

### Competitive Landscape

| Competitor | Approach | Weakness SLATE exploits |
|---|---|---|
| Continue.dev | IDE extension, cloud-first | Not private, limited agent orchestration |
| Cursor | Full IDE replacement | Lock-in, no multi-agent support |
| Cody (Sourcegraph) | Enterprise cloud | Expensive, no local inference |
| Aider | CLI tool | No UI, single-agent |
| **SLATE** | **Multi-agent orchestrator, local hardware, free** | **None — unique positioning** |

### Positioning Statement
> For AI-assisted developers who use multiple coding agents, SLATE is the free, local orchestration layer that unifies Claude Code, GitHub Copilot, and Antigravity on your hardware — unlike cloud-based alternatives that lock you in, charge per token, and send your code to third parties.

### Key Differentiators
1. **Multi-agent**: Only system that orchestrates Claude + Copilot + Antigravity simultaneously
2. **Local-first**: All inference on user's GPU — zero cloud costs
3. **Privacy**: Code never leaves the machine
4. **Open source**: MIT license, community-driven
5. **Free**: No subscriptions, no token limits (beyond free API tiers)

## Design System

### Glassmorphism Rules (LOCKED)

All cards, panels, and UI elements MUST follow:

| Property | Value | Notes |
|---|---|---|
| Background | `rgba(255,255,255,0.03)` | 3% white — near-invisible |
| Background (hover) | `rgba(255,255,255,0.06)` | Doubles on hover |
| Border | `rgba(255,255,255,0.08)` | Subtle white outline |
| Border (hover) | `rgba(accent,0.4)` | Accent color on hover |
| Top glow | `rgba(255,255,255,0.06)` | 2px inner shine at top edge |
| Radius | 12px (cards), 16px (panels) | Consistent rounding |
| Scale animation | 1.02x on hover | Spring easing |

### Color Palette Usage (ALL tokens active)

| Token | Hex | Usage |
|---|---|---|
| Copper Primary | `#B85A3C` | Headlines, primary CTA border, nav indicator |
| Blueprint Accent | `#98C1D9` | Subheadlines, data flow particles |
| Watchmaker Gold | `#DAA520` | Feature accent, star count |
| Watchmaker Brass | `#C9A959` | Progress bar, orchestrator label |
| Jewel Emerald | `#50C878` | Success states, "Results" node |
| Jewel Ruby | `#E0115F` | "Ship Faster" feature accent |
| Jewel Sapphire | `#0F52BA` | "See Everything" feature accent |
| Stone Anthracite | `#2A2D2F` | Deep shadow base |
| Stone Stratification | `#5A5E62` | Progress bar background |
| Watchmaker Steel | `#71797E` | Secondary text |

### Typography

| Element | Font | Size | Color |
|---|---|---|---|
| Section label | Inter | 11px, letter-spacing 6 | `#B87333` copper |
| Heading | Inter Bold | 32px | `#E8E2DE` |
| Body | Inter | 14px | `#9CA3AF` |
| Monospace | Cascadia Code | 11-12px | `#6B7280` |
| Nav labels | Courier New | 8px, letter-spacing 1 | `#4B5563` |

## Guided Learning Flow

### Neuroscience-Based Attention Sequence

The landing page follows a 4-stage cognitive engagement model:

```
STAGE 1: CAPTURE (0-8 seconds)
├── Animated starburst logo (visual cortex)
├── Typed title: "S.L.A.T.E."
├── Value proposition headline
└── Ambient multi-colored particle field

STAGE 2: UNDERSTAND (8-20 seconds)
├── "WHAT IT DOES" — 5 feature glass cards (Miller's Law: 7±2 items)
├── SDK architecture cards (Copilot / Claude / Antigravity)
├── Orchestrator connection visualization
└── Tagline: "All three SDKs. One unified system. Zero cloud costs."

STAGE 3: BELIEVE (20-40 seconds)
├── "HOW IT WORKS" — animated flow diagram
│   └── Code → SLATE → [Claude | Copilot | Antigravity] → Results
├── Flowing data particles along connection paths
├── Pulsing node rings with agent colors
└── 4-step explanation: Write → Route → Execute → Merge

STAGE 4: ACT (40-60 seconds)
├── "BUILT IN THE OPEN" — social proof
├── Live GitHub stats (stars, forks, watchers, issues)
├── Animated spec progress bar (28/43 complete)
├── Peak-End CTA: "Start with a blank slate."
└── Star/Fork glass buttons
```

### Miller's Law Compliance
- Feature cards: exactly 5 (within 7±2 window)
- SDK cards: exactly 3
- Flow steps: exactly 4
- Stats: exactly 4

### Cognitive Load Management
- One concept per scene
- Progressive disclosure (reveal on scroll/time)
- Consistent anchoring (section labels at top)
- Staggered animations (120ms between cards)

## SDK Integration Architecture

### Claude Code SDK (Spec 017)
- **MCP Tools**: `slate_ai`, `slate_gpu`, `slate_orchestrator`, `slate_k8s`
- **ActionGuard Hooks**: Pre/post tool use validation, credential detection
- **Subagents**: Code, deploy, test-runner, docs-generator
- **Session Management**: Fork, restore, compact

### GitHub Copilot SDK
- **Chat Extensions**: Custom slash commands for SLATE operations
- **Agent Mode**: Task routing to SLATE orchestrator
- **Workspace Context**: Shared file system + FORGE.md sync

### Antigravity SDK (Gemini)
- **Browser Agent**: UI testing, visual verification
- **Terminal Agent**: Build/deploy automation
- **Task Boundary**: Progress tracking, artifact management
- **Image Generation**: Asset creation for UI

## Page Architecture

### Scene Registry

| Scene | Purpose | Spec Section |
|---|---|---|
| `HeroScene` | Commercial landing hero | §Capture |
| `FeaturesScene` | Feature showcase + SDK cards | §Understand |
| `HowItWorksScene` | Animated data flow diagram | §Believe |
| `SocialProofScene` | GitHub stats + progress + CTA | §Act |
| `NavBarScene` | Commercial navigation (9 items) | §Navigation |

### Navigation Flow

```
⌂ Home → ✦ Features → ⚙ How → ◉ Community → ◫ Dashboard → ◧ GPU → ◨ Workflow → ⬡ Agents → 📖 Learn
```

## Files Created/Modified

| File | Action | Description |
|---|---|---|
| `src/config.ts` | Modified | 80+ design tokens, SDK_CONFIG, COMMERCIAL_CONFIG, GLASS, MOTION |
| `src/ui/GlassCardFactory.ts` | New | Reusable translucent card factory with hover, animation, accent |
| `src/scenes/HeroScene.ts` | Modified | Commercial hero: starburst, PAS copy, glass CTAs, SDK badges, particles |
| `src/scenes/FeaturesScene.ts` | New | 5 feature cards + 3 SDK architecture cards |
| `src/scenes/HowItWorksScene.ts` | New | Animated data flow: Code → SLATE → Agents → Results |
| `src/scenes/SocialProofScene.ts` | New | Live GitHub stats, progress bar, Peak-End CTA |
| `src/scenes/NavBarScene.ts` | Modified | 9-item commercial navigation |
| `src/main.ts` | Modified | New scene registrations |

## Success Criteria

1. ✅ All cards/UI 100% translucent (glassmorphism)
2. ✅ All design token colors used as highlights
3. ✅ SDK integration badges for Claude / Copilot / Antigravity
4. ✅ 4-stage neuroscience attention flow
5. ✅ Miller's Law compliant (5 features, 3 SDKs, 4 steps, 4 stats)
6. ✅ Live GitHub API integration for social proof
7. ✅ Animated data flow visualization
8. ✅ Zero TypeScript build errors
9. ⬜ Market research section with competitive analysis
10. ⬜ Browser visual verification

## Security Compliance (Spec 038)

All pages follow the brochure security rules:
- No port numbers exposed
- No specific GPU model names
- No API endpoint paths
- Generic service labels used
