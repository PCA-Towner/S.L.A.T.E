# Spec 031: SLATE Animated Media & Video Assets

- **Status**: Specified
- **Created**: 2026-02-11
- **Author**: Gemini (Antigravity)
- **Spec-Kit**: Yes

<!-- Modified: 2026-02-11T01:06:00-05:00 | Author: Gemini (Antigravity) | Change: Initial creation -->
<!-- Other AIs: Add a dated comment when modifying this file. -->

## Overview

Define the animated media system for SLATE's public pages, documentation, and community channels. This spec covers animated GIF hero loops, product demo videos, micro-animation recordings, and the pipeline to generate them programmatically using SLATE's own design tokens.

Every animation must feel like it belongs in the SLATE universe: **slate stone textures, copper accents, blueprint grids, watchmaker precision**.

## Design Language for Motion

### Material Vocabulary

| Material | Motion Treatment | Example |
|----------|-----------------|---------|
| **Slate Stone** | Slow reveal, chisel-etching appearance | Text carved into stone surface |
| **Copper** | Warm glow pulse, liquid pour, patina spread | Accent lines that ignite with copper light |
| **Blueprint Grid** | Scan-line sweep, drafting pen draw-on | Grid lines appearing as if drafted in real-time |
| **Glass** | Fade-in with refraction shimmer | Cards materializing with glassmorphism |
| **Gears** | Clockwork rotation, meshing engagement | Watchmaker mechanisms engaging on activation |

### Timing & Easing

All animated assets inherit from `design-tokens.json` motion tokens:

```
Easing:
  standard:    cubic-bezier(0.4, 0, 0.2, 1)     — most transitions
  decelerate:  cubic-bezier(0, 0, 0.2, 1)        — enter/reveal
  spring:      cubic-bezier(0.34, 1.56, 0.64, 1) — playful bounce
  expo-out:    cubic-bezier(0.16, 1, 0.3, 1)     — dramatic exits
```

### Color Palette for Motion

```css
/* Stone layers — reveal/depth animations */
--anim-stone-base:      #2A2D2F;   /* Anthracite */
--anim-stone-vein:      #6B7075;   /* Stratification */

/* Copper — glow/ignition animations */
--anim-copper:          #B87333;   /* Primary accent */
--anim-copper-glow:     rgba(184, 115, 51, 0.4);  /* Bloom effect */

/* Blueprint — scan/drafting animations */
--anim-blueprint-bg:    #0D1B2A;   /* Navy base */
--anim-blueprint-line:  #1B3A4B;   /* Grid draw-on */

/* Status — pulse animations */
--anim-status-active:   #22C55E;   /* Green pulse */
--anim-status-warning:  #F59E0B;   /* Amber pulse */
```

## Animated GIF Inventory

### Hero Animations (Landing Page)

| Asset | Dimensions | Duration | Loop | Description |
|-------|-----------|----------|------|-------------|
| `hero-slate-ignition.gif` | 800×400 | 4s | Yes | SLATE logo carved into stone, copper veins ignite, blueprint grid appears |
| `hero-agent-orbit.gif` | 600×600 | 6s | Yes | Three AI agent icons orbiting a central SLATE starburst — watchmaker orrery |
| `hero-data-flow.gif` | 1200×200 | 3s | Yes | Horizontal data flow: code → SLATE → agents → results, blueprint line style |

### Feature Demos (How It Works)

| Asset | Dimensions | Duration | Loop | Description |
|-------|-----------|----------|------|-------------|
| `demo-copilot-integration.gif` | 800×500 | 8s | Yes | VS Code with Copilot → SLATE sidebar sliding in → task execution animation |
| `demo-claude-code-mcp.gif` | 800×500 | 8s | Yes | Claude Code terminal → MCP tool calls → SLATE processing response |
| `demo-antigravity-flow.gif` | 800×500 | 8s | Yes | Antigravity agent receiving task → multi-file edit → test pass animation |
| `demo-dashboard-live.gif` | 1000×600 | 10s | Yes | Watchmaker dashboard with live GPU metrics, gear rotation, jewel pulses |
| `demo-gpu-spread.gif` | 800×300 | 5s | Yes | Dual GPU bars filling simultaneously — SLI-style spread scheduling visual |

### Micro-Animations (UI Polish)

