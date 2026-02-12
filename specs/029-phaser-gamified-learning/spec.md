# Spec 029: Phaser Gamified Learning & Interactive Onboarding
# Modified: 2026-02-11T19:47:00-05:00 | Author: Gemini (Antigravity) | Change: Add Section 10 — Google Cloud TTS Voice Pipeline
# Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity)
# NOTE: All AIs modifying this file must add a dated comment.

- **Spec ID**: 029-phaser-gamified-learning
- **Status**: In Progress
- **Created**: 2026-02-11
- **Author**: Antigravity (Gemini)
- **Dependencies**: 007-slate-design-system, 008-slate-guided-experience, 010-slate-generative-onboarding, 025-slate-user-permissions-onboarding, 028-project-dragon-game
- **Spec-Kit**: Yes

---

## 1. Overview

Transform SLATE's static learning pages and guided onboarding into an **interactive, gamified Phaser experience**. All learning content (AI Fundamentals, Safe Prompting, SLATE Workflows, Security & Ethics) is delivered through a quest-based game interface with XP, leveling, achievements, and NPC dialogue — making education feel like an RPG, not a slideshow.

### Design Philosophy

> SLATE's learning system should make users **want** to learn. Every tutorial is a quest.
> Every quiz is a challenge. Every achievement is proof of mastery. The user doesn't
> read about SLATE — they play through it.

### Goals

1. **Quest-Driven Learning** — 4 quest lines mapping to existing lesson content
2. **XP & Leveling** — Earned through section completion, quizzes, and onboarding
3. **Achievement System** — Visual badges for milestones
4. **Interactive Onboarding** — Animated Phaser-driven setup phases
5. **Progress Persistence** — Bidirectional sync with existing localStorage progress
6. **NPC Dialogue** — AI-themed characters that narrate and explain concepts
7. **Design Token Alignment** — Locked to Spec 007 SLATE design system

---

## 2. Architecture

### 2.1 Integration Target

Built into `src/slate-landing/` — the existing Phaser 3 + Vite landing page app.

| Existing Scene | Purpose |
|----------------|---------|
| `BootScene` | Asset loading, initialization |
| `BackgroundScene` | Animated blueprint grid + particles |
| `AgentMapScene` | Agent visualization with connections |
| `HeroScene` | Landing hero with branding/CTA |

| New Scene | Purpose |
|-----------|---------|
| `OnboardingScene` | Animated guided setup experience |
| `LearnScene` | Quest-map hub for all learning content |
| `AchievementScene` | XP bar, level, badge grid |

### 2.2 System Components

| System | File | Purpose |
|--------|------|---------|
| `ProgressBridge` | `systems/ProgressBridge.ts` | Sync Phaser ↔ localStorage (same keys as learn-common.js) |
| `QuestSystem` | `systems/QuestSystem.ts` | Quest data model, prerequisites, completion rules |
| `XPSystem` | `systems/XPSystem.ts` | XP awards, leveling, achievement tracking |

### 2.3 Data Flow

```
┌─────────────────────────────────────────────────────────┐
│                    PHASER GAME                           │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐      │
│  │ Onboard  │  │  Learn   │  │   Achievement    │      │
│  │  Scene   │  │  Scene   │  │     Scene        │      │
│  └────┬─────┘  └────┬─────┘  └────────┬─────────┘      │
│       │              │                 │                  │
│  ┌────┴──────────────┴─────────────────┴──────────┐     │
│  │              XPSystem + QuestSystem              │     │
│  └─────────────────────┬────────────────────────────┘     │
│                        │                                  │
│  ┌─────────────────────┴────────────────────────────┐     │
│  │              ProgressBridge                        │     │
│  └─────────────────────┬────────────────────────────┘     │
└────────────────────────┼──────────────────────────────────┘
                         │
              ┌──────────┴──────────┐
              │    localStorage     │
              │  slate_learn_*      │
              │  slate_xp           │
              │  slate_onboard      │
              └─────────────────────┘
                         ↕
              ┌─────────────────────┐
              │  docs/pages/learn/  │
              │  (HTML fallback)    │
              └─────────────────────┘
```

---

## 3. Quest System Design

### 3.1 Quest Lines

