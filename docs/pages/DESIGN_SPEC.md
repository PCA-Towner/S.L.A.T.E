# S.L.A.T.E. Pages Design Specification — Stark Edition

> **Central Design Token**: The **Stark Hexagonal Copper Badge** is the origin of all design decisions.
> Every color, glow, border, surface, and icon derives from this badge.

---

## Core Identity

| Property | Value | Derived From |
|---|---|---|
| **Primary Mark** | Hexagonal copper badge with circuit traces | Central token |
| **Status Indicator** | Green dot (#22C55E) — top-right | Badge green LED |
| **Surface** | Dark gunmetal mesh (#0F0D0C) | Badge background |
| **Accent Metal** | Copper (#B85A3C) | Badge beveled edge |
| **Glow** | Warm amber (#E8A84C) | Badge inner glow |
| **Aesthetic** | Stark Industries / PCB engineering console | — |

---

## Color Palette (from badge)

### Copper Spectrum (Primary)
| Token | Hex | Use |
|---|---|---|
| `--sl-copper-dark` | `#8B4530` | Borders, deep shadows |
| `--sl-copper` | `#B85A3C` | Primary accent, borders, traces |
| `--sl-copper-light` | `#D4785A` | Hover highlights, active states |
| `--sl-copper-glow` | `#E8A84C` | Glow halos, text gradients, warm emphasis |

### Surfaces (from badge dark mesh)
| Token | Hex | Use |
|---|---|---|
| `--sl-bg` | `#0F0D0C` | Page background |
| `--sl-surface` | `#1A1816` | Card backgrounds, elevated panels |
| `--sl-surface-elevated` | `#221F1D` | Hover states, active cards |
| `--sl-surface-glass` | `rgba(34,31,29,0.45)` | Glassmorphism panels (16px blur) |

### Text (readable on dark mesh)
| Token | Hex | Use |
|---|---|---|
| `--sl-text` | `#E8E2DE` | Primary body text |
| `--sl-text-dim` | `#CAC4BF` | Secondary labels, descriptions |
| `--sl-text-muted` | `#4D4845` | Disabled, placeholder |

### Status (from badge green LED)
| Token | Hex | Use |
|---|---|---|
| `--sl-green` | `#22C55E` | Active, online, success |
| `--sl-red` | `#EF4444` | Error, locked, offline |

---

## Typography

| Element | Font | Weight | Style |
|---|---|---|---|
| Body text | Inter | 400 | — |
| Headings (H1–H3) | Inter | 700–900 | — |
| Section labels | JetBrains Mono | 700 | Uppercase, `0.2em` tracking |
| Code / data | JetBrains Mono | 400 | — |
| Hero title | Inter | 900 | `clamp(2rem, 5vw, 4rem)` |

---

## The Icon System

All icons are **Stark copper on dark** — consistent with the badge aesthetic. No emojis.

| Icon | File | Concepts |
|---|---|---|
| Connected Hexagons | `icon-agent-link.png` | Agents, orchestration, linking, brain, AI, memory |
| Monitor HUD | `icon-dashboard.png` | Dashboard, GPU, monitor, tools, terminal, specs |
| Shield + Padlock | `icon-security.png` | Security, privacy, shield, lock, reflection |
| Bar Chart + Circuits | `icon-analytics.png` | Analytics, metrics, perception, vision, testing |
| Hexagonal Chevrons | `icon-deploy.png` | Deploy, launch, browser, web, shipping |

### Icon CSS
```css
img.feature-icon {
    width: 48px;
    height: 48px;
    object-fit: contain;
    border-radius: 8px;
    filter: drop-shadow(0 0 8px rgba(184, 90, 60, 0.3));
}
.glass-card:hover img.feature-icon {
    filter: drop-shadow(0 0 16px rgba(184, 90, 60, 0.5));
    transform: scale(1.08);
}
```

> **RULE**: When new icons are generated, they must be immediately placed and used — never parked.
> **RULE**: All icons must follow Stark copper-on-dark aesthetic.

---

## Component Patterns

### Glass Cards
- Background: `--sl-surface-glass` + `backdrop-filter: blur(16px)`
- Border: `1px solid rgba(184, 90, 60, 0.12)` (copper trace)
- `::before` — top copper trace gradient line, `opacity: 0.4` → `1` on hover
- `::after` — top-right copper corner accent (40x40 circuit bracket)
- Hover: copper glow shadow + slight lift (`translateY(-2px)`)

### Section Headers
- `.section-label`: JetBrains Mono, uppercase, `--sl-copper`, flanking trace lines
- `.section-title`: Inter 800, `clamp(1.6rem, 3vw, 2.5rem)`
- `.section-sub`: `--sl-text-dim`, max-width 600px

### Buttons
- `.btn-primary`: Copper gradient fill, glow shadow, `brightness(1.15)` on hover
- `.btn-ghost`: Transparent with copper border, fills on hover

### Navigation
- Dark glass bar: `backdrop-filter: blur(20px)`, copper bottom border
- Logo: Stark badge at 28x28, `border-radius: 6px`
- Copper underline on active nav item

### Backgrounds
- `.bg-grid`: Layered PCB trace grid (24px primary + 96px subdivision) in copper tones
- `.bg-glow`: Centered radial gradient (copper, 600px radius)
- `.bg-glow-accent`: Top-left amber halo
- Aurora canvas particles over everything

---

## Layout Rules
- Max content width: `1100px`
- Section padding: `clamp(60px, 12vh, 120px)` vertical
- Feature grid: `auto-fit, minmax(240px, 1fr)` with `20px` gap
- Mobile-first responsive; nav collapses at `768px`

---

## File Locations

| Asset | Path |
|---|---|
| Central badge | `docs/pages/assets/slate-logo-stark.png` |
| Icons | `docs/pages/assets/icons/icon-*.png` |
| CSS tokens | `docs/pages/css/slate-v7.css` (`:root` block) |
| Nav + footer | `docs/pages/js/slate-components.js` |
| Animations | `docs/pages/js/slate-animations.js` |

---

*Modified: 2026-02-13T07:56:00-05:00 | Author: Gemini (Antigravity)*
*Other AIs: Follow this spec. Add date+time+marker comments to changes.*
