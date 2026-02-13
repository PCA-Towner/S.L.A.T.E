// Modified: 2026-02-11T21:40:00-05:00 | Author: Gemini (Antigravity) | Change: Glassmorphism conversion (Spec 044)
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora rebrand — unified fonts, colors, spectrum
// Modified: 2026-02-12T01:03:00-05:00 | Author: Gemini (Antigravity) | Change: Full lesson build-out — detail panels, objectives, difficulty, responsive scaling
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 | Quest map with full lesson detail panels, resolution-aware scaling

import { Scene, GameObjects } from 'phaser';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT, FIFTH, ENGINEERING, SPACING } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { DASHBOARD_CONFIG, GLASS, MOTION } from '../config';
import { QUEST_LINES, QuestLine, QuestNode, QuestState, QuestSystem, Difficulty } from '../systems/QuestSystem';
import { XPSystem } from '../systems/XPSystem';
import { ProgressBridge } from '../systems/ProgressBridge';

interface DialogueLine {
    speaker: string;
    text: string;
    avatar: string;
}

// NPC teachers mapped to quest lines
const NPC_MAP: Record<string, { speaker: string; avatar: string }> = {
    'ql-ai': { speaker: 'Sage', avatar: '🧠' },
    'ql-prompt': { speaker: 'Whisper', avatar: '💬' },
    'ql-slate': { speaker: 'Forge', avatar: '⚙️' },
    'ql-security': { speaker: 'Guardian', avatar: '🛡️' },
};

// Aurora spectrum state colors
const STATE_COLORS: Record<QuestState, number> = {
    locked: hslToHex(sampleAurora(0.70)),  // indigo/dim
    available: FIFTH.COPPER_HOT,               // copper accent
    in_progress: hslToHex(sampleAurora(0.12)),   // amber
    complete: hslToHex(sampleAurora(0.33)),    // green
};

const DIFFICULTY_COLORS: Record<Difficulty, number> = {
    beginner: hslToHex(sampleAurora(0.33)),     // green
    intermediate: hslToHex(sampleAurora(0.12)), // amber
    advanced: hslToHex(sampleAurora(0.0)),      // red
};

const DIFFICULTY_LABELS: Record<Difficulty, string> = {
    beginner: '★ Beginner',
    intermediate: '★★ Intermediate',
    advanced: '★★★ Advanced',
};

// ─── Resolution-aware scale factor ─────────────────────────────────────────
// All HUD positions should multiply by `rs` to adapt to different resolutions.
// Base design is 1920×1080; anything larger/smaller scales proportionally.
function getResolutionScale(width: number, height: number): number {
    return Math.min(width / 1920, height / 1080);
}

export class LearnScene extends Scene {
    private hudContainer!: GameObjects.Container;
    private mapContainer!: GameObjects.Container;
    private dialogueContainer!: GameObjects.Container;
    private detailContainer!: GameObjects.Container;
    private dialogueText!: GameObjects.Text;
    private dialogueSpeaker!: GameObjects.Text;
    private dialogueAvatar!: GameObjects.Text;
    private dialogueBg!: GameObjects.Graphics;
    private isDialogueVisible = false;
    private isDetailVisible = false;

    // HUD elements
    private levelText!: GameObjects.Text;
    private xpBarFill!: GameObjects.Graphics;
    private xpBarBg!: GameObjects.Graphics;
    private badgeCountText!: GameObjects.Text;
    private xpText!: GameObjects.Text;

    private elapsed = 0;
    private nodeSprites: Map<string, GameObjects.Container> = new Map();
    private rs = 1; // resolution scale

    constructor() {
        super('LearnScene');
    }

    create(): void {
        const { width: w, height: h } = this.scale;
        this.rs = getResolutionScale(w, h);
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');

        this.nodeSprites.clear();
        this.isDialogueVisible = false;
        this.isDetailVisible = false;

        this.hudContainer = this.add.container(0, 0).setDepth(20);
        this.mapContainer = this.add.container(0, 0).setDepth(10);
        this.dialogueContainer = this.add.container(0, 0).setDepth(30).setVisible(false);
        this.detailContainer = this.add.container(0, 0).setDepth(25).setVisible(false);

        this.buildHUD(w, h);
        this.buildQuestMap(w, h);
        this.buildDialogueBox(w, h);
        this.buildBackButton(w);

        // Welcome dialogue on first visit
        const xpData = ProgressBridge.getXP();
        if (xpData.xp === 0) {
            this.time.delayedCall(500, () => {
                this.showDialogue({
                    speaker: 'SLATE', avatar: '⚡',
                    text: 'Welcome to the Quest Map. Choose a quest line to begin your journey. Each node is a lesson — click to view details, learn, and earn XP.'
                });
            });
        }
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        this.updateHUD();
        this.updateNodePulses();
    }