```
╔═══════════════════════════════════════════════════════════════╗
║                    SLATE QUEST MAP                            ║
╠═══════════════════════════════════════════════════════════════╣
║                                                               ║
║  🧠 AI FUNDAMENTALS (Quest Line 1)                           ║
║  ├─ Node 1: "What Is AI?" (sec-1, 50 XP)                    ║
║  ├─ Node 2: "Language Models" (sec-2, 50 XP)                ║
║  ├─ Node 3: "AI Capabilities" (sec-3, 50 XP)                ║
║  └─ Node 4: "Quiz Challenge" (sec-4, 100 XP + Badge)        ║
║                                                               ║
║  💬 SAFE PROMPTING (Quest Line 2)                            ║
║  ├─ Node 1: "Crafting Prompts" (sec-1, 50 XP)               ║
║  ├─ Node 2: "Guardrails" (sec-2, 50 XP)                     ║
║  ├─ Node 3: "Injection Risks" (sec-3, 50 XP)                ║
║  ├─ Node 4: "Advanced Patterns" (sec-4, 50 XP)              ║
║  └─ Node 5: "Prompt Master Quiz" (sec-5, 100 XP + Badge)    ║
║                                                               ║
║  ⚙️ SLATE WORKFLOWS (Quest Line 3) — Requires QL1           ║
║  ├─ Node 1: "Installation" (sec-1, 75 XP)                   ║
║  ├─ Node 2: "First Agent" (sec-2, 75 XP)                    ║
║  ├─ Node 3: "SDK Modules" (sec-3, 75 XP)                    ║
║  ├─ Node 4: "Orchestration" (sec-4, 75 XP)                  ║
║  └─ Node 5: "Architect Quiz" (sec-5, 150 XP + Badge)        ║
║                                                               ║
║  🛡️ SECURITY & ETHICS (Quest Line 4)                        ║
║  ├─ Node 1: "ActionGuard" (sec-1, 75 XP)                    ║
║  ├─ Node 2: "PII Scanning" (sec-2, 75 XP)                   ║
║  ├─ Node 3: "Safe Boundaries" (sec-3, 75 XP)                ║
║  ├─ Node 4: "Ethics Principles" (sec-4, 75 XP)              ║
║  ├─ Node 5: "Harm Prevention" (sec-5, 75 XP)                ║
║  └─ Node 6: "Guardian Quiz" (sec-6, 150 XP + Badge)         ║
║                                                               ║
║  TOTAL: 20 Nodes │ 1,475 XP │ 4 Badges                      ║
╚═══════════════════════════════════════════════════════════════╝
```

### 3.2 Quest States

| State | Visual | Description |
|-------|--------|-------------|
| `locked` | Greyed out, padlock icon | Prerequisites not met |
| `available` | Glowing border, pulsing | Ready to start |
| `in_progress` | Active border, partial ring | Started but not complete |
| `complete` | Full ring, checkmark, XP shown | Finished |

### 3.3 Prerequisites

| Quest Line | Requires |
|------------|----------|
| AI Fundamentals | None (always available) |
| Safe Prompting | None (always available) |
| SLATE Workflows | Complete AI Fundamentals Node 1 |
| Security & Ethics | None (always available) |

---

## 4. XP & Leveling

### 4.1 XP Sources

| Action | XP |
|--------|-----|
| Complete a section node | 50-75 |
| Pass a quiz node | 100-150 |
| Complete onboarding phase | 25 each |
| Complete entire quest line | 200 bonus |
| First login | 50 |

### 4.2 Level Curve

```
Level 1:    0 XP     (Start)
Level 2:  100 XP     (First lesson)
Level 3:  250 XP     (Multiple sections)
Level 4:  500 XP     (Quest line done)
Level 5:  850 XP     (Two quest lines)
Level 6: 1300 XP     (Three quest lines)
Level 7: 1900 XP     (All quests + onboarding)
Level 8: 2600 XP     (Completionist)
```

### 4.3 Achievements

| Achievement | Condition | Icon |
|-------------|-----------|------|
| First Steps | Complete any 1 node | 🌱 |
| AI Scholar | Complete AI Fundamentals | 🧠 |
| Prompt Master | Complete Safe Prompting | 💬 |
| SLATE Architect | Complete SLATE Workflows | ⚙️ |
| Guardian | Complete Security & Ethics | 🛡️ |
| Curious Mind | Complete all 20 nodes | 🌟 |
| Quiz Champion | Pass all 4 quizzes | 🏆 |
| System Online | Complete onboarding | ⚡ |
| Completionist | All quests + onboarding + all quizzes | 👑 |

---

## 5. Onboarding Scenes

### 5.1 Phase Flow (Simplified from Spec 025)

The Phaser onboarding condenses the 12-phase Spec 025 flow into 5 interactive phases:

