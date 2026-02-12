// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Create SocialProofScene — GitHub stats + community
// NOTE: All AIs modifying this file must add a dated comment.
// ─── SocialProofScene ─────────────────────────────────────────────────────
// Spec 032 Section 4: "WHO USES IT" — Social proof + progress
// Target: Mirror neuron system (imitation) + Zeigarnik (open loop)

import { Scene } from 'phaser';
import { SLATE_TOKENS, COMMERCIAL_CONFIG, DASHBOARD_CONFIG, MOTION } from '../config';
import { GlassCardFactory } from '../ui/GlassCardFactory';

interface GitHubData {
    stars: number;
    forks: number;
    watchers: number;
    open_issues: number;
}

export class SocialProofScene extends Scene {
    private elapsed = 0;

    constructor() {
        super('SocialProofScene');
    }

    create(): void {
        const { width, height } = this.scale;
        const cx = width * 0.5;

        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 7, 13, 26);

        // ── Section header ─────────────────────────────────────
        const label = this.add.text(cx, height * 0.04, 'BUILT IN THE OPEN', {
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: '11px',
            color: '#B87333',
            letterSpacing: 6,
        }).setOrigin(0.5).setAlpha(0);

        const heading = this.add.text(cx, height * 0.10, 'Growing Every Day.', {
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: '32px',
            fontStyle: 'bold',
            color: '#E8E2DE',
            align: 'center',
        }).setOrigin(0.5).setAlpha(0);

        // ── GitHub stats cards (fetched from API) ──────────────
        const statsY = height * 0.30;
        const defaultStats = [
            { icon: '⭐', title: 'Stars', desc: 'Loading...', color: SLATE_TOKENS.WATCHMAKER_GOLD },
            { icon: '🍴', title: 'Forks', desc: 'Loading...', color: SLATE_TOKENS.WATCHMAKER_COPPER },
            { icon: '👁', title: 'Watchers', desc: 'Loading...', color: SLATE_TOKENS.JEWEL_SAPPHIRE },
            { icon: '📋', title: 'Open Issues', desc: 'Loading...', color: SLATE_TOKENS.JEWEL_EMERALD },
        ];

        const statCards = GlassCardFactory.createRow(this, defaultStats, statsY, 200, 120, 24);

        // Fetch live data
        this.fetchGitHubStats(statCards);

        // ── Tech Tree Progress ─────────────────────────────────
        const progressY = height * 0.55;

        // Progress panel (glass)
        const panel = GlassCardFactory.createPanel(this, cx, progressY, Math.min(700, width * 0.6), 160, SLATE_TOKENS.WATCHMAKER_BRASS);
        panel.animateIn(800);

        // Progress bar inside panel
        const barWidth = Math.min(600, width * 0.5);
        const barX = cx - barWidth / 2;
        const barY = progressY - 15;
        const completed = 28;
        const total = 43;
        const progress = completed / total;

        // Bar background
        const barBg = this.add.graphics();
        barBg.fillStyle(SLATE_TOKENS.STONE_MID_BLUE_GRAY, 0.3);
        barBg.fillRoundedRect(barX, barY, barWidth, 12, 6);

        // Bar fill (animated)
        const barFill = this.add.graphics();
        barFill.fillStyle(SLATE_TOKENS.WATCHMAKER_COPPER, 0.8);
        barFill.fillRoundedRect(barX, barY, 0, 12, 6);

        // Animate fill
        this.tweens.addCounter({
            from: 0,
            to: barWidth * progress,
            duration: 1500,
            delay: 1200,
            ease: MOTION.EASING.DECELERATE,
            onUpdate: (tween) => {
                const val = tween.getValue() ?? 0;
                barFill.clear();
                barFill.fillStyle(SLATE_TOKENS.WATCHMAKER_COPPER, 0.8);
                barFill.fillRoundedRect(barX, barY, val, 12, 6);
            },
        });

        // Progress label
        const progressLabel = this.add.text(cx, progressY - 40, 'SPECIFICATIONS PROGRESS', {
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: '11px',
            color: '#B87333',
            letterSpacing: 4,
        }).setOrigin(0.5).setAlpha(0);