| Asset | Dimensions | Duration | Loop | Description |
|-------|-----------|----------|------|-------------|
| `micro-gear-spin.gif` | 64×64 | 2s | Yes | Single watchmaker gear rotation — loading indicator |
| `micro-jewel-pulse.gif` | 32×32 | 1.5s | Yes | Status jewel glowing — red/amber/green variants |
| `micro-copper-shimmer.gif` | 400×4 | 2s | Yes | Horizontal copper line shimmer — section divider |
| `micro-stone-carve.gif` | 200×40 | 1.5s | No | Text carving into slate stone texture — title reveal |
| `micro-circuit-trace.gif` | 300×100 | 2s | Yes | Circuit line drawing itself with copper nodes lighting up |

### Status & Community

| Asset | Dimensions | Duration | Loop | Description |
|-------|-----------|----------|------|-------------|
| `status-all-green.gif` | 400×200 | 3s | Yes | All systems operational — green jewels pulsing, gears turning |
| `status-degraded.gif` | 400×200 | 3s | Yes | Partial outage — amber jewels, slower gear rotation |
| `discord-welcome.gif` | 600×300 | 5s | No | Welcome animation for new Discord members — SLATE logo reveal + text |

## Video Asset Inventory

### Product Videos

| Asset | Resolution | Duration | Format | Description |
|-------|-----------|----------|--------|-------------|
| `intro-what-is-slate.mp4` | 1920×1080 | 60s | MP4/H.264 | Explainer: What is SLATE, who is it for, what does it do |
| `intro-getting-started.mp4` | 1920×1080 | 120s | MP4/H.264 | Setup walkthrough: clone → install → first agent task |
| `demo-full-workflow.mp4` | 1920×1080 | 180s | MP4/H.264 | End-to-end: user request → task routing → agent execution → completion |

### Feature Spotlight Videos

| Asset | Resolution | Duration | Format | Description |
|-------|-----------|----------|--------|-------------|
| `feature-dual-gpu.mp4` | 1280×720 | 45s | MP4/H.264 | GPU load balancing demo with real-time GPU utilization overlay |
| `feature-tech-tree.mp4` | 1280×720 | 45s | MP4/H.264 | Tech tree navigation — zooming through 54 nodes with progress indicators |
| `feature-dashboard.mp4` | 1280×720 | 60s | MP4/H.264 | Watchmaker dashboard tour with live metrics and gear animations |
| `feature-discord-bot.mp4` | 1280×720 | 45s | MP4/H.264 | slate.bot in action — community Q&A, spec lookups, AI responses |
| `feature-mcp-tools.mp4` | 1280×720 | 60s | MP4/H.264 | Claude Code MCP integration — all 13 tools demonstrated |

### Tutorial Series

| Asset | Resolution | Duration | Format | Description |
|-------|-----------|----------|--------|-------------|
| `tutorial-01-install.mp4` | 1920×1080 | 300s | MP4/H.264 | Full installation: prerequisites, clone, first run |
| `tutorial-02-first-task.mp4` | 1920×1080 | 240s | MP4/H.264 | Creating and executing your first autonomous task |
| `tutorial-03-custom-model.mp4` | 1920×1080 | 300s | MP4/H.264 | Training and deploying a custom SLATE model |
| `tutorial-04-contributing.mp4` | 1920×1080 | 180s | MP4/H.264 | How to contribute: fork, branch, spec, PR workflow |

### Social/Community Videos

| Asset | Resolution | Duration | Format | Description |
|-------|-----------|----------|--------|-------------|
| `social-twitter-preview.mp4` | 1280×720 | 15s | MP4/H.264 | Quick SLATE overview for Twitter/X sharing |
| `social-discord-banner.mp4` | 1920×480 | 10s | MP4/H.264 | Animated Discord server banner |
| `social-github-social.mp4` | 1280×640 | 5s | MP4/H.264 | GitHub social preview alternative (animated) |

## Generation Pipeline

### Programmatic GIF Generation (Python + Pillow)

All GIFs are generated programmatically — no manual design tools needed. This ensures they automatically use the correct design tokens.

```
Pipeline:
  design-tokens.json
      ↓
  slate/slate_media_generator.py
      ↓         ↓         ↓
  Hero GIFs  Micro GIFs  Status GIFs
      ↓         ↓         ↓
  docs/pages/assets/animated/
```