```
Phase 1: AWAKENING
├─ Animated SLATE starburst logo
├─ Blueprint grid materializes
├─ Text crawl: "Initializing S.L.A.T.E..."
└─ Auto-advances after 3s

Phase 2: DISCOVERY
├─ Simulated system scan animation
├─ GPU, CPU, Storage bars fill
├─ "System detected" card appears
└─ Click to continue

Phase 3: IDENTITY
├─ "How will you use SLATE?"
├─ Card deck: Developer / Explorer / Builder
└─ Choice stored, affects later dialogue

Phase 4: SYSTEMS
├─ Toggle grid of SLATE modules
├─ Each toggle shows brief description
├─ Animated connection lines between active systems
└─ Click to continue

Phase 5: LAUNCH
├─ Celebration animation (starburst + particles)
├─ System summary card
├─ "Your SLATE is ready" + XP award
└─ Auto-transitions to LearnScene
```

### 5.2 NPC Dialogue System

Simple text-crawl dialogue boxes rendered in Phaser:

```typescript
interface DialogueLine {
    speaker: string;      // "SLATE" | "Sage" | "Forge" | "Guardian"
    text: string;
    avatar: string;       // Emoji or sprite key
    typeSpeed: number;    // ms per character
    autoAdvance?: number; // ms before auto-advance (0 = click to advance)
}
```

NPC Characters:
- **SLATE** (⚡) — System narrator, guides onboarding
- **Sage** (🧠) — AI Fundamentals teacher
- **Forge** (⚙️) — SLATE Workflows mentor
- **Guardian** (🛡️) — Security & Ethics instructor
- **Whisper** (💬) — Safe Prompting coach

---

## 6. Visual Design

### 6.1 Design Tokens (Spec 007 aligned)

```css
/* Quest map */
--quest-bg: #0D1B2A;
--quest-node-available: #B85A3C;
--quest-node-locked: #2A2D2F;
--quest-node-complete: #22C55E;
--quest-path-active: rgba(184, 90, 60, 0.4);
--quest-path-locked: rgba(255, 255, 255, 0.06);

/* XP bar */
--xp-bar-bg: rgba(255, 255, 255, 0.08);
--xp-bar-fill: linear-gradient(90deg, #B85A3C, #D4A27A);
--xp-text: #E8DED0;

/* Dialogue */
--dialogue-bg: rgba(13, 27, 42, 0.95);
--dialogue-border: rgba(184, 90, 60, 0.3);
--dialogue-text: #E8DED0;
--dialogue-speaker: #D4785A;
```

### 6.2 Layout

