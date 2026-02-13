import Phaser from 'phaser';
import { AuroraBootScene } from '../scenes/AuroraBootScene';
import { BackgroundScene } from '../scenes/BackgroundScene';
import { AgentMapScene } from '../scenes/AgentMapScene';
import { HeroScene } from '../scenes/HeroScene';
import { DashboardScene } from '../scenes/DashboardScene';
import { GPUScene } from '../scenes/GPUScene';
import { WorkflowScene } from '../scenes/WorkflowScene';
import { NavBarScene } from '../scenes/NavBarScene';
import { OnboardingScene } from '../scenes/OnboardingScene';
import { LearnScene } from '../scenes/LearnScene';
import { AchievementScene } from '../scenes/AchievementScene';
import { FeaturesScene } from '../scenes/FeaturesScene';
import { HowItWorksScene } from '../scenes/HowItWorksScene';
import { SocialProofScene } from '../scenes/SocialProofScene';
import { SpecScene } from '../scenes/SpecScene';
import { TechTreeScene } from '../scenes/TechTreeScene';

/**
 * SLATE CONSOLE PLUGIN
 * 
 * Wraps the Phaser game instance to provide an isolated "Slate Console" 
 * that can be embedded in the brochure site.
 */
export class SlateConsolePlugin {
    private game: Phaser.Game | null = null;
    private config: Phaser.Types.Core.GameConfig;

    constructor(parent: string | HTMLElement) {
        // Device autodetection
        const mobileUA = /Android|iPhone|iPad|iPod|webOS|BlackBerry|Opera Mini|IEMobile/i.test(navigator.userAgent);
        const smallScreen = window.innerWidth < 768 || window.innerHeight < 600;
        const isMobile = mobileUA && smallScreen;
        const dpr = window.devicePixelRatio || 1;

        const maxW = isMobile ? 1920 : 3840;
        const maxH = isMobile ? 1080 : 2160;
        const nativeWidth = Math.min(window.innerWidth * dpr, maxW);
        const nativeHeight = Math.min(window.innerHeight * dpr, maxH);

        this.config = {
            type: Phaser.WEBGL,
            parent: parent,
            width: nativeWidth,
            height: nativeHeight,
            transparent: false,
            backgroundColor: 0x000000,
            scale: {
                mode: Phaser.Scale.RESIZE,
                autoCenter: Phaser.Scale.CENTER_BOTH,
            },
            scene: [
                AuroraBootScene,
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
                TechTreeScene,
            ],
            fps: {
                target: isMobile ? 60 : 0,
                forceSetTimeOut: false,
                smoothStep: false,
            },
            render: {
                antialias: !isMobile,
                pixelArt: false,
                roundPixels: false,
                desynchronized: true,
                powerPreference: 'high-performance',
                batchSize: isMobile ? 4096 : 8192,
                maxLights: isMobile ? 8 : 16,
                maxTextures: isMobile ? 8 : 16,
            },
            input: {
                activePointers: isMobile ? 4 : 2,
                touch: { capture: true },
            },
            audio: {
                disableWebAudio: false,
            },
        };
    }

    /**
     * Initialize and start the Slate Console.
     */
    public start(): void {
        if (!this.game) {
            this.game = new Phaser.Game(this.config);
            this.handleBootSkip();

            // Expose for debugging
            (window as any).__SLATE_GAME = this.game;
        }
    }

    /**
     * Stop the console and destroy the game instance.
     */
    public stop(): void {
        if (this.game) {
            this.game.destroy(true);
            this.game = null;
        }
    }

    /**
     * Check for session boot skip logic.
     */
    private handleBootSkip(): void {
        let hasBooted = false;
        try { hasBooted = sessionStorage.getItem('aurora-booted') === '1'; } catch { /* private browsing */ }

        if (hasBooted && this.game) {
            this.game.events.once('ready', () => {
                this.game?.scene.stop('AuroraBootScene');
                this.game?.scene.start('BackgroundScene');
                this.game?.scene.start('HeroScene'); // Landing page logic
                this.game?.scene.start('NavBarScene');
            });
        }
    }

    /**
     * Switch context to the Dashboard (Simulated Console).
     */
    public showConsole(): void {
        if (!this.game) return;
        // Stop brochure scenes
        this.game.scene.stop('HeroScene');
        this.game.scene.stop('FeaturesScene');
        this.game.scene.stop('HowItWorksScene');
        this.game.scene.stop('SocialProofScene');

        // Start dashboard scenes
        this.game.scene.start('DashboardScene');
        // Ensure others like AgentMap/GPU are managed by Dashboard or Nav
    }

    /**
     * Switch context to the Landing Page (Brochure).
     */
    public showBrochure(): void {
        if (!this.game) return;
        this.game.scene.stop('DashboardScene');
        this.game.scene.start('HeroScene');
    }
}
