# Spec 032: SLATE Landing Page — Neuroscience-Driven Marketing

- **Status**: Specified
- **Created**: 2026-02-11
- **Author**: Gemini (Antigravity)
- **Spec-Kit**: Yes

<!-- Modified: 2026-02-11T01:08:00-05:00 | Author: Gemini (Antigravity) | Change: Initial creation -->
<!-- Other AIs: Add a dated comment when modifying this file. -->

## Overview

The SLATE landing page (`docs/pages/index.html`) is the **single most important conversion surface** for the project. Every visitor is a potential star, fork, contributor, or community member. This spec defines a neuroscience-grounded marketing strategy to maximize conversion from passive visitor → active GitHub engagement.

**Core Objective**: A developer lands on the page, within 8 seconds understands what SLATE does, feels trust, sees social proof, and clicks through to GitHub.

## Target Audience Segmentation

| Segment | What They Need | Conversion Goal |
|---------|---------------|-----------------|
| **AI Curious Developer** | "Show me what this does" | ⭐ Star the repo |
| **Frustrated Multi-Tool User** | "I use Claude + Copilot but they don't talk to each other" | 🍴 Fork & try it |
| **Open Source Contributor** | "This project is alive and well-managed" | 🔧 Contribute |
| **Team Lead / Architect** | "Will this scale? Is it maintained?" | 📋 Evaluate for team |
| **AI Infrastructure Builder** | "How does the GPU/model pipeline work?" | 🔬 Deep-dive docs |

## Neuroscience Framework

### 1. The 8-Second Rule (Attention Window)

The human prefrontal cortex makes a "stay or go" decision within **8 seconds** of landing on a page. This is not arbitrary — it's the dopaminergic evaluation loop:

```
Visual input → Ventral stream → "Is this relevant/valuable?" → Dopamine → Stay
                                "Is this confusing/generic?" → No dopamine → Bounce
```

**Design Implication**: The viewport above the fold MUST communicate three things:

1. **WHAT** this is (AI agent orchestration)
2. **WHY** you should care (your agents work together, free, private)
3. **HOW** to act (clear CTA → GitHub)

Current failure: The page has too much text above the fold. The brain processes images 60,000× faster than text (MIT, 2014). We need a **visual-first hero**.

### 2. The Von Restorff Effect (Isolation/Distinctiveness)

The brain remembers things that stand out from their surroundings. In a sea of dark-mode developer landing pages, SLATE must be visually distinctive.

**Design Implication**: The slate stone texture + copper accents ARE the differentiation. No other AI tool uses this material vocabulary. The stone texture triggers **haptic memory associations** — the brain "feels" the roughness, creating a deeper memory trace than flat CSS gradients.

### 3. The Peak-End Rule (Kahneman)

People judge experiences primarily by their **peak moment** and the **ending**. Not the average.

**Design Implication**:
- **Peak**: The animated hero (GIF of agents orbiting, stone ignition) creates the peak emotional moment
- **End**: The CTA section with GitHub stats creates the closing impression
- Everything in between supports but doesn't overshadow these two anchor points

### 4. Social Proof (Mirror Neuron System)

The mirror neuron system fires when we observe others' actions, creating an impulse to imitate. GitHub stars, forks, contributor count, and activity graphs trigger this.

**Design Implication**: Live GitHub stats MUST be visible without scrolling far. Not buried in a footer.

### 5. The Zeigarnik Effect (Incomplete Tasks)

The brain remembers uncompleted tasks better than completed ones. The landing page should create a sense of "I've started something" that pulls the visitor toward GitHub.

**Design Implication**: Progress indicators (tech tree completion, spec status) create open loops. "27 specs, 18 complete, 9 in progress" creates cognitive tension that makes the visitor want to see the full tree.

### 6. Dopamine Anticipation (Reward Prediction)

Dopamine is released not when reward is received, but when reward is **anticipated**. The landing page must promise a clear, achievable reward.

**Design Implication**: Frame SLATE as "your AI agents, working together, for free, right now." The anticipation of unified AI on their own machine triggers wanting.

### 7. Cognitive Load Theory (Miller's Law)

Working memory holds 7±2 chunks. Every additional element above this competes for attention and reduces decision quality.

**Design Implication**: Maximum 5-7 feature cards. Maximum 3 CTAs. Maximum 4 navigation items visible. Ruthlessly cut clutter.

## Page Architecture

### Above The Fold (0-8 seconds)

