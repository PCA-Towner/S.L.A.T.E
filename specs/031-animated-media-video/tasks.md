# Tasks: Spec 031 — Animated Media & Video Assets

<!-- Modified: 2026-02-11T01:08:00-05:00 | Author: Gemini (Antigravity) | Change: Initial creation -->

## Phase 1: MVP (Week 1)
- [ ] **T-031-001**: Create `slate_media_generator.py` core class
- [ ] **T-031-002**: Generate `micro-gear-spin.gif` (64×64, loading indicator)
- [ ] **T-031-003**: Generate `micro-copper-shimmer.gif` (400×4, divider)
- [ ] **T-031-004**: Generate `hero-slate-ignition.gif` (800×400, landing hero)

## Phase 2: Feature Demos (Week 2)
- [ ] **T-031-005**: Generate `demo-dashboard-live.gif`
- [ ] **T-031-006**: Generate `demo-gpu-spread.gif`
- [ ] **T-031-007**: Generate `hero-agent-orbit.gif`
- [ ] **T-031-008**: Generate `hero-data-flow.gif`

## Phase 3: Videos (Week 3-4)
- [ ] **T-031-009**: Create video overlay pipeline (ffmpeg + branding)
- [ ] **T-031-010**: Record + produce `intro-what-is-slate.mp4`
- [ ] **T-031-011**: Record + produce `intro-getting-started.mp4`
- [ ] **T-031-012**: Auto-generate video thumbnails

## Phase 4: Community & Polish (Week 5+)
- [ ] **T-031-013**: Tutorial video series (4 episodes)
- [ ] **T-031-014**: Social media assets
- [ ] **T-031-015**: Discord welcome GIF
- [ ] **T-031-016**: Accessibility: captions + reduced-motion

## Dependency Graph

```
T-031-001 (generator class)
    ├── T-031-002 (gear spin)
    ├── T-031-003 (shimmer)
    └── T-031-004 (hero ignition)
            └── T-031-005..008 (demos & heroes)

T-031-009 (video pipeline)
    ├── T-031-010 (what-is-slate)
    ├── T-031-011 (getting-started)
    └── T-031-012 (thumbnails)
            └── T-031-013..016 (tutorials, social, polish)
```
