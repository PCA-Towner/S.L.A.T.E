// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Add commercial marketing scenes to nav
// Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: Add Learn nav item for gamified learning (Spec 029)
// Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Persistent NavBar scene — scene switcher overlay
// Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Fix lifecycle re-entry + nav-switch event listener for back buttons
// NOTE: All AIs modifying this file must add a dated comment.
import { Scene, GameObjects } from 'phaser';
import { SLATE_TOKENS, DASHBOARD_CONFIG } from '../config';

interface NavItem {
    key: string;
    label: string;
    icon: string;
    scene: string;
}

const NAV_ITEMS: NavItem[] = [
    { key: 'home', label: 'Home', icon: '⌂', scene: 'HeroScene' },
    { key: 'features', label: 'Features', icon: '✦', scene: 'FeaturesScene' },
    { key: 'how', label: 'How', icon: '⚙', scene: 'HowItWorksScene' },
    { key: 'community', label: 'Community', icon: '◉', scene: 'SocialProofScene' },
    { key: 'dashboard', label: 'Dashboard', icon: '◫', scene: 'DashboardScene' },
    { key: 'gpu', label: 'GPU', icon: '◧', scene: 'GPUScene' },
    { key: 'workflow', label: 'Workflow', icon: '◨', scene: 'WorkflowScene' },
    { key: 'agents', label: 'Agents', icon: '⬡', scene: 'AgentMapScene' },
    { key: 'learn', label: 'Learn', icon: '📖', scene: 'LearnScene' },
];

export class NavBarScene extends Scene {
    private buttons: GameObjects.Container[] = [];
    private indicator!: GameObjects.Rectangle;
    private activeIdx = 0;
    private barBg!: GameObjects.Rectangle;

    constructor() {
        super('NavBarScene');
    }

    create(): void {
        const { width, height } = this.scale;
        const barH = DASHBOARD_CONFIG.NAV_BAR_HEIGHT;

        // Reset state for re-entry (resize restart)
        this.buttons = [];

        // Listen for programmatic navigation from content scenes (back buttons)
        const navHandler = (idx: number) => this.switchTo(idx);
        this.game.events.on('nav-switch', navHandler);
        this.events.once('shutdown', () => this.game.events.off('nav-switch', navHandler));
        const barY = height - barH;

        // ─── Background bar ────────────────────────────────────────────
        this.barBg = this.add.rectangle(width / 2, barY + barH / 2, width, barH, 0x070D15, 0.95)
            .setStrokeStyle(1, SLATE_TOKENS.BLUEPRINT_GRID, 0.2);
        this.barBg.setDepth(100);

        // ─── Active indicator ──────────────────────────────────────────
        const btnW = (width - 40) / NAV_ITEMS.length;
        this.indicator = this.add.rectangle(0, barY + barH / 2, btnW - 10, barH - 6, SLATE_TOKENS.COPPER_PRIMARY, 0.15)
            .setStrokeStyle(1, SLATE_TOKENS.COPPER_PRIMARY, 0.4)
            .setDepth(101);

        // ─── Buttons ───────────────────────────────────────────────────
        for (let i = 0; i < NAV_ITEMS.length; i++) {
            const item = NAV_ITEMS[i];
            const bx = 20 + i * btnW + btnW / 2;

            const icon = this.add.text(0, -6, item.icon, {
                fontFamily: '"Segoe UI Symbol", "Segoe UI", sans-serif',
                fontSize: '14px',
                color: i === 0 ? '#B85A3C' : '#6B7280',
            }).setOrigin(0.5).setDepth(102);

            const label = this.add.text(0, 10, item.label.toUpperCase(), {
                fontFamily: '"Courier New", monospace',
                fontSize: '8px',
                color: i === 0 ? '#E7E0D8' : '#4B5563',
                letterSpacing: 1,
            }).setOrigin(0.5).setDepth(102);

            const hitArea = this.add.rectangle(0, 0, btnW - 4, barH, 0xffffff, 0)
                .setInteractive({ useHandCursor: true })
                .setDepth(103);

            const container = this.add.container(bx, barY + barH / 2, [icon, label, hitArea]);
            container.setDepth(102);

            hitArea.on('pointerdown', () => this.switchTo(i));
            hitArea.on('pointerover', () => {
                if (i !== this.activeIdx) {
                    icon.setColor('#98C1D9');
                    label.setColor('#98C1D9');
                }
            });
            hitArea.on('pointerout', () => {
                if (i !== this.activeIdx) {
                    icon.setColor('#6B7280');
                    label.setColor('#4B5563');
                }
            });

            this.buttons.push(container);
        }

        // Position indicator on first button
        this.moveIndicator(0, false);

        // ─── SLATE branding in the bar ─────────────────────────────────
        this.add.text(width - 10, barY + barH / 2, 'S.L.A.T.E.', {
            fontFamily: '"Courier New", monospace',
            fontSize: '8px', color: '#2A2622', letterSpacing: 2,
        }).setOrigin(1, 0.5).setDepth(101);

        // Listen for resize
        this.scale.on('resize', () => this.scene.restart());
    }

    private switchTo(idx: number): void {
        if (idx === this.activeIdx) return;

        const previous = this.activeIdx;
        this.activeIdx = idx;

        // Update button styles
        for (let i = 0; i < this.buttons.length; i++) {
            const container = this.buttons[i];
            const icon = container.list[0] as GameObjects.Text;
            const label = container.list[1] as GameObjects.Text;
            if (i === idx) {
                icon.setColor('#B85A3C');
                label.setColor('#E7E0D8');
            } else {
                icon.setColor('#6B7280');
                label.setColor('#4B5563');
            }
        }

        // Move indicator with tween
        this.moveIndicator(idx, true);

        // Scene transition
        const target = NAV_ITEMS[idx].scene;
        const prev = NAV_ITEMS[previous].scene;

        // Stop all content scenes, keep BackgroundScene + NavBarScene running
        const keepAlive = ['BackgroundScene', 'NavBarScene', 'BootScene'];
        const extraScenes = ['OnboardingScene', 'AchievementScene', 'FeaturesScene', 'HowItWorksScene', 'SocialProofScene']; // Extra scenes not in NAV_ITEMS
        for (const item of NAV_ITEMS) {
            if (!keepAlive.includes(item.scene) && this.scene.isActive(item.scene)) {
                this.scene.stop(item.scene);
            }
        }
        for (const s of extraScenes) {
            if (this.scene.isActive(s)) this.scene.stop(s);
        }

        this.scene.launch(target);
        this.scene.bringToTop('NavBarScene');
    }

    private moveIndicator(idx: number, animate: boolean): void {
        const { width } = this.scale;
        const btnW = (width - 40) / NAV_ITEMS.length;
        const targetX = 20 + idx * btnW + btnW / 2;

        if (animate) {
            this.tweens.add({
                targets: this.indicator,
                x: targetX,
                duration: 200,
                ease: 'Cubic.easeOut',
            });
        } else {
            this.indicator.setX(targetX);
        }
    }
}