```
┌─────────────────────────────────────────────────────────────┐
│  [SLATE Logo]        Docs  How It Works  GitHub  Discord    │ ← Minimal nav (4 items)
│                                                              │
│           ┌─────────────────────────────────┐                │
│           │   [ANIMATED HERO GIF]           │                │ ← Visual-first (60k× faster)
│           │   hero-agent-orbit.gif          │                │    Peak moment (Kahneman)
│           │   or hero-slate-ignition.gif    │                │
│           └─────────────────────────────────┘                │
│                                                              │
│      Your AI Agents. Working Together.                       │ ← 6-word value proposition
│      Free. Private. On Your Machine.                         │ ← 6-word qualifier
│                                                              │
│   [⭐ Star on GitHub]    [🚀 Get Started]    [📺 Watch Demo] │ ← 3 CTAs max (Miller's Law)
│                                                              │
│   ⭐ 1.2k Stars  🍴 340 Forks  👥 28 Contributors           │ ← Social proof (mirror neurons)
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

**Critical Rules**:
- Hero GIF loads FIRST (preload, eager loading)
- Value proposition in ≤ 12 words total
- CTAs use action verbs ("Star", "Get Started", "Watch")
- GitHub stats are live (fetched via GitHub API)
- No paragraphs of text above the fold

### The Scroll Journey (Neuroscience-Informed Sections)

Each section targets a specific brain system:

```
Section 1: HERO (above fold)
├── Target: Dopamine (anticipation)
├── Duration: 0-8 seconds
└── Goal: "I want this"

Section 2: WHAT IT DOES (visual features)
├── Target: Prefrontal cortex (understanding)
├── Duration: 8-20 seconds
├── Content: 3-5 feature cards with icons + 1-line descriptions
├── Pattern: Icon → Title → 1 sentence
└── Goal: "I understand this"

Section 3: HOW IT WORKS (animated flow)
├── Target: Hippocampus (memory formation)
├── Duration: 20-40 seconds
├── Content: Animated data flow GIF showing code → SLATE → agents → results
├── Pattern: Visual story, not text explanation
└── Goal: "I can picture this working"

Section 4: WHO USES IT (social proof)
├── Target: Mirror neuron system (imitation)
├── Duration: 40-60 seconds
├── Content: Contributor avatars, GitHub activity graph, testimonials
├── Pattern: Faces + numbers + quotes
└── Goal: "Others like me use this"

Section 5: WHAT'S BUILT (progress/Zeigarnik)
├── Target: Dorsal striatum (reward/completion)
├── Duration: 60-80 seconds
├── Content: Tech tree progress bars, spec completion stats
├── Pattern: Progress indicators with partial completion
└── Goal: "This is active and growing"

Section 6: GET STARTED (conversion)
├── Target: Motor cortex (action)
├── Duration: 80+ seconds
├── Content: 3-step quickstart (clone → install → run)
├── Pattern: Code block with copy buttons
└── Goal: "I'm doing this now"

Section 7: COMMUNITY (belonging)
├── Target: Oxytocin system (social bonding)
├── Duration: End
├── Content: Discord invite, discussion links, "Join 200+ builders"
├── Pattern: Warm language + invitation
└── Goal: "I belong here"
```

### The Peak-End CTA (Final Section)

The last thing on the page is the **closing impression** (Peak-End Rule):

```
┌─────────────────────────────────────────────────────────────┐
│                                                              │
│        Start with a blank slate.                             │ ← Wordplay on project name
│        End with something extraordinary.                     │
│                                                              │
│     [⭐ Star on GitHub]     [🚀 Fork & Build]               │
│                                                              │
│   Built by AI. For developers who build with AI.             │ ← Identity statement
│                                                              │
│   ──────── ● ────── copper accent line ────── ● ────────    │
│                                                              │
│   apache-2.0  ·  github  ·  discord  ·  docs                │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Visual Hierarchy Rules

### Typography Hierarchy (Attention Priority)

```
Level 1: Hero headline         — 48-64px, font-display, copper accent
Level 2: Section headers       — 32-36px, font-display, white
Level 3: Feature card titles   — 20-24px, font-display, white
Level 4: Body text             — 16px, font-sans, #9CA3AF (muted)
Level 5: Labels/captions       — 13px, font-mono, #6B7280 (dim)
```

**Rule**: Visitors read Level 1 → Level 2 → Level 3. If they read Level 4, they're already interested. Level 5 is for reference only.

### Color Attention Map

The brain processes warm colors before cool colors. Copper accents draw attention first, then white text, then blue accents:

```
Attention Priority:
  1. Copper (#B87333) — CTAs, key numbers, highlights
  2. White (#E8E2DE) — Headlines, primary text
  3. Blue (#3B82F6) — Links, interactive elements
  4. Green (#22C55E) — Status indicators, success states
  5. Gray (#6B7280) — Supporting text (lowest priority)
```

### Spacing & Breathing Room

Dense layouts trigger cognitive overload. The amygdala interprets visual clutter as threat (information overload → stress response → bounce).

```
Section padding:    80-120px vertical
Card gaps:          24-32px
Line height:        1.6-1.8 for body text
Max content width:  800px (optimal reading width per line = 50-75 chars)
```

## Conversion Metrics

### Primary KPIs

| Metric | Current | Target | Measurement |
|--------|---------|--------|-------------|
| Bounce rate | Unknown | < 40% | Analytics |
| Time on page | Unknown | > 45s | Analytics |
| GitHub click-through | Unknown | > 15% | Link tracking |
| Star conversion | Unknown | > 5% of visitors | GitHub API |
| Fork conversion | Unknown | > 2% of visitors | GitHub API |

