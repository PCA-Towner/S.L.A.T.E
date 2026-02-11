# Tasks: Spec 032 — Landing Page Neuroscience Marketing

<!-- Modified: 2026-02-11T01:08:00-05:00 | Author: Gemini (Antigravity) | Change: Initial creation -->

## Phase 1: Foundation (Critical Path)
- [ ] **T-032-001**: Audit current index.html against 8-Second Test
- [ ] **T-032-002**: Redesign above-the-fold section (visual-first hero, 12-word value prop, 3 CTAs)
- [ ] **T-032-003**: Integrate live GitHub stats via API (stars, forks, contributors)
- [ ] **T-032-004**: Add `<link rel="preload">` for hero GIF asset
- [ ] **T-032-005**: Implement reduced-motion fallback for all animated content

## Phase 2: Section-by-Section Rebuild
- [ ] **T-032-006**: Design "What It Does" section (3-5 feature cards, icon + 1 sentence)
- [ ] **T-032-007**: Design "How It Works" section (animated data flow visual)
- [ ] **T-032-008**: Design "Who Uses It" section (contributor avatars, activity graph)
- [ ] **T-032-009**: Design "What's Built" section (tech tree progress bars, Zeigarnik trigger)
- [ ] **T-032-010**: Design "Get Started" section (3-step quickstart with copy buttons)
- [ ] **T-032-011**: Design "Community" section (Discord invite, warmth, belonging)
- [ ] **T-032-012**: Design Peak-End CTA footer ("Start with a blank slate")

## Phase 3: Conversion Optimization
- [ ] **T-032-013**: Write final copy for all sections (PAS framework, no jargon)
- [ ] **T-032-014**: Implement F-pattern visual hierarchy (Levels 1-5)
- [ ] **T-032-015**: Add scroll-triggered animations (intersection observer)
- [ ] **T-032-016**: Mobile responsive pass (50%+ dev traffic is mobile)
- [ ] **T-032-017**: Lighthouse 90+ performance audit

## Phase 4: Measurement
- [ ] **T-032-018**: Run 10-item psychology checklist
- [ ] **T-032-019**: Set up analytics tracking (page views, scroll depth, CTA clicks)
- [ ] **T-032-020**: A/B test hero (static vs animated)
- [ ] **T-032-021**: Document conversion baseline metrics

## Dependency Graph

```
T-032-001 (audit)
    └── T-032-002 (hero redesign)     ← CRITICAL PATH
            ├── T-032-004 (preload)
            └── T-032-005 (reduced-motion)

T-032-003 (github stats)              ← Can parallel with hero

T-032-006..012 (sections)             ← Sequential, depends on T-032-002
    └── T-032-013 (copy)
        └── T-032-014 (hierarchy)
            └── T-032-015 (scroll animations)
                └── T-032-016 (mobile)
                    └── T-032-017 (lighthouse)

T-032-018..021 (measurement)          ← After full rebuild
```

## Cross-Spec Dependencies

| This Task | Depends On |
|-----------|-----------|
| T-032-002 (hero) | T-031-004 (hero-slate-ignition.gif) |
| T-032-007 (how it works) | T-031-008 (hero-data-flow.gif) |
| T-032-008 (social proof) | GitHub API access |
| T-032-009 (progress) | Tech tree data (`.slate_tech_tree/`) |
| T-032-014 (hierarchy) | `slate-tokens.css` (design tokens) |