#### Generator Architecture

```python
# slate/slate_media_generator.py
class SlateMediaGenerator:
    """
    Generates animated GIF and video assets using SLATE design tokens.
    
    Design Tokens: Reads from design-tokens.json
    Output: docs/pages/assets/animated/
    Dependencies: Pillow, imageio (for GIF), ffmpeg (for video)
    """
    
    def generate_hero_ignition(self) -> Path:
        """Hero: SLATE logo carved into stone, copper veins ignite."""
        # Frame sequence:
        # 0-30:  Stone texture appears (anthracite gradient)
        # 30-60: Letter outlines carve in (lighter stone reveal)
        # 60-90: Copper veins trace along letters (glow animation)
        # 90-120: Blueprint grid fades in behind (navy overlay)
        pass
    
    def generate_agent_orbit(self) -> Path:
        """Hero: Three AI agents orbiting SLATE starburst."""
        # Frame sequence:
        # Continuous: Three colored dots orbit center point
        # Each dot: agent color (claude=#D4A27A, copilot=#6CC644, antigravity=#4285F4)
        # Center: SLATE starburst with copper glow pulse
        pass
    
    def generate_gear_spin(self) -> Path:
        """Micro: Single gear rotation for loading states."""
        # 60 frames, 30fps, 2s loop
        # Gear teeth: copper outline (#B87333)
        # Center: stone fill (#2A2D2F)
        # Rotation: clockwise, smooth
        pass
    
    def generate_all(self) -> dict[str, Path]:
        """Generate all assets from inventory."""
        pass
```

### Video Pipeline (Screen Recording + Overlay)

Videos are produced via:

1. **Screen Recording** — OBS or ffmpeg screen capture of actual SLATE in action
2. **Overlay System** — Programmatic overlays using design tokens:
   - Copper border frame
   - SLATE logo watermark (bottom-right)
   - Blueprint grid background for intros/outros
   - Stone texture title cards
3. **Post-Processing** — ffmpeg pipeline:
   - Normalize to 1080p/720p
   - Add intro/outro cards (3s each)
   - Compress with H.264 CRF 23
   - Generate thumbnail from frame at 5s mark

```bash
# Video post-processing pipeline
ffmpeg -i raw_recording.mp4 \
  -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" \
  -c:v libx264 -crf 23 -preset medium \
  -c:a aac -b:a 128k \
  -movflags +faststart \
  output.mp4
```

## File Organization

```
docs/pages/assets/
├── animated/
│   ├── hero/
│   │   ├── hero-slate-ignition.gif
│   │   ├── hero-agent-orbit.gif
│   │   └── hero-data-flow.gif
│   ├── demos/
│   │   ├── demo-copilot-integration.gif
│   │   ├── demo-claude-code-mcp.gif
│   │   ├── demo-antigravity-flow.gif
│   │   ├── demo-dashboard-live.gif
│   │   └── demo-gpu-spread.gif
│   ├── micro/
│   │   ├── micro-gear-spin.gif
│   │   ├── micro-jewel-pulse.gif
│   │   ├── micro-copper-shimmer.gif
│   │   ├── micro-stone-carve.gif
│   │   └── micro-circuit-trace.gif
│   └── status/
│       ├── status-all-green.gif
│       ├── status-degraded.gif
│       └── discord-welcome.gif
├── video/
│   ├── product/
│   │   ├── intro-what-is-slate.mp4
│   │   ├── intro-getting-started.mp4
│   │   └── demo-full-workflow.mp4
│   ├── features/
│   │   ├── feature-dual-gpu.mp4
│   │   ├── feature-tech-tree.mp4
│   │   ├── feature-dashboard.mp4
│   │   ├── feature-discord-bot.mp4
│   │   └── feature-mcp-tools.mp4
│   ├── tutorials/
│   │   ├── tutorial-01-install.mp4
│   │   ├── tutorial-02-first-task.mp4
│   │   ├── tutorial-03-custom-model.mp4
│   │   └── tutorial-04-contributing.mp4
│   ├── social/
│   │   ├── social-twitter-preview.mp4
│   │   ├── social-discord-banner.mp4
│   │   └── social-github-social.mp4
│   └── thumbnails/
│       └── (auto-generated from video frames)
└── og-image.png         (existing — static OG card)
```

