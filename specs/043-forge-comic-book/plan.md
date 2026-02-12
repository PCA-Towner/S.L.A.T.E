# Plan: Spec 043 — The Forge of SLATE: Before the Forge
<!-- Modified: 2026-02-11T23:00:00-05:00 | Author: Claude Opus 4.6 | Change: Initial plan -->

## Implementation Strategy

### Phase 1: Narrative Foundation (COMPLETE)
- Rewrite spec.md with Seventh Seal adaptation
- Write complete story.json with all prose, narration, dialogue
- All characters profession-based (no names)
- Horse allegory metadata on every chapter
- 4 internal response branch points
- Clinical omniscient narrator voice

### Phase 2: Engine Extension (COMPLETE)
- 5 new medieval canvas renderers (hearth, stable, churchyard, training, death_fade)
- Horse tracker system (hidden until 2nd death, progressive fading)
- Internal response branch type (subtler than action branches)
- Chapter-linear path building (replaces act-based forking)
- Lifecycle wiring (init, startReading, renderPath, restartReading)

### Phase 3: UI/CSS Updates (COMPLETE)
- Character color variables replaced (profession-based)
- Narration style changed to clinical (Georgia serif, thin grey border)
- Horse tracker bar styles (fixed bottom, flex, SVG silhouettes, fade transitions)
- Internal response branch styles (subtler inline text choices)
- New FX overlay styles for medieval scenes
- System font stack (removed Google Fonts CDN dependency)

### Phase 4: HTML Updates (COMPLETE)
- index.html: removed CDN, updated meta/structured data, added horse tracker DOM
- game-dev.html: removed CDN, replaced named characters with profession-based

### Phase 5: Testing & Validation (IN PROGRESS)
- test_comic_content.py: regex scan for names, horse metadata, branch validation
- comic_tone_validator.py: heuristic corniness detection

### Phase 6: Future Enhancement (NOT STARTED)
- AI-generated panel images via Gemini/TRELLIS.2
- Game bridge (localStorage comic choices → game start)
- Comic content generator (Ollama-powered narration drafts)
- Art directions JSON per panel

## Architecture Decisions

1. **Extend, don't replace** — The Gemini-built engine IIFE is sound. Added renderers and tracker alongside existing code.
2. **System fonts only** — No external CDN for fonts. Fallback stacks: Georgia for display, system-ui for body, Consolas for mono.
3. **Horse tracker appears late** — Hidden until 2nd death (grandmother). Literary subtlety for attentive readers, eventual visual aid.
4. **Internal responses, not plot forks** — All choices are psychological. Everyone dies. The branching adjusts emotional texture, not plot.
5. **Triptych climax** — 3 panels, 3 art traditions (Rembrandt silence, Stan Lee swing, Turner aftermath).

## Key Files

| File | Action | Status |
|------|--------|--------|
| specs/043-forge-comic-book/spec.md | Rewritten | Complete |
| docs/pages/comic/data/story.json | Rewritten | Complete |
| docs/pages/comic/js/comic-engine.js | Extended | Complete |
| docs/pages/comic/css/comic.css | Modified | Complete |
| docs/pages/comic/index.html | Modified | Complete |
| docs/pages/game-dev.html | Modified | Complete |
| tests/test_comic_content.py | Create | In Progress |