```
┌─ LEARN SCENE ──────────────────────────────────────────────┐
│  ┌── HUD ──────────────────────────────────────────────┐   │
│  │  🧙 Level 3  ████████░░ 250/500 XP    🏆 2 Badges  │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│                    QUEST MAP                                │
│                                                             │
│        🧠 ─── 🧠 ─── 🧠 ─── 🏆                           │
│         AI Fundamentals                                     │
│                                                             │
│        💬 ─── 💬 ─── 💬 ─── 💬 ─── 🏆                     │
│         Safe Prompting                                      │
│                                                             │
│        ⚙️ ─── ⚙️ ─── ⚙️ ─── ⚙️ ─── 🏆                     │
│         SLATE Workflows (locked until QL1 started)          │
│                                                             │
│        🛡️ ─── 🛡️ ─── 🛡️ ─── 🛡️ ─── 🛡️ ─── 🏆            │
│         Security & Ethics                                   │
│                                                             │
│  ┌── DIALOGUE ─────────────────────────────────────────┐   │
│  │  🧠 Sage: "Welcome, learner. Let me show you how    │   │
│  │     artificial intelligence actually works..."       │   │
│  │                               [Continue ▸]          │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## 7. Files Created

| File | Lines | Description |
|------|-------|-------------|
| `scenes/OnboardingScene.ts` | ~350 | Interactive onboarding phases |
| `scenes/LearnScene.ts` | ~400 | Quest-map learning hub |
| `scenes/AchievementScene.ts` | ~200 | XP/level/badge display |
| `systems/ProgressBridge.ts` | ~80 | localStorage sync |
| `systems/QuestSystem.ts` | ~120 | Quest data model |
| `systems/XPSystem.ts` | ~120 | Leveling + achievements |

---

## 8. Integration Points

### With Spec 008 (Guided Experience)
- Onboarding phases inherit the visual language
- AI narration concept used for NPC dialogue

### With Spec 010 (Generative Onboarding)
- Same step flow architecture adapted for Phaser
- Design token alignment maintained

### With Spec 025 (Permissions/Onboarding)
- 12-phase flow condensed to 5 interactive Phaser phases
- Permission tier selector becomes interactive card deck

### With Spec 028 (Project Dragon / Forge)
- Shared design tokens (FORGE_CONFIG.TOKENS)
- XP curve uses same formula
- Achievement system compatible

### With docs/pages/learn/
- Same localStorage keys for bidirectional progress sync
- HTML pages remain as static fallback
- Quiz content reusable through QuestSystem

---

## 9. Success Metrics

1. **Engagement** — User completes at least 1 quest node on first visit
2. **Retention** — Progress persists across sessions via localStorage
3. **Completion** — 20 quest nodes and 4 quizzes achievable
4. **Performance** — 60 FPS on the quest map, no frame drops in dialogue
5. **Design Consistency** — All visuals match Spec 007 tokens
6. **Fallback** — HTML learn pages still work independently

---

## 10. Voice Pipeline — Google Cloud TTS

> **IMPORTANT**: Voice is scoped to **onboarding only** (Phaser + Discord). Dashboard does NOT get voice.
> Generate once, cache forever. Zero ongoing cost.

### 10.1 Service: Google Cloud Text-to-Speech

| Detail | Value |
|--------|-------|
| **Free tier** | 1M chars/month Standard, 1M WaveNet, 1M Neural2 |
| **Our usage** | ~8,000 chars total (all onboarding dialogue) |
| **Cost** | $0 — generates once, cached as static `.mp3` assets |
| **API** | `texttospeech.googleapis.com` via Python client |

### 10.2 NPC Voice Assignments

Each NPC character gets a unique Google Neural2 voice:

| NPC | Role | Google Voice | Persona |
|-----|------|-------------|---------|
| **SLATE** ⚡ | System narrator | `en-US-Neural2-D` (Male, authoritative) | Calm system operator |
| **Sage** 🧠 | AI Fundamentals | `en-GB-Neural2-B` (Male, British) | Wise professor |
| **Whisper** 💬 | Safe Prompting | `en-US-Neural2-F` (Female, warm) | Friendly coach |
| **Forge** ⚙️ | SLATE Workflows | `en-AU-Neural2-B` (Male, Australian) | Hands-on engineer |
| **Guardian** 🛡️ | Security & Ethics | `en-US-Neural2-A` (Female, precise) | Security expert |

Additional feature narrators (unique voice per feature):
- `en-US-Neural2-C`, `en-US-Neural2-E`, `en-US-Neural2-G`, `en-US-Neural2-H`, `en-US-Neural2-I`, `en-US-Neural2-J`
- `en-GB-Neural2-A`, `en-GB-Neural2-C`, `en-GB-Neural2-D`, `en-GB-Neural2-F`
- `en-AU-Neural2-A`, `en-AU-Neural2-C`, `en-AU-Neural2-D`

> Total: 18+ distinct voices available at zero cost.

### 10.3 Generation Workflow

```
1. Lock dialogue scripts (PHASE_DIALOGUE + NPC lesson intros)
   └── Source: OnboardingScene.ts dialogue arrays
        
2. Run generation script ONCE
   └── python scripts/generate_voices.py
   └── Reads voice_manifest.json → calls Google Cloud TTS API
   └── Outputs: assets/voice/{npc}_{phase}_{index}.mp3
        
3. Cache in repo
   └── assets/voice/ committed to git
   └── Never regenerated unless text changes
        
4. Playback
   └── Phaser: VoiceSystem.ts loads + plays cached audio
   └── Discord: Bot sends audio attachment or streams to VC
```

### 10.4 Voice Manifest

```json
{
    "voices": [
        {
            "id": "slate_onboard_p1_0",
            "speaker": "SLATE",
            "voice": "en-US-Neural2-D",
            "text": "Initializing S.L.A.T.E...",
            "output": "assets/voice/slate_onboard_p1_0.mp3"
        }
    ]
}
```

### 10.5 Phaser Integration

New system file: `systems/VoiceSystem.ts`
- Loads `.mp3` files via `this.load.audio()` in BootScene
- Plays synced with dialogue typewriter (audio starts when text starts)
- Falls back to text-only if audio fails to load
- Volume control via Phaser `SoundManager`

### 10.6 Discord Integration

- Bot sends voice clips as message attachments for onboarding DMs
- For voice channel: bot streams pre-cached audio using `@discordjs/voice`
- Same cached `.mp3` files — no regeneration

### 10.7 Files

| File | Purpose |
|------|---------|
| `scripts/generate_voices.py` | One-time batch TTS generation |
| `scripts/voice_manifest.json` | Text → voice mapping |
| `assets/voice/*.mp3` | Cached audio files |
| `systems/VoiceSystem.ts` | Phaser audio playback |