### A/B Testing Candidates

| Element | Variant A | Variant B | Hypothesis |
|---------|-----------|-----------|------------|
| Hero | Static image | Animated GIF | Animation increases dwell time 2× |
| CTA text | "Get Started" | "Try It Free" | "Free" reduces friction |
| Social proof position | Below fold | Above fold | Above-fold increases click-through |
| Feature count | 5 cards | 3 cards | Fewer = higher conversion (Miller's Law) |

## Content Copy Rules

### Voice & Tone

```
DO:
  ✓ "Your agents, working together"        (ownership, togetherness)
  ✓ "Free. Private. On your machine."      (three clear benefits)
  ✓ "Start with a blank slate"             (wordplay, fresh start)
  ✓ "Zero cloud costs"                     (specific, concrete)

DON'T:
  ✗ "Leveraging AI synergies"              (corporate jargon)
  ✗ "Next-generation platform"             (meaningless superlative)
  ✗ "Revolutionary orchestration engine"   (everyone says this)
  ✗ "Built on cutting-edge technology"     (empty claim)
```

### Headline Formula

Use the **PAS Framework** (Problem → Agitation → Solution):

```
Problem:    Your AI agents work in silos.
Agitation:  Claude doesn't know what Copilot just did. Copilot doesn't know what Claude built.
Solution:   SLATE connects them. On your machine. For free.
```

### Feature Description Formula

```
[Icon] [Action Verb] [What] — [Why You Care]

Examples:
  🔗 Unify your agents    — Claude, Copilot, and Antigravity share context
  🖥️ Run locally          — All inference on your GPU, zero cloud costs
  🔒 Stay private         — Your code never leaves your machine
  📊 See everything       — Watchmaker dashboard with live system metrics
  🚀 Ship faster          — Autonomous task routing to the best agent
```

## Implementation Requirements

### Technical

1. **GitHub API Integration** — Live star/fork/contributor counts
2. **Lazy Loading** — Images/GIFs below fold load on scroll
3. **Preload Hero** — `<link rel="preload">` for hero GIF
4. **Analytics** — Page view, scroll depth, CTA click tracking
5. **Reduced Motion** — `prefers-reduced-motion` fallback for all animations

### Content

1. **Hero GIF** — From Spec 031 (hero-slate-ignition or hero-agent-orbit)
2. **Feature Icons** — SVG, copper-tinted, 48×48
3. **Contributor Avatars** — GitHub API → CircleCI avatar strip
4. **Quickstart Code Block** — 3-line install (copy button)
5. **Testimonial/Quote** — From Discord community or GitHub discussions

### Performance

| Metric | Target | Measurement |
|--------|--------|-------------|
| First Contentful Paint | < 1.5s | Lighthouse |
| Largest Contentful Paint | < 2.5s | Lighthouse |
| Cumulative Layout Shift | < 0.1 | Lighthouse |
| Total page weight | < 1MB (excluding video) | DevTools |
| Hero GIF load | < 500ms | Network timing |

## Competitive Differentiation

What makes SLATE's landing page different from every other AI tool page:

| Competitor Pattern | SLATE Differentiator |
|--------------------|---------------------|
| Cloud-first pricing tables | "Zero cost. Your machine." |
| Abstract gradient backgrounds | Real slate stone material (haptic memory) |
| Generic tech screenshots | Animated GIFs of actual SLATE in action |
| "Enterprise" language | Developer-first, community-built |
| Closed-source lock-in | Apache 2.0, fork-friendly |
| Single-agent focus | Multi-agent orchestration (the unique selling point) |

## Psychology Checklist

Before shipping any landing page change, verify:

- [ ] **8-Second Test**: Can a stranger explain what SLATE does in 8 seconds?
- [ ] **Squint Test**: Squint at the page — do CTAs still stand out? Is hierarchy clear?
- [ ] **Grandmother Test**: Could a non-technical person understand the value proposition?
- [ ] **Five-Second Test**: Show the page for 5 seconds, hide it. What do they remember?
- [ ] **F-Pattern Scan**: Does the F-pattern eye scan path hit value prop → features → CTA?
- [ ] **Hick's Law**: Are there ≤ 3 choices at any decision point?
- [ ] **Social Proof Visible**: Can you see other humans using this without scrolling?
- [ ] **Open Loop**: Does at least one element create Zeigarnik tension (tech tree, progress)?
- [ ] **Peak Moment**: Is there one clearly "wow" moment (animated hero)?
- [ ] **End Strong**: Is the last section a clear, warm, actionable CTA?

## Success Criteria

- Bounce rate drops below 40% (if analytics available)
- Average time on page exceeds 45 seconds
- GitHub star count shows acceleration after page redesign
- Page scores 90+ on Lighthouse Performance
- All 10 psychology checklist items pass
- Page renders correctly on mobile (50%+ of developer traffic)
- Hero GIF loads and plays within 2 seconds
- Three or fewer clicks from landing page to `git clone`
