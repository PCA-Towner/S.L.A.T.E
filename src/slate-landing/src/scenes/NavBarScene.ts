// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Add commercial marketing scenes to nav
// Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: Add Learn nav item for gamified learning (Spec 029)
// Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Persistent NavBar scene — scene switcher overlay
// Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Fix lifecycle re-entry + nav-switch event listener for back buttons
// Modified: 2026-02-11T23:15:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora integration — fonts, brand colors, slider-responsive theme
// Modified: 2026-02-12T01:04:00-05:00 | Author: Gemini (Antigravity) | Change: Resolution-aware scaling, mobile touch targets
// NOTE: All AIs modifying this file must add a dated comment.
import { Scene, GameObjects } from 'phaser';
import { aurora, hexToCSS, FONTS, WEIGHT, playSoundCue, SOUND_CUES } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { DASHBOARD_CONFIG } from '../config';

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
    { key: 'specs', label: 'Specs', icon: '📐', scene: 'SpecScene' },
    { key: 'dashboard', label: 'Dashboard', icon: '◫', scene: 'DashboardScene' },
    { key: 'gpu', label: 'GPU', icon: '◧', scene: 'GPUScene' },
    { key: 'workflow', label: 'Workflow', icon: '◨', scene: 'WorkflowScene' },
    { key: 'agents', label: 'Agents', icon: '⬡', scene: 'AgentMapScene' },
    { key: 'learn', label: 'Learn', icon: '📖', scene: 'LearnScene' },
];

// Resolution scale factor — base design is 1920×1080
function getRS(w: number, h: number): number {
    return Math.min(w / 1920, h / 1080);
}

export class NavBarScene extends Scene {
    private buttons: GameObjects.Container[] = [];
    private indicator!: GameObjects.Rectangle;
    private activeIdx = 0;
    private barBg!: GameObjects.Rectangle;
    private rs = 1;

    constructor() {
        super('NavBarScene');
    }