    // ─── HUD (resolution-scaled) ────────────────────────

    private buildHUD(w: number, h: number): void {
        const rs = this.rs;
        const hudH = Math.round(50 * rs);

        // HUD background bar (glass)
        const hudBg = this.add.graphics();
        hudBg.fillStyle(0xFFFFFF, GLASS.BG_ALPHA);
        hudBg.fillRect(0, 0, w, hudH);
        hudBg.lineStyle(1, FIFTH.COPPER_HOT, 0.15);
        hudBg.lineBetween(0, hudH, w, hudH);
        this.hudContainer.add(hudBg);

        // Level icon + text
        this.levelText = this.add.text(Math.round(20 * rs), Math.round(14 * rs), '', {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${Math.round(18 * rs)}px`, fontStyle: WEIGHT.BOLD, color: hexToCSS(FIFTH.COPPER_HOT),
        });
        this.hudContainer.add(this.levelText);

        // XP bar bg
        const barX = Math.round(130 * rs);
        const barW = Math.round(200 * rs);
        const barH = Math.round(14 * rs);
        const barY = Math.round(18 * rs);
        this.xpBarBg = this.add.graphics();
        this.xpBarBg.fillStyle(0xFFFFFF, 0.08);
        this.xpBarBg.fillRoundedRect(barX, barY, barW, barH, Math.round(7 * rs));
        this.hudContainer.add(this.xpBarBg);

        // XP bar fill
        this.xpBarFill = this.add.graphics();
        this.hudContainer.add(this.xpBarFill);

        // XP text
        this.xpText = this.add.text(barX + barW + Math.round(10 * rs), Math.round(17 * rs), '', {
            fontFamily: FONTS.MONO, fontSize: `${Math.round(12 * rs)}px`, color: aurora.getTextSecondary(),
        });
        this.hudContainer.add(this.xpText);

        // Badge count
        this.badgeCountText = this.add.text(w - Math.round(20 * rs), Math.round(14 * rs), '', {
            fontFamily: FONTS.BODY,
            fontSize: `${Math.round(16 * rs)}px`, color: hexToCSS(hslToHex(sampleAurora(0.12))),
        }).setOrigin(1, 0);
        this.hudContainer.add(this.badgeCountText);
    }

    private updateHUD(): void {
        const rs = this.rs;
        const xpData = ProgressBridge.getXP();
        const level = XPSystem.calculateLevel(xpData.xp);
        const progress = XPSystem.getLevelProgress(xpData.xp);

        this.levelText.setText(`🧙 Level ${level}`);
        this.xpText.setText(`${xpData.xp} XP`);
        this.badgeCountText.setText(`🏆 ${xpData.achievements.length} Badges`);

        // XP bar fill — aurora copper
        this.xpBarFill.clear();
        this.xpBarFill.fillStyle(FIFTH.COPPER_HOT, 0.8);
        const barX = Math.round(130 * rs);
        const barW = Math.round(200 * rs);
        const barH = Math.round(14 * rs);
        const barY = Math.round(18 * rs);
        const fillWidth = Math.max(2, barW * progress);
        this.xpBarFill.fillRoundedRect(barX, barY, fillWidth, barH, Math.round(7 * rs));
    }

    // ─── QUEST MAP ──────────────────────────────────────

    private buildQuestMap(w: number, h: number): void {
        const rs = this.rs;
        const hudH = Math.round(50 * rs);
        const startY = hudH + Math.round(SPACING.XXL * rs);
        const footerH = Math.round(60 * rs);
        const lineHeight = (h - startY - footerH) / QUEST_LINES.length;

        QUEST_LINES.forEach((ql, qlIndex) => {
            const y = startY + qlIndex * lineHeight + lineHeight / 2;
            const nodeStartX = Math.round(140 * rs);
            const nodeEndX = w - Math.round(60 * rs);
            const nodeSpacing = (nodeEndX - nodeStartX) / Math.max(1, ql.nodes.length - 1);
            const lineState = QuestSystem.getQuestLineState(ql);

            // Quest line label with description
            const labelX = Math.round(24 * rs);
            const label = this.add.text(labelX, y - Math.round(28 * rs), `${ql.icon} ${ql.title}`, {
                fontFamily: FONTS.DISPLAY,
                fontSize: `${Math.round(14 * rs)}px`, fontStyle: WEIGHT.BOLD,
                color: lineState === 'locked' ? aurora.getTextSecondary() : aurora.getTextPrimary(),
            });
            this.mapContainer.add(label);

            // Draw connector lines between nodes
            for (let i = 0; i < ql.nodes.length - 1; i++) {
                const x1 = nodeStartX + i * nodeSpacing;
                const x2 = nodeStartX + (i + 1) * nodeSpacing;
                const nodeState = QuestSystem.getNodeState(ql, ql.nodes[i], i);
                const connColor = nodeState === 'complete' ? FIFTH.COPPER_HOT : 0xFFFFFF;
                const connAlpha = nodeState === 'complete' ? 0.4 : 0.06;

                const line = this.add.graphics();
                line.lineStyle(Math.round(2 * rs), connColor, connAlpha);
                line.lineBetween(x1, y, x2, y);
                this.mapContainer.add(line);
            }

            // Draw quest nodes
            ql.nodes.forEach((node, nodeIndex) => {
                const x = ql.nodes.length === 1 ? (nodeStartX + nodeEndX) / 2 : nodeStartX + nodeIndex * nodeSpacing;
                const state = QuestSystem.getNodeState(ql, node, nodeIndex);
                this.buildQuestNode(x, y, ql, node, nodeIndex, state);
            });
        });

        // Stats footer
        const stats = QuestSystem.getOverallStats();
        const statsText = this.add.text(w / 2, h - Math.round(30 * rs), `${stats.completedNodes} / ${stats.totalNodes} nodes complete (${stats.percent}%)`, {
            fontFamily: FONTS.MONO, fontSize: `${Math.round(12 * rs)}px`, color: aurora.getTextSecondary(),
        }).setOrigin(0.5);
        this.mapContainer.add(statsText);
    }

    private buildQuestNode(x: number, y: number, ql: QuestLine, node: QuestNode, nodeIndex: number, state: QuestState): void {
        const rs = this.rs;
        const container = this.add.container(x, y);
        const circle = this.add.graphics();
        const baseRadius = node.isQuiz ? 22 : 18;
        const radius = Math.round(baseRadius * rs);

        circle.fillStyle(STATE_COLORS[state], state === 'locked' ? 0.4 : 0.9);
        circle.fillCircle(0, 0, radius);

        if (state === 'available' || state === 'in_progress') {
            circle.lineStyle(Math.round(2 * rs), FIFTH.COPPER_HOT, 0.6);
            circle.strokeCircle(0, 0, radius + Math.round(3 * rs));
        }
        if (state === 'complete') {
            circle.lineStyle(Math.round(2 * rs), STATE_COLORS.complete, 0.4);
            circle.strokeCircle(0, 0, radius + Math.round(3 * rs));
        }
        container.add(circle);

        // Icon
        const iconText = state === 'complete' ? '✓' : state === 'locked' ? '🔒' : (node.isQuiz ? '❓' : ql.icon);
        const icon = this.add.text(0, 0, iconText, { fontSize: `${Math.round((node.isQuiz ? 14 : 16) * rs)}px` }).setOrigin(0.5);
        container.add(icon);

        // Node title
        const title = this.add.text(0, radius + Math.round(SPACING.XS * rs), node.title, {
            fontFamily: FONTS.BODY, fontSize: `${Math.round(10 * rs)}px`,
            color: state === 'locked' ? aurora.getTextSecondary() : aurora.getTextPrimary(),
            align: 'center',
        }).setOrigin(0.5);
        container.add(title);

        // Duration + difficulty labels
        const metaY = radius + Math.round(SPACING.LG * rs);
        const durationLabel = this.add.text(0, metaY, `${node.durationMinutes}m · ${DIFFICULTY_LABELS[node.difficulty]}`, {
            fontFamily: FONTS.MONO, fontSize: `${Math.round(7 * rs)}px`,
            color: hexToCSS(DIFFICULTY_COLORS[node.difficulty]),
        }).setOrigin(0.5).setAlpha(state === 'locked' ? 0.3 : 0.8);
        container.add(durationLabel);

        // XP label
        if (state !== 'complete') {
            const xpLabel = this.add.text(0, metaY + Math.round(SPACING.SM * rs), `${node.xpReward} XP`, {
                fontFamily: FONTS.MONO, fontSize: `${Math.round(9 * rs)}px`,
                color: state === 'locked' ? aurora.getTextSecondary() : hexToCSS(FIFTH.COPPER_HOT),
            }).setOrigin(0.5);
            container.add(xpLabel);
        }

        this.mapContainer.add(container);
        this.nodeSprites.set(node.id, container);

        // Interactive zone — opens detail panel instead of auto-completing
        if (state !== 'locked') {
            const zone = this.add.zone(0, 0, radius * 2 + Math.round(10 * rs), radius * 2 + Math.round(10 * rs))
                .setInteractive({ useHandCursor: true });
            container.add(zone);

            zone.on('pointerover', () => {
                this.tweens.add({ targets: container, scaleX: 1.15, scaleY: 1.15, duration: 150 });
            });
            zone.on('pointerout', () => {
                this.tweens.add({ targets: container, scaleX: 1, scaleY: 1, duration: 150 });
            });
            zone.on('pointerdown', () => {
                this.onNodeClick(ql, node, nodeIndex, state);
            });
        }
    }

    private updateNodePulses(): void {
        for (const ql of QUEST_LINES) {
            for (let i = 0; i < ql.nodes.length; i++) {
                const state = QuestSystem.getNodeState(ql, ql.nodes[i], i);
                const container = this.nodeSprites.get(ql.nodes[i].id);
                if (container && state === 'available') {
                    const pulse = 1 + Math.sin(this.elapsed * 2) * 0.05;
                    container.setScale(pulse);
                }
            }
        }
    }

    // ─── NODE INTERACTION — DETAIL PANEL ────────────────

    private onNodeClick(ql: QuestLine, node: QuestNode, nodeIndex: number, state: QuestState): void {
        if (state === 'complete') {
            // Already done — show summary
            const npc = NPC_MAP[ql.id] || { speaker: 'SLATE', avatar: '⚡' };
            this.showDialogue({
                speaker: npc.speaker, avatar: npc.avatar,
                text: `You've already completed "${node.title}". Great work! ${node.xpReward} XP was awarded.`,
            });
            return;
        }

