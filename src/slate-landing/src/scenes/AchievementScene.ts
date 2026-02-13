// Modified: 2026-02-11T21:40:00-05:00 | Author: Gemini (Antigravity) | Change: Glassmorphism conversion — all cards use GlassCardFactory
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora unified theme — replace SLATE_TOKENS, Cascadia Code, Inter
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 | 9 achievements with locked/unlocked states and animated unlock effects
// Spec 044 | Full glassmorphism: translucent cards, jewel highlights, copper→gold gradient XP bar

import { Scene, GameObjects } from 'phaser';
import { DASHBOARD_CONFIG, MOTION } from '../config';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT, FIFTH, ENGINEERING } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { XPSystem, ACHIEVEMENTS } from '../systems/XPSystem';
import { ProgressBridge } from '../systems/ProgressBridge';
import { QuestSystem } from '../systems/QuestSystem';
import { GlassCardFactory } from '../ui/GlassCardFactory';

export class AchievementScene extends Scene {
    constructor() {
        super('AchievementScene');
    }

    create(): void {
        const { width, height } = this.scale;
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');

        const xpData = ProgressBridge.getXP();
        const level = XPSystem.calculateLevel(xpData.xp);
        const progress = XPSystem.getLevelProgress(xpData.xp);
        const stats = QuestSystem.getOverallStats();

        // ── Section header ─────────────────────────────────
        const label = this.add.text(width / 2, height * 0.03, 'YOUR PROGRESS', {
            fontFamily: FONTS.MONO,
            fontSize: '11px',
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 6,
        }).setOrigin(0.5).setAlpha(0);

        this.add.text(width / 2, height * 0.08, '🏆 Achievements', {
            fontFamily: FONTS.DISPLAY,
            fontSize: '28px', fontStyle: WEIGHT.BOLD, color: hexToCSS(FIFTH.COPPER_HOT),
        }).setOrigin(0.5).setAlpha(0);

        // ── PLAYER PROFILE CARD (Glass) ─────────────────────
        const cardW = Math.min(400, width * 0.7);
        const cardY = height * 0.18;
        const profileCard = GlassCardFactory.create(this, {
            x: width / 2, y: cardY,
            width: cardW, height: 100,
            radius: 14,
            accentColor: FIFTH.COPPER_HOT,
            interactive: false,
        });
        profileCard.animateIn(200);

        // Level badge
        const levelText = this.add.text(-cardW / 2 + 20, -20, `🧙 Level ${level}`, {
            fontFamily: FONTS.DISPLAY,
            fontSize: '22px', fontStyle: WEIGHT.BOLD, color: hexToCSS(FIFTH.COPPER_HOT),
        });
        profileCard.container.add(levelText);

        // XP text
        const xpText = this.add.text(cardW / 2 - 20, -20, `${xpData.xp} XP`, {
            fontFamily: FONTS.MONO,
            fontSize: '15px', color: hexToCSS(hslToHex(sampleAurora(0.55))),
        }).setOrigin(1, 0);
        profileCard.container.add(xpText);

        // XP progress bar (copper → gold gradient feel)
        const barX = -cardW / 2 + 20;
        const barY = 18;
        const barW = cardW - 40;

        const barBg = this.add.graphics();
        barBg.fillStyle(aurora.getSurface(), 0.3);
        barBg.fillRoundedRect(barX, barY, barW, 14, 7);
        profileCard.container.add(barBg);

        const barFill = this.add.graphics();
        barFill.fillStyle(FIFTH.COPPER_HOT, 0.85);
        const fillW = Math.max(4, barW * progress);
        barFill.fillRoundedRect(barX, barY, fillW, 14, 7);
        profileCard.container.add(barFill);

        // Gold highlight at tip of progress bar
        if (fillW > 10) {
            const tipGlow = this.add.graphics();
            tipGlow.fillStyle(hslToHex(sampleAurora(0.12)), 0.6);
            tipGlow.fillCircle(barX + fillW - 3, barY + 7, 4);
            profileCard.container.add(tipGlow);
        }

        const nextXP = XPSystem.getXPForNextLevel(xpData.xp);
        const levelLabel = nextXP > 0
            ? `${nextXP} XP to level ${level + 1}`
            : 'Max level!';
        const nextText = this.add.text(0, barY + 20, levelLabel, {
            fontFamily: FONTS.MONO,
            fontSize: '10px', color: aurora.getTextSecondary(),
        }).setOrigin(0.5);
        profileCard.container.add(nextText);

        // Quest stats
        const statsText = this.add.text(0, barY + 34, `Quests: ${stats.completedNodes}/${stats.totalNodes} (${stats.percent}%)`, {
            fontFamily: FONTS.MONO,
            fontSize: '10px', color: aurora.getTextSecondary(),
        }).setOrigin(0.5);
        profileCard.container.add(statsText);

        // ── ACHIEVEMENT GRID (Glass cards) ────────────────────
        const gridStartY = height * 0.38;
        const allAch = XPSystem.getAllAchievements();
        const cols = Math.min(3, Math.floor((width - 40) / 160));
        const cellW = 145;
        const cellH = 110;

        allAch.forEach((ach, i) => {
            const col = i % cols;
            const row = Math.floor(i / cols);
            const x = width / 2 + (col - (cols - 1) / 2) * (cellW + 12);
            const y = gridStartY + row * (cellH + 12);

            // Achievement glass card
            const achColor = ach.unlocked ? hslToHex(sampleAurora(0.33)) : aurora.getSurface();
            const badge = GlassCardFactory.create(this, {
                x, y: y + cellH / 2,
                width: cellW, height: cellH,
                radius: 10,
                accentColor: achColor,
                interactive: ach.unlocked,
            });
            badge.animateIn(400 + i * MOTION.STAGGER.NORMAL);

            // Icon
            const iconSize = ach.unlocked ? '28px' : '22px';
            const iconAlpha = ach.unlocked ? 1 : 0.3;
            const icon = this.add.text(0, -cellH * 0.2, ach.unlocked ? ach.icon : '🔒', {
                fontSize: iconSize,
            }).setOrigin(0.5).setAlpha(iconAlpha);
            badge.container.add(icon);

            // Title
            const title = this.add.text(0, cellH * 0.08, ach.title, {
                fontFamily: FONTS.BODY,
                fontSize: '12px', fontStyle: WEIGHT.BOLD,
                color: ach.unlocked ? aurora.getTextPrimary() : aurora.getTextSecondary(),
            }).setOrigin(0.5);
            badge.container.add(title);

            // Description
            const desc = this.add.text(0, cellH * 0.28, ach.description, {
                fontFamily: FONTS.BODY,
                fontSize: '9px',
                color: aurora.getTextSecondary(),
                align: 'center',
                wordWrap: { width: cellW - 20 },
            }).setOrigin(0.5);
            badge.container.add(desc);

            // Unlock scale animation for newly acquired
            if (ach.unlocked) {
                icon.setScale(0);
                this.tweens.add({
                    targets: icon,
                    scale: 1,
                    duration: 400,
                    delay: 400 + i * 100,
                    ease: 'Back.easeOut',
                });
            }
        });

        // ── NAVIGATION ─────────────────────────────────
        const backBtn = this.add.text(30, height - 30, '← Back to Quest Map', {
            fontFamily: FONTS.BODY,
            fontSize: '13px', color: hexToCSS(hslToHex(sampleAurora(0.55))),
        }).setInteractive({ useHandCursor: true }).setDepth(20);

        backBtn.on('pointerover', () => backBtn.setColor(hexToCSS(FIFTH.COPPER_HOT)));
        backBtn.on('pointerout', () => backBtn.setColor(hexToCSS(hslToHex(sampleAurora(0.55)))));
        backBtn.on('pointerdown', () => this.scene.start('LearnScene'));

        // Reset progress (dev only)
        const resetBtn = this.add.text(width - 30, height - 30, '⟲ Reset', {
            fontFamily: FONTS.MONO,
            fontSize: '10px', color: aurora.getTextSecondary(),
        }).setOrigin(1, 0.5).setInteractive({ useHandCursor: true }).setDepth(20);

        resetBtn.on('pointerdown', () => {
            localStorage.removeItem('slate_learn_progress');
            localStorage.removeItem('slate_learn_xp');
            localStorage.removeItem('slate_onboard_state');
            this.scene.start('OnboardingScene');
        });

        // ── Staggered header animations ─────────────────
        this.tweens.add({ targets: label, alpha: 0.7, duration: MOTION.DURATION.REVEAL, delay: 100 });
        const heading = this.children.list[1]; // The heading text
        if (heading) {
            this.tweens.add({ targets: heading, alpha: 1, duration: MOTION.DURATION.REVEAL, delay: 200 });
        }
    }
}
