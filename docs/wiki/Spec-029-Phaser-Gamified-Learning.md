# Spec 029: Phaser Gamified Learning & Interactive Onboarding
<!-- Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: Initial wiki page -->
<!-- NOTE: All AIs modifying this file must add a dated comment. -->

| Field | Value |
|-------|-------|
| **Spec ID** | 029-phaser-gamified-learning |
| **Status** | In Progress |
| **Created** | 2026-02-11 |
| **Author** | Antigravity (Gemini) |
| **Dependencies** | 007, 008, 010, 025, 028 |

## Summary

Transforms SLATE's static HTML learning pages and guided onboarding into an interactive, gamified Phaser 3 experience. Learning content is delivered through a quest-based game interface with XP, leveling, 9 achievements, and NPC dialogue characters.

## Key Components

- **4 Quest Lines** — AI Fundamentals (4 nodes), Safe Prompting (5 nodes), SLATE Workflows (5 nodes), Security & Ethics (6 nodes)
- **20 Quest Nodes** — Each maps to an existing lesson section
- **XP & Leveling** — 8 levels, 1,475+ total XP available
- **9 Achievements** — From "First Steps" to "Completionist"
- **Interactive Onboarding** — 5 animated phases (condensed from Spec 025's 12 phases)
- **5 NPC Characters** — SLATE, Sage, Forge, Guardian, Whisper

## Architecture

Built into `src/slate-landing/` alongside existing scenes.

| New File | Purpose |
|----------|---------|
| `scenes/OnboardingScene.ts` | 5-phase animated setup |
| `scenes/LearnScene.ts` | Quest-map learning hub |
| `scenes/AchievementScene.ts` | XP bar + badge grid |
| `systems/ProgressBridge.ts` | Phaser ↔ localStorage sync |
| `systems/QuestSystem.ts` | Quest data model |
| `systems/XPSystem.ts` | Leveling + achievements |

## Integration

- Shares localStorage keys with `docs/pages/learn/` for bidirectional progress
- Design tokens locked to Spec 007
- XP formula matches Forge game (Spec 028)
- HTML learn pages remain as static fallback

## Links

- [Full Spec](../specs/029-phaser-gamified-learning/spec.md)
- [Implementation: slate-landing](../src/slate-landing/)
- [Existing Learn Pages](../docs/pages/learn/)