        // Show the detail panel for this lesson
        this.showDetailPanel(ql, node, nodeIndex);
    }

    private showDetailPanel(ql: QuestLine, node: QuestNode, nodeIndex: number): void {
        const { width: w, height: h } = this.scale;
        const rs = this.rs;

        // Clear previous detail
        this.detailContainer.removeAll(true);

        // Panel dimensions — centered, responsive
        const panelW = Math.min(Math.round(600 * rs), w * 0.85);
        const panelH = Math.min(Math.round(500 * rs), h * 0.75);
        const px = (w - panelW) / 2;
        const py = (h - panelH) / 2;

        // Backdrop overlay
        const overlay = this.add.graphics();
        overlay.fillStyle(0x000000, 0.6);
        overlay.fillRect(0, 0, w, h);
        overlay.setInteractive(new Phaser.Geom.Rectangle(0, 0, w, h), Phaser.Geom.Rectangle.Contains);
        this.detailContainer.add(overlay);

        // Panel glass background
        const panelBg = this.add.graphics();
        panelBg.fillStyle(aurora.getSurface(), 0.95);
        panelBg.fillRoundedRect(px, py, panelW, panelH, Math.round(12 * rs));
        panelBg.lineStyle(1, FIFTH.COPPER_HOT, 0.3);
        panelBg.strokeRoundedRect(px, py, panelW, panelH, Math.round(12 * rs));
        // Glass shine
        panelBg.fillStyle(0xFFFFFF, 0.03);
        panelBg.fillRoundedRect(px + 1, py + 1, panelW - 2, Math.round(3 * rs), { tl: 12, tr: 12, bl: 0, br: 0 });
        this.detailContainer.add(panelBg);

        let cy = py + Math.round(SPACING.XL * rs); // current y cursor

        // ── Header: icon + title ────────────────────────
        const headerIcon = this.add.text(px + Math.round(SPACING.XL * rs), cy, ql.icon, {
            fontSize: `${Math.round(28 * rs)}px`,
        });
        this.detailContainer.add(headerIcon);

        const headerTitle = this.add.text(px + Math.round(60 * rs), cy, node.title, {
            fontFamily: FONTS.DISPLAY,
            fontSize: `${Math.round(22 * rs)}px`, fontStyle: WEIGHT.BOLD,
            color: aurora.getTextPrimary(),
        });
        this.detailContainer.add(headerTitle);

        cy += Math.round(SPACING.XXXL * rs);

        // ── Meta bar: difficulty + duration + XP ────────
        const diffColor = hexToCSS(DIFFICULTY_COLORS[node.difficulty]);
        const metaText = `${DIFFICULTY_LABELS[node.difficulty]}   ·   ⏱ ${node.durationMinutes} min   ·   💎 ${node.xpReward} XP`;
        const meta = this.add.text(px + Math.round(SPACING.XL * rs), cy, metaText, {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(11 * rs)}px`,
            color: diffColor,
        });
        this.detailContainer.add(meta);

        cy += Math.round(SPACING.XXL * rs);

        // ── Separator ───────────────────────────────────
        const sep = this.add.graphics();
        sep.lineStyle(1, aurora.getBorderColor(), 0.2);
        sep.lineBetween(px + Math.round(SPACING.XL * rs), cy, px + panelW - Math.round(SPACING.XL * rs), cy);
        this.detailContainer.add(sep);

        cy += Math.round(SPACING.MD * rs);

        // ── Description ─────────────────────────────────
        const descLabel = this.add.text(px + Math.round(SPACING.XL * rs), cy, 'DESCRIPTION', {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(9 * rs)}px`,
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 2,
        });
        this.detailContainer.add(descLabel);

        cy += Math.round(SPACING.MD * rs);

        const desc = this.add.text(px + Math.round(SPACING.XL * rs), cy, node.description, {
            fontFamily: FONTS.BODY,
            fontSize: `${Math.round(13 * rs)}px`,
            color: aurora.getTextPrimary(),
            wordWrap: { width: panelW - Math.round(SPACING.HUGE * rs) },
            lineSpacing: Math.round(5 * rs),
        });
        this.detailContainer.add(desc);

        cy += desc.height + Math.round(SPACING.XL * rs);

        // ── Learning Objectives ─────────────────────────
        const objLabel = this.add.text(px + Math.round(SPACING.XL * rs), cy, 'LEARNING OBJECTIVES', {
            fontFamily: FONTS.MONO,
            fontSize: `${Math.round(9 * rs)}px`,
            color: hexToCSS(ENGINEERING.DIMENSION_COLOR),
            letterSpacing: 2,
        });
        this.detailContainer.add(objLabel);

        cy += Math.round(SPACING.MD * rs);

        for (const obj of node.objectives) {
            const bullet = this.add.text(px + Math.round(SPACING.XL * rs), cy, `▸  ${obj}`, {
                fontFamily: FONTS.BODY,
                fontSize: `${Math.round(12 * rs)}px`,
                color: aurora.getTextPrimary(),
                wordWrap: { width: panelW - Math.round(SPACING.HUGE * rs) },
            });
            this.detailContainer.add(bullet);
            cy += bullet.height + Math.round(SPACING.XS * rs);
        }

        cy += Math.round(SPACING.MD * rs);

        // ── Action buttons ──────────────────────────────
        const btnW = Math.round(160 * rs);
        const btnH = Math.round(40 * rs);
        const btnY = py + panelH - Math.round(SPACING.HUGE * rs) - btnH;

        // "Start Lesson" / "Mark Complete" button
        const isAvailable = QuestSystem.getNodeState(ql, node, nodeIndex) !== 'complete';
        if (isAvailable) {
            const startBtnBg = this.add.graphics();
            startBtnBg.fillStyle(FIFTH.COPPER_HOT, 0.8);
            startBtnBg.fillRoundedRect(px + panelW / 2 - btnW / 2, btnY, btnW, btnH, Math.round(8 * rs));
            this.detailContainer.add(startBtnBg);

            const startLabel = node.isQuiz ? '🎯 Start Quiz' : '📖 Complete Lesson';
            const startBtn = this.add.text(px + panelW / 2, btnY + btnH / 2, startLabel, {
                fontFamily: FONTS.DISPLAY,
                fontSize: `${Math.round(14 * rs)}px`, fontStyle: WEIGHT.BOLD,
                color: '#0D0D0D',
            }).setOrigin(0.5);
            this.detailContainer.add(startBtn);

            // Interactive zone over button
            const btnZone = this.add.zone(px + panelW / 2, btnY + btnH / 2, btnW, btnH)
                .setInteractive({ useHandCursor: true });
            this.detailContainer.add(btnZone);

            btnZone.on('pointerover', () => {
                startBtnBg.clear();
                startBtnBg.fillStyle(FIFTH.COPPER_NEON, 0.9);
                startBtnBg.fillRoundedRect(px + panelW / 2 - btnW / 2, btnY, btnW, btnH, Math.round(8 * rs));
            });
            btnZone.on('pointerout', () => {
                startBtnBg.clear();
                startBtnBg.fillStyle(FIFTH.COPPER_HOT, 0.8);
                startBtnBg.fillRoundedRect(px + panelW / 2 - btnW / 2, btnY, btnW, btnH, Math.round(8 * rs));
            });
            btnZone.on('pointerdown', () => {
                const awarded = QuestSystem.completeNode(ql, node);
                if (awarded > 0) {
                    XPSystem.awardXP(awarded);
                    this.showXPPopup(awarded);
                    const newAch = XPSystem.checkAchievements();
                    if (newAch.length > 0) {
                        this.time.delayedCall(500, () => {
                            this.showDialogue({
                                speaker: 'SLATE', avatar: '⚡',
                                text: `Achievement unlocked: ${newAch.map(a => `${a.icon} ${a.title}`).join(', ')}!`,
                            });
                        });
                    }
                }
                this.hideDetailPanel();
                this.rebuildMap();
            });
        }

        // Close button (X)
        const closeBtn = this.add.text(px + panelW - Math.round(SPACING.XL * rs), py + Math.round(SPACING.MD * rs), '✕', {
            fontFamily: FONTS.BODY,
            fontSize: `${Math.round(18 * rs)}px`,
            color: aurora.getTextSecondary(),
        }).setOrigin(0.5).setInteractive({ useHandCursor: true });
        this.detailContainer.add(closeBtn);

        closeBtn.on('pointerover', () => closeBtn.setColor(hexToCSS(FIFTH.COPPER_HOT)));
        closeBtn.on('pointerout', () => closeBtn.setColor(aurora.getTextSecondary()));
        closeBtn.on('pointerdown', () => this.hideDetailPanel());

        // Also close on overlay click
        overlay.on('pointerdown', () => this.hideDetailPanel());

        // Show with fade
        this.detailContainer.setVisible(true).setAlpha(0);
        this.isDetailVisible = true;
        this.tweens.add({ targets: this.detailContainer, alpha: 1, duration: 200 });
    }

    private hideDetailPanel(): void {
        this.isDetailVisible = false;
        this.tweens.add({
            targets: this.detailContainer, alpha: 0, duration: 150,
            onComplete: () => {
                this.detailContainer.setVisible(false);
                this.detailContainer.removeAll(true);
            },
        });
    }

    private showXPPopup(amount: number): void {
        const { width } = this.scale;
        const rs = this.rs;
        const greenCSS = hexToCSS(hslToHex(sampleAurora(0.33)));
        const popup = this.add.text(width / 2, Math.round(60 * rs), `+${amount} XP`, {
            fontFamily: FONTS.DISPLAY, fontSize: `${Math.round(24 * rs)}px`, fontStyle: WEIGHT.BOLD,
            color: greenCSS, stroke: '#0D0D0D', strokeThickness: Math.round(3 * rs),
        }).setOrigin(0.5).setDepth(50);

        this.tweens.add({
            targets: popup, y: Math.round(30 * rs), alpha: 0, duration: 1200, ease: 'Sine.easeOut',
            onComplete: () => popup.destroy(),
        });
    }

    private rebuildMap(): void {
        this.mapContainer.removeAll(true);
        this.nodeSprites.clear();
        const { width, height } = this.scale;
        this.buildQuestMap(width, height);
    }

    // ─── DIALOGUE BOX ───────────────────────────────────

    private buildDialogueBox(w: number, h: number): void {
        const rs = this.rs;
        this.dialogueBg = this.add.graphics();
        this.dialogueBg.fillStyle(0xFFFFFF, GLASS.BG_ALPHA);
        this.dialogueBg.fillRoundedRect(w * 0.05, h * 0.72, w * 0.9, h * 0.22, Math.round(14 * rs));
        this.dialogueBg.lineStyle(1, FIFTH.COPPER_HOT, 0.25);
        this.dialogueBg.strokeRoundedRect(w * 0.05, h * 0.72, w * 0.9, h * 0.22, Math.round(14 * rs));
        this.dialogueBg.fillStyle(0xFFFFFF, GLASS.SHINE_ALPHA);
        this.dialogueBg.fillRoundedRect(w * 0.05 + 1, h * 0.72 + 1, w * 0.9 - 2, Math.round(2 * rs), { tl: 14, tr: 14, bl: 0, br: 0 });
        this.dialogueContainer.add(this.dialogueBg);

        this.dialogueAvatar = this.add.text(w * 0.08, h * 0.75, '', { fontSize: `${Math.round(28 * rs)}px` });
        this.dialogueContainer.add(this.dialogueAvatar);

        this.dialogueSpeaker = this.add.text(w * 0.12, h * 0.75, '', {
            fontFamily: FONTS.DISPLAY, fontSize: `${Math.round(14 * rs)}px`, fontStyle: WEIGHT.BOLD,
            color: hexToCSS(FIFTH.COPPER_HOT),
        });
        this.dialogueContainer.add(this.dialogueSpeaker);

        this.dialogueText = this.add.text(w * 0.08, h * 0.80, '', {
            fontFamily: FONTS.BODY, fontSize: `${Math.round(14 * rs)}px`, color: aurora.getTextPrimary(),
            wordWrap: { width: w * 0.84 }, lineSpacing: Math.round(5 * rs),
        });
        this.dialogueContainer.add(this.dialogueText);

        const hint = this.add.text(w * 0.92, h * 0.91, '▸ Click to continue', {
            fontFamily: FONTS.BODY, fontSize: `${Math.round(11 * rs)}px`, color: aurora.getTextSecondary(),
        }).setOrigin(1, 0.5);
        this.dialogueContainer.add(hint);
    }

    private showDialogue(line: DialogueLine): void {
        this.dialogueAvatar.setText(line.avatar);
        this.dialogueSpeaker.setText(line.speaker);
        this.isDialogueVisible = true;

        this.dialogueText.setText('');
        let idx = 0;
        this.time.addEvent({
            delay: 25, repeat: line.text.length - 1,
            callback: () => { idx++; this.dialogueText.setText(line.text.substring(0, idx)); },
        });

        this.dialogueContainer.setVisible(true);
        this.dialogueContainer.setAlpha(0);
        this.tweens.add({ targets: this.dialogueContainer, alpha: 1, duration: 300 });

        // Click to dismiss
        this.input.once('pointerdown', () => {
            if (this.isDialogueVisible) {
                this.hideDialogue();
            }
        });
    }

    private hideDialogue(): void {
        this.isDialogueVisible = false;
        this.tweens.add({
            targets: this.dialogueContainer, alpha: 0, duration: 200,
            onComplete: () => this.dialogueContainer.setVisible(false),
        });
    }

    // ─── NAVIGATION ─────────────────────────────────────

    private buildBackButton(w: number): void {
        const rs = this.rs;
        const btn = this.add.text(w - Math.round(30 * rs), Math.round(60 * rs), '🏆', { fontSize: `${Math.round(24 * rs)}px` })
            .setOrigin(0.5).setDepth(25).setInteractive({ useHandCursor: true });

        btn.on('pointerover', () => btn.setScale(1.2));
        btn.on('pointerout', () => btn.setScale(1));
        btn.on('pointerdown', () => { this.scene.start('AchievementScene'); });

        this.add.text(w - Math.round(30 * rs), Math.round(82 * rs), 'Achievements', {
            fontFamily: FONTS.BODY, fontSize: `${Math.round(9 * rs)}px`, color: aurora.getTextSecondary(),
        }).setOrigin(0.5).setDepth(25);
    }
}
