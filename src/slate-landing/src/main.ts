// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Register commercial marketing scenes (Spec 044)
// Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: Register gamified learning scenes (Spec 029)
// Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Register all dashboard scenes + NavBar, boot into dashboard mode
// NOTE: All AIs modifying this file must add a dated comment.
// All visual rendering done via Phaser. Full dashboard UI — no HTML overlays.

import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene';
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
import { SLATE_TOKENS, LANDING_CONFIG } from './config';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    parent: 'game-container',
    width: LANDING_CONFIG.CANVAS_WIDTH,
    height: LANDING_CONFIG.CANVAS_HEIGHT,
    transparent: false,
    backgroundColor: SLATE_TOKENS.BLUEPRINT_BG,
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH,
    },
    scene: [
        BootScene,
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
        target: 60,
        forceSetTimeOut: false
    },
    render: {
        antialias: true,
        pixelArt: false,
        roundPixels: false,
    },
    input: {
        activePointers: 2
    }
};

const game = new Phaser.Game(config);

export default game;
