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
import { TechTreeScene } from './scenes/TechTreeScene';
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Remove unused SLATE_TOKENS import — Aurora unified theme

// Modified: 2026-02-12T01:04:00-05:00 | Author: Gemini (Antigravity) | Change: Mobile autodetection, adaptive resolution, multi-touch
// NOTE: All AIs modifying this file must add a dated comment.

// Modified: 2026-02-12T04:30:00-05:00 | Author: Gemini (Antigravity) | Change: Refactor to SlateConsolePlugin
import { SlateConsolePlugin } from './plugins/SlateConsolePlugin';

// Initialize the Slate Console Plugin
const slateConsole = new SlateConsolePlugin('game-container');
slateConsole.start();

// Expose plugin instance globally for external control if needed
(window as any).__SLATE_CONSOLE = slateConsole;

export default slateConsole;