        const progressCount = this.add.text(cx, progressY + 20, `${completed} of ${total} specs complete`, {
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: '14px',
            color: '#CAC4BF',
        }).setOrigin(0.5).setAlpha(0);

        const progressPct = this.add.text(cx + barWidth / 2 + 30, barY + 6, `${Math.round(progress * 100)}%`, {
            fontFamily: '"Cascadia Code", monospace',
            fontSize: '12px',
            color: '#B87333',
        }).setOrigin(0, 0.5).setAlpha(0);

        // ── Community CTA ──────────────────────────────────────
        const ctaY = height * 0.78;

        const ctaText = this.add.text(cx, ctaY, 'Start with a blank slate.\nEnd with something extraordinary.', {
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: '22px',
            fontStyle: 'bold',
            color: '#E8E2DE',
            align: 'center',
            lineSpacing: 8,
        }).setOrigin(0.5).setAlpha(0);

        const ctaSub = this.add.text(cx, ctaY + 50, 'Built by AI. For developers who build with AI.', {
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: '13px',
            color: '#9CA3AF',
        }).setOrigin(0.5).setAlpha(0);

        // ── CTA buttons ────────────────────────────────────────
        GlassCardFactory.createButton(this, cx - 110, ctaY + 90, '⭐ Star on GitHub', SLATE_TOKENS.WATCHMAKER_COPPER, () => {
            window.open(`https://github.com/${COMMERCIAL_CONFIG.GITHUB_REPO}`, '_blank');
        });

        GlassCardFactory.createButton(this, cx + 110, ctaY + 90, '🚀 Fork & Build', SLATE_TOKENS.JEWEL_EMERALD, () => {
            window.open(`https://github.com/${COMMERCIAL_CONFIG.GITHUB_REPO}/fork`, '_blank');
        });

        // ── Animations ─────────────────────────────────────────
        this.tweens.add({ targets: label, alpha: 0.7, duration: MOTION.DURATION.REVEAL, delay: 200 });
        this.tweens.add({ targets: heading, alpha: 1, duration: MOTION.DURATION.REVEAL, delay: 400 });
        this.tweens.add({ targets: progressLabel, alpha: 0.6, duration: MOTION.DURATION.SLOW, delay: 1000 });
        this.tweens.add({ targets: progressCount, alpha: 0.7, duration: MOTION.DURATION.SLOW, delay: 1400 });
        this.tweens.add({ targets: progressPct, alpha: 0.8, duration: MOTION.DURATION.SLOW, delay: 1600 });
        this.tweens.add({ targets: ctaText, alpha: 1, duration: MOTION.DURATION.REVEAL, delay: 1800 });
        this.tweens.add({ targets: ctaSub, alpha: 0.6, duration: MOTION.DURATION.SLOW, delay: 2000 });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
    }

    // ── GitHub API fetch ───────────────────────────────────────
    private async fetchGitHubStats(cards: import('../ui/GlassCardFactory').GlassCardResult[]): Promise<void> {
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 5000);
            const resp = await fetch(COMMERCIAL_CONFIG.GITHUB_API, { signal: controller.signal });
            clearTimeout(timeoutId);

            if (resp.ok) {
                const data: GitHubData = await resp.json();
                this.updateStatCard(cards[0], data.stars.toLocaleString());
                this.updateStatCard(cards[1], data.forks.toLocaleString());
                this.updateStatCard(cards[2], data.watchers.toLocaleString());
                this.updateStatCard(cards[3], data.open_issues.toLocaleString());
            }
        } catch {
            // Fallback
            this.updateStatCard(cards[0], '—');
            this.updateStatCard(cards[1], '—');
            this.updateStatCard(cards[2], '—');
            this.updateStatCard(cards[3], '—');
        }
    }

    private updateStatCard(card: import('../ui/GlassCardFactory').GlassCardResult, value: string): void {
        // Find the desc text in the container and update it
        const children = card.container.list;
        for (const child of children) {
            if (child instanceof Phaser.GameObjects.Text) {
                const text = child as Phaser.GameObjects.Text;
                if (text.text === 'Loading...') {
                    text.setText(value);
                    text.setColor('#E8E2DE');
                    text.setFontSize(20);
                    text.setFontStyle('bold');
                    break;
                }
            }
        }
    }
}