## Integration Points

### GitHub Pages

```html
<!-- Hero animation on landing page -->
<section class="hero">
  <img src="assets/animated/hero/hero-slate-ignition.gif" 
       alt="SLATE logo igniting with copper accents"
       loading="eager" width="800" height="400">
</section>

<!-- Feature demo cards -->
<div class="feature-card slate-stone-card">
  <img src="assets/animated/demos/demo-copilot-integration.gif"
       alt="VS Code Copilot integration demo"
       loading="lazy" width="800" height="500">
</div>

<!-- Micro-animations as CSS background replacements -->
<div class="loading-indicator" style="background-image: url('assets/animated/micro/micro-gear-spin.gif');">
</div>
```

### GitHub README

```markdown
## How It Works

![SLATE Data Flow](docs/pages/assets/animated/hero/hero-data-flow.gif)

## Getting Started

[![Watch: Getting Started](docs/pages/assets/video/thumbnails/intro-getting-started.jpg)](docs/pages/assets/video/product/intro-getting-started.mp4)
```

### Discord Embeds

- Welcome GIF posted automatically when new members join
- Status GIFs attached to `/status` command responses
- Feature demos linked in relevant channel topics

## Performance Requirements

### GIF Optimization

| Metric | Target |
|--------|--------|
| Hero GIF file size | < 500KB |
| Micro GIF file size | < 50KB |
| Demo GIF file size | < 2MB |
| Color palette | ≤ 64 colors (dithered) |
| Frame rate | 15-30 fps |
| Loop smoothness | Seamless (first frame = last frame) |

### Video Optimization

| Metric | Target |
|--------|--------|
| 1080p bitrate | 4-6 Mbps |
| 720p bitrate | 2-3 Mbps |
| Audio | AAC 128kbps |
| Container | MP4 with faststart |
| Thumbnail | JPEG, 1280×720, < 100KB |

### Accessibility

- All GIFs/videos have descriptive `alt` text
- `prefers-reduced-motion` CSS query disables auto-playing GIFs
- Video captions (SRT/VTT) for all tutorial and product videos
- First frame of each GIF is a meaningful still (not blank)

```css
@media (prefers-reduced-motion: reduce) {
  img[src$=".gif"] {
    animation: none;
    /* Show first frame only via object-position trick or JS poster */
  }
}
```

## Dependencies

| Dependency | Purpose | Required |
|------------|---------|----------|
| Pillow | GIF frame generation | Yes |
| imageio | GIF assembly with optimization | Yes |
| ffmpeg | Video processing pipeline | Yes (for videos) |
| pygifsicle | GIF optimization/compression | Optional |
| design-tokens.json | Color/motion values | Yes |

## Implementation Priority

### Phase 1: MVP (Week 1)
- [ ] `micro-gear-spin.gif` — Loading indicator
- [ ] `micro-copper-shimmer.gif` — Section divider
- [ ] `hero-slate-ignition.gif` — Landing page hero
- [ ] `slate_media_generator.py` — Core generator class

### Phase 2: Feature Demos (Week 2)
- [ ] `demo-dashboard-live.gif` — Dashboard showcase
- [ ] `demo-gpu-spread.gif` — GPU feature visual
- [ ] `hero-agent-orbit.gif` — Agent visualization
- [ ] `hero-data-flow.gif` — Data flow strip

### Phase 3: Videos (Week 3-4)
- [ ] `intro-what-is-slate.mp4` — Product explainer
- [ ] `intro-getting-started.mp4` — Setup walkthrough
- [ ] Video overlay pipeline (copper frame + branding)
- [ ] Thumbnail auto-generation

### Phase 4: Community & Polish (Week 5+)
- [ ] Tutorial video series (4 episodes)
- [ ] Social media assets
- [ ] Discord welcome GIF
- [ ] Feature spotlight videos
- [ ] Accessibility: captions + reduced-motion support

## Success Criteria

- All hero GIFs render correctly on GitHub Pages (Chrome, Firefox, Safari)
- GIF file sizes within performance targets
- Videos load with faststart (no buffering required)
- `prefers-reduced-motion` respected across all pages
- Generator produces consistent output from design tokens
- All assets use the canonical SLATE color palette (no off-brand colors)
- README animated content renders on GitHub
- Discord welcome GIF fires on new member join
