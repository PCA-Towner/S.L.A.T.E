// Modified: 2026-02-12T03:05:00-05:00 | Author: Gemini (Antigravity) | Change: Register SpecScene — theory + benchmarks
// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Register commercial marketing scenes (Spec 044)
// Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: Register gamified learning scenes (Spec 029)
// Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Register all dashboard scenes + NavBar, boot into dashboard mode
// Modified: 2026-02-11T23:02:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora rebrand — AuroraBootScene, 4K native, uncapped FPS, WebGL perf
// NOTE: All AIs modifying this file must add a dated comment.
// All visual rendering done via Phaser. Full dashboard UI — no HTML overlays.
// PERFORMANCE: 4K native resolution, uncapped FPS (200+), WebGL optimized.

import Phaser from 'phaser';
import { AuroraBootScene } from './scenes/AuroraBootScene';
import { BackgroundScene } from './scenes/BackgroundScene';
import { AgentMapScene } from './scenes/AgentMapScene';
import { HeroScene } from './scenes/HeroScene';
import { DashboardScene } from './scenes/DashboardScene';
import { GPUScene } from './scenes/GPUScene';
import { WorkflowScene } from './scenes/WorkflowScene';
import { NavBarScene } from './scenes/NavBarScene';
import { OnboardingScene } from './scenes/OnboardingScene';
import { LearnScene } from './scenes/LearnScene';
import { AchievementScene } from './scenes/AchievementScene';
import { FeaturesScene } from './scenes/FeaturesScene';
import { HowItWorksScene } from './scenes/HowItWorksScene';
import { SocialProofScene } from './scenes/SocialProofScene';
import { SpecScene } from './scenes/SpecScene';
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Remove unused SLATE_TOKENS import — Aurora unified theme

// Modified: 2026-02-12T01:04:00-05:00 | Author: Gemini (Antigravity) | Change: Mobile autodetection, adaptive resolution, multi-touch
// NOTE: All AIs modifying this file must add a dated comment.

// ─── Device autodetection ───────────────────────────────────────────────────
// Mobile = must be a phone/tablet user agent AND small screen.
// Touchscreen desktops stay full-power (uncapped FPS, full AA).
const mobileUA = /Android|iPhone|iPad|iPod|webOS|BlackBerry|Opera Mini|IEMobile/i.test(navigator.userAgent);
const smallScreen = window.innerWidth < 768 || window.innerHeight < 600;
const isMobile = mobileUA && smallScreen;
const dpr = window.devicePixelRatio || 1;

// Mobile: cap at 1080p to avoid GPU overload on phones/tablets
// Desktop: allow up to 4K for crisp rendering
const maxW = isMobile ? 1920 : 3840;
const maxH = isMobile ? 1080 : 2160;
const nativeWidth = Math.min(window.innerWidth * dpr, maxW);
const nativeHeight = Math.min(window.innerHeight * dpr, maxH);

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.WEBGL,   // Force WebGL for GPU acceleration
    parent: 'game-container',
    width: nativeWidth,
    height: nativeHeight,
    transparent: false,
    backgroundColor: 0x000000, // Pure black — Aurora theme
    scale: {
        mode: Phaser.Scale.RESIZE,       // Canvas tracks browser viewport size
        autoCenter: Phaser.Scale.CENTER_BOTH,
    },
    scene: [
        AuroraBootScene,  // Boot first — animated power-up sequence
        BackgroundScene,
        DashboardScene,
        GPUScene,
        WorkflowScene,
        AgentMapScene,
        HeroScene,
        NavBarScene,
        FeaturesScene,
        HowItWorksScene,
        SocialProofScene,
        OnboardingScene,
        LearnScene,
        AchievementScene,
        SpecScene,
    ],
    fps: {
        // Uncapped on desktop; cap at 60 on mobile for battery
        target: isMobile ? 60 : 0,
        forceSetTimeOut: false,
        smoothStep: false,
    },
    render: {
        antialias: !isMobile,  // Disable AA on mobile for perf
        pixelArt: false,
        roundPixels: false,
        // WebGL performance settings
        desynchronized: true,       // Reduce input latency
        powerPreference: 'high-performance',  // Request discrete GPU
        batchSize: isMobile ? 4096 : 8192,   // Smaller batch on mobile
        maxLights: isMobile ? 8 : 16,
        maxTextures: isMobile ? 8 : 16,
    },
    input: {
        // Multi-touch: 4 pointers for gestures (pinch, swipe, etc.)
        activePointers: isMobile ? 4 : 2,
        touch: { capture: true },
    },
    // Disable audio context creation until needed (perf)
    audio: {
        disableWebAudio: false,
    },
};

const game = new Phaser.Game(config);

// ─── Session-aware boot skip ───────────────────────────────────────────────
// First visit: full 7s cinematic Aurora boot
// Subsequent refreshes in same session: skip straight to main
let hasBooted = false;
try { hasBooted = sessionStorage.getItem('aurora-booted') === '1'; } catch { /* private browsing */ }

if (hasBooted) {
    // Skip boot → go straight to main scenes
    game.events.once('ready', () => {
        // Stop the boot scene that auto-starts (first in scene list)
        game.scene.stop('AuroraBootScene');
        game.scene.start('BackgroundScene');
        game.scene.start('HeroScene');
        game.scene.start('NavBarScene');
    });
}

// Expose for debugging
(window as any).__SLATE_GAME = game;

export default game;