    create(): void {
        const { width, height } = this.scale;
        this.rs = getRS(width, height);
        const rs = this.rs;

        // Scale bar height with resolution, minimum 36px equivalent for touch
        const barH = Math.max(Math.round(DASHBOARD_CONFIG.NAV_BAR_HEIGHT * rs), 36);

        // Reset state for re-entry
        this.buttons = [];
        AuroraSliderBridge.wire(this, 'restart');

        // Listen for programmatic navigation
        const navHandler = (idx: number) => this.switchTo(idx);
        this.game.events.on('nav-switch', navHandler);
        this.events.once('shutdown', () => this.game.events.off('nav-switch', navHandler));
        const barY = height - barH;

        // Get active aurora brand color
        const brand = aurora.getBrandColors('slate');

        // ─── Background bar ───────────────────────────────────────
        const bgColor = aurora.getSurface();
        this.barBg = this.add.rectangle(width / 2, barY + barH / 2, width, barH, bgColor, aurora.getSurfaceAlpha())
            .setStrokeStyle(1, aurora.getBorderColor(), 0.2);
        this.barBg.setDepth(100);

        // ─── Active indicator ─────────────────────────────────────
        const marginX = Math.round(20 * rs);
        const btnW = (width - marginX * 2) / NAV_ITEMS.length;
        this.indicator = this.add.rectangle(
            0, barY + barH / 2, btnW - Math.round(10 * rs), barH - Math.round(6 * rs),
            brand.primary, 0.15,
        ).setStrokeStyle(1, brand.primary, 0.4).setDepth(101);

        // ─── Buttons ──────────────────────────────────────────────
        // Mobile optimization: Hide labels if width < 800px
        const isMobile = width < 800;
        const iconSize = isMobile ? 20 : Math.round(14 * rs);
        const labelSize = isMobile ? 0 : Math.round(8 * rs);

        // Adjust bar height for mobile touch
        if (isMobile) {
            this.barBg.setDisplaySize(width, 56);
            this.barBg.setY(height - 28);
            this.indicator.height = 4; // Slim line for mobile
            this.indicator.y = height - 2; // Bottom align indicator
        }

        for (let i = 0; i < NAV_ITEMS.length; i++) {
            const item = NAV_ITEMS[i];
            const bx = marginX + i * btnW + btnW / 2;
            const isActive = i === 0;

            // Mobile: Icon centered. Desktop: Icon + Label stack.
            const iconY = isMobile ? 0 : Math.round(-6 * rs);

            const icon = this.add.text(0, iconY, item.icon, {
                fontFamily: FONTS.BODY,
                fontSize: `${iconSize}px`,
                color: isActive ? hexToCSS(brand.primary) : aurora.getTextSecondary(),
            }).setOrigin(0.5).setDepth(102);

            let label: GameObjects.Text | null = null;
            if (!isMobile) {
                label = this.add.text(0, Math.round(10 * rs), item.label.toUpperCase(), {
                    fontFamily: FONTS.MONO,
                    fontSize: `${labelSize}px`,
                    fontStyle: WEIGHT.MEDIUM,
                    color: isActive ? aurora.getTextPrimary() : aurora.getTextSecondary(),
                    letterSpacing: Math.round(1 * rs),
                }).setOrigin(0.5).setDepth(102);
            }

            // Touch target — minimum 48px for mobile accessibility
            const hitW = Math.max(btnW, 48);
            const hitH = Math.max(barH, 48);
            const hitArea = this.add.rectangle(0, 0, hitW, hitH, 0xffffff, 0)
                .setInteractive({ useHandCursor: true })
                .setDepth(103);

            const children = label ? [icon, label, hitArea] : [icon, hitArea];
            // Mobile: Center in 56px bar (y = height - 28). Desktop: standard (y = barY + barH/2)
            const cY = isMobile ? height - 28 : barY + barH / 2;

            const container = this.add.container(bx, cY, children);
            container.setDepth(102);
            container.setData('icon', icon); // Store ref
            if (label) container.setData('label', label);

            hitArea.on('pointerdown', () => {
                playSoundCue(SOUND_CUES.CLICK);
                this.switchTo(i);
            });
            hitArea.on('pointerover', () => {
                playSoundCue(SOUND_CUES.HOVER);
                if (i !== this.activeIdx) {
                    const accentColor = aurora.getBrandColors('slate').accent;
                    icon.setColor(hexToCSS(accentColor));
                    if (label) label.setColor(hexToCSS(accentColor));
                }
            });
            hitArea.on('pointerout', () => {
                if (i !== this.activeIdx) {
                    icon.setColor(aurora.getTextSecondary());
                    if (label) label.setColor(aurora.getTextSecondary());
                }
            });

            this.buttons.push(container);
        }

        // Position indicator on first button
        this.moveIndicator(0, false);

        // ─── SLATE AURORA branding in the bar ─────────────────────
        if (!isMobile) {
            this.add.text(width - Math.round(10 * rs), barY + barH / 2, 'S.L.A.T.E. AURORA', {
                fontFamily: FONTS.MONO,
                fontSize: `${labelSize}px`,
                fontStyle: WEIGHT.MEDIUM,
                color: aurora.getTextSecondary(),
                letterSpacing: Math.round(2 * rs),
            }).setOrigin(1, 0.5).setDepth(101);
        }

        // Debounced resize handler
        let resizeTimer: ReturnType<typeof setTimeout> | null = null;
        this.scale.on('resize', () => {
            if (resizeTimer) clearTimeout(resizeTimer);
            resizeTimer = setTimeout(() => this.scene.restart(), 300);
        });
        this.events.once('shutdown', () => { if (resizeTimer) clearTimeout(resizeTimer); });
    }

    private switchTo(idx: number): void {
        if (idx === this.activeIdx) return;

        const previous = this.activeIdx;
        this.activeIdx = idx;
        const brand = aurora.getBrandColors('slate');

        // Update button styles
        for (let i = 0; i < this.buttons.length; i++) {
            const container = this.buttons[i];
            const icon = container.getData('icon') as GameObjects.Text;
            const label = container.getData('label') as GameObjects.Text | undefined;

            if (i === idx) {
                icon.setColor(hexToCSS(brand.primary));
                if (label) label.setColor(aurora.getTextPrimary());
            } else {
                icon.setColor(aurora.getTextSecondary());
                if (label) label.setColor(aurora.getTextSecondary());
            }
        }

        // Move indicator
        this.moveIndicator(idx, true);

        // Scene transition
        const target = NAV_ITEMS[idx].scene;
        const keepAlive = ['BackgroundScene', 'NavBarScene', 'AuroraBootScene'];
        const extraScenes = ['OnboardingScene', 'AchievementScene', 'FeaturesScene', 'HowItWorksScene', 'SocialProofScene'];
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
        const { width, height } = this.scale;
        const isMobile = width < 800;

        const marginX = Math.round(20 * this.rs);
        const btnW = (width - marginX * 2) / NAV_ITEMS.length;
        const targetX = marginX + idx * btnW + btnW / 2;

        if (animate) {
            this.tweens.add({
                targets: this.indicator,
                x: targetX, duration: 200,
                ease: 'Cubic.easeOut',
            });
        } else {
            this.indicator.setX(targetX);
        }

        // Ensure Y is correct if we resized
        if (isMobile) {
            this.indicator.setY(height - 2);
        }
    }
}
