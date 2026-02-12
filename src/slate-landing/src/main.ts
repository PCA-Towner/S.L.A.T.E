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
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Remove unused SLATE_TOKENS import — Aurora unified theme

// ─── Performance: detect native resolution ─────────────────────────────────
const dpr = window.devicePixelRatio || 1;
const nativeWidth = Math.min(window.innerWidth * dpr, 3840);   // Cap at 4K
const nativeHeight = Math.min(window.innerHeight * dpr, 2160);

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.WEBGL,   // Force WebGL for GPU acceleration
    parent: 'game-container',
    width: nativeWidth,
    height: nativeHeight,
    transparent: false,
    backgroundColor: 0x000000, // Pure black — Aurora theme
    scale: {
        mode: Phaser.Scale.FIT,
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
    ],
    fps: {
        // Uncapped — let the GPU run at maximum (200+ on modern hardware)
        target: 0,
        forceSetTimeOut: false,
        smoothStep: false,
    },
    render: {
        antialias: true,
        pixelArt: false,
        roundPixels: false,
        // WebGL performance settings
        desynchronized: true,       // Reduce input latency
        powerPreference: 'high-performance',  // Request discrete GPU
        batchSize: 8192,            // Larger batch = fewer draw calls
        maxLights: 16,
        maxTextures: 16,
    },
    input: {
        activePointers: 2,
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
