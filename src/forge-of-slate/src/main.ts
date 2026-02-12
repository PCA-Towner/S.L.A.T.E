// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Unified Phaser site — ALL GitHub Pages served by this app
// The entire public site is ONE Phaser application with hash routing.

import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene';
import { PreloadScene } from './scenes/PreloadScene';
import { LandingScene } from './scenes/LandingScene';
import { AboutScene } from './scenes/AboutScene';
import { BrandScene } from './scenes/BrandScene';
import { LearnScene } from './scenes/LearnScene';
import { HubScene } from './scenes/HubScene';
import { WorkflowScene } from './scenes/WorkflowScene';
import { AgentScene } from './scenes/AgentScene';
import { TechTreeScene } from './scenes/TechTreeScene';
import { InferenceScene } from './scenes/InferenceScene';
import { AnalyticsScene } from './scenes/AnalyticsScene';
import { ControlPanelScene } from './scenes/ControlPanelScene';
import { WorkflowMLPlugin } from './plugins/WorkflowMLPlugin';
import { SLATE, HASH_ROUTES } from './config';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    parent: 'dashboard-container',
    width: SLATE.CANVAS_WIDTH,
    height: SLATE.CANVAS_HEIGHT,
    backgroundColor: SLATE.COLOR.BLUEPRINT_BG,
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH,
    },
    scene: [
        BootScene,
        PreloadScene,
        // Public scenes
        LandingScene,
        AboutScene,
        BrandScene,
        LearnScene,
        // Dashboard scenes
        HubScene,
        WorkflowScene,
        AgentScene,
        TechTreeScene,
        InferenceScene,
        AnalyticsScene,
        ControlPanelScene,
    ],
    plugins: {
        global: [
            { key: 'WorkflowMLPlugin', plugin: WorkflowMLPlugin, start: true, mapping: 'workflowML' }
        ]
    },
    fps: {
        target: SLATE.TARGET_FPS,
        forceSetTimeOut: false,
    },
    render: {
        antialias: true,
        pixelArt: false,
        roundPixels: false,
        transparent: false,
    },
    input: {
        activePointers: 2,
    },
};

const game = new Phaser.Game(config);

// ── Hash Router ───────────────────────────────────────────────────────────
// Enables deep linking: #hub, #workflow, #about, #brand, #learn, etc.
function resolveStartScene(): string {
    const hash = window.location.hash.replace('#', '').toLowerCase();
    return HASH_ROUTES[hash] || 'LandingScene';
}

// After boot+preload, route to the correct scene based on URL hash
game.events.once('ready', () => {
    // The BootScene → PreloadScene chain will read this from registry
    game.registry.set('startScene', resolveStartScene());
});

// Listen for hash changes (browser back/forward)
window.addEventListener('hashchange', () => {
    const targetScene = resolveStartScene();
    const currentScenes = game.scene.getScenes(true);
    if (currentScenes.length > 0) {
        const current = currentScenes[0];
        if (current.scene.key !== targetScene) {
            current.cameras.main.fadeOut(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
            current.cameras.main.once('camerafadeoutcomplete', () => {
                current.scene.start(targetScene);
            });
        }
    }
});

export default game;
