// Modified: 2026-02-11T21:40:00-05:00 | Author: Gemini (Antigravity) | Change: Glassmorphism conversion (Spec 044)
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora rebrand — unified fonts, colors, spectrum
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 | Isometric-style quest map with 4 quest lines, NPC dialogue, and in-game lesson panels

import { Scene, GameObjects } from 'phaser';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT, FIFTH, ENGINEERING } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { DASHBOARD_CONFIG, GLASS, MOTION } from '../config';
import { QUEST_LINES, QuestLine, QuestNode, QuestState, QuestSystem } from '../systems/QuestSystem';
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

export class LearnScene extends Scene {
    private hudContainer!: GameObjects.Container;
    private mapContainer!: GameObjects.Container;
    private dialogueContainer!: GameObjects.Container;
    private dialogueText!: GameObjects.Text;
    private dialogueSpeaker!: GameObjects.Text;
    private dialogueAvatar!: GameObjects.Text;
    private dialogueBg!: GameObjects.Graphics;
    private isDialogueVisible = false;

    // HUD elements
    private levelText!: GameObjects.Text;
    private xpBarFill!: GameObjects.Graphics;
    private xpBarBg!: GameObjects.Graphics;
    private badgeCountText!: GameObjects.Text;
    private xpText!: GameObjects.Text;

    private elapsed = 0;
    private nodeSprites: Map<string, GameObjects.Container> = new Map();

    constructor() {
        super('LearnScene');
    }

    create(): void {
        const { width, height } = this.scale;
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this);

        this.nodeSprites.clear();
        this.isDialogueVisible = false;

        this.hudContainer = this.add.container(0, 0).setDepth(20);
        this.mapContainer = this.add.container(0, 0).setDepth(10);
        this.dialogueContainer = this.add.container(0, 0).setDepth(30).setVisible(false);

        this.buildHUD(width, height);
        this.buildQuestMap(width, height);
        this.buildDialogueBox(width, height);
        this.buildBackButton(width);

        // Welcome dialogue on first visit
        const xpData = ProgressBridge.getXP();
        if (xpData.xp === 0 || xpData.firstLogin === new Date().toISOString().split('T')[0]) {
            this.time.delayedCall(500, () => {
                this.showDialogue({
                    speaker: 'SLATE', avatar: '⚡',
                    text: 'Welcome to the Quest Map. Choose a quest line to begin your journey. Each node is a lesson — complete them to earn XP and unlock badges.'
                });
            });
        }
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        this.updateHUD();
        this.updateNodePulses();
    }

    // ─── HUD ────────────────────────────────────────────

    private buildHUD(w: number, h: number): void {
        // HUD background bar (glass)
        const hudBg = this.add.graphics();
        hudBg.fillStyle(0xFFFFFF, GLASS.BG_ALPHA);
        hudBg.fillRect(0, 0, w, 50);
        hudBg.lineStyle(1, FIFTH.COPPER_HOT, 0.15);
        hudBg.lineBetween(0, 50, w, 50);
        this.hudContainer.add(hudBg);

        // Level icon + text
        this.levelText = this.add.text(20, 14, '', {
            fontFamily: FONTS.DISPLAY,
            fontSize: '18px', fontStyle: WEIGHT.BOLD, color: hexToCSS(FIFTH.COPPER_HOT),
        });
        this.hudContainer.add(this.levelText);

        // XP bar bg
        this.xpBarBg = this.add.graphics();
        this.xpBarBg.fillStyle(0xFFFFFF, 0.08);
        this.xpBarBg.fillRoundedRect(130, 18, 200, 14, 7);
        this.hudContainer.add(this.xpBarBg);

        // XP bar fill
        this.xpBarFill = this.add.graphics();
        this.hudContainer.add(this.xpBarFill);

        // XP text
        this.xpText = this.add.text(340, 17, '', {
            fontFamily: FONTS.MONO, fontSize: '12px', color: aurora.getTextSecondary(),
        });
        this.hudContainer.add(this.xpText);

        // Badge count
        this.badgeCountText = this.add.text(w - 20, 14, '', {
            fontFamily: FONTS.BODY,
            fontSize: '16px', color: hexToCSS(hslToHex(sampleAurora(0.12))),
        }).setOrigin(1, 0);
        this.hudContainer.add(this.badgeCountText);
    }

    private updateHUD(): void {
        const xpData = ProgressBridge.getXP();
        const level = XPSystem.calculateLevel(xpData.xp);
        const progress = XPSystem.getLevelProgress(xpData.xp);

        this.levelText.setText(`🧙 Level ${level}`);
        this.xpText.setText(`${xpData.xp} XP`);
        this.badgeCountText.setText(`🏆 ${xpData.achievements.length} Badges`);

        // XP bar fill — aurora copper
        this.xpBarFill.clear();
        this.xpBarFill.fillStyle(FIFTH.COPPER_HOT, 0.8);
        const fillWidth = Math.max(2, 200 * progress);
        this.xpBarFill.fillRoundedRect(130, 18, fillWidth, 14, 7);
    }

    // ─── QUEST MAP ──────────────────────────────────────

    private buildQuestMap(w: number, h: number): void {
        const startY = 80;
        const lineHeight = (h - startY - 120) / QUEST_LINES.length;

        QUEST_LINES.forEach((ql, qlIndex) => {
            const y = startY + qlIndex * lineHeight + lineHeight / 2;
            const nodeSpacing = (w - 200) / (ql.nodes.length + 1);
            const lineState = QuestSystem.getQuestLineState(ql);

            // Quest line label
            const label = this.add.text(30, y - 24, `${ql.icon} ${ql.title}`, {
                fontFamily: FONTS.DISPLAY,
                fontSize: '14px', fontStyle: WEIGHT.BOLD,
                color: lineState === 'locked' ? aurora.getTextSecondary() : aurora.getTextPrimary(),
            });
            this.mapContainer.add(label);

            // Draw connector lines
            for (let i = 0; i < ql.nodes.length - 1; i++) {
                const x1 = 140 + i * nodeSpacing;
                const x2 = 140 + (i + 1) * nodeSpacing;
                const nodeState = QuestSystem.getNodeState(ql, ql.nodes[i], i);
                const connColor = nodeState === 'complete' ? FIFTH.COPPER_HOT : 0xFFFFFF;
                const connAlpha = nodeState === 'complete' ? 0.4 : 0.06;

                const line = this.add.graphics();
                line.lineStyle(2, connColor, connAlpha);
                line.lineBetween(x1, y, x2, y);
                this.mapContainer.add(line);
            }

            // Draw quest nodes
            ql.nodes.forEach((node, nodeIndex) => {
                const x = 140 + nodeIndex * nodeSpacing;
                const state = QuestSystem.getNodeState(ql, node, nodeIndex);
                this.buildQuestNode(x, y, ql, node, nodeIndex, state);
            });
        });

        // Stats footer
        const stats = QuestSystem.getOverallStats();
        const statsText = this.add.text(w / 2, h - 40, `${stats.completedNodes} / ${stats.totalNodes} nodes complete (${stats.percent}%)`, {
            fontFamily: FONTS.MONO, fontSize: '12px', color: aurora.getTextSecondary(),
        }).setOrigin(0.5);
        this.mapContainer.add(statsText);
    }

    private buildQuestNode(x: number, y: number, ql: QuestLine, node: QuestNode, nodeIndex: number, state: QuestState): void {
        const container = this.add.container(x, y);
        const circle = this.add.graphics();
        const radius = node.isQuiz ? 22 : 18;

        circle.fillStyle(STATE_COLORS[state], state === 'locked' ? 0.4 : 0.9);
        circle.fillCircle(0, 0, radius);

        if (state === 'available' || state === 'in_progress') {
            circle.lineStyle(2, FIFTH.COPPER_HOT, 0.6);
            circle.strokeCircle(0, 0, radius + 3);
        }
        if (state === 'complete') {
            circle.lineStyle(2, STATE_COLORS.complete, 0.4);
            circle.strokeCircle(0, 0, radius + 3);
        }
        container.add(circle);

        // Icon
        const iconText = state === 'complete' ? '✓' : state === 'locked' ? '🔒' : (node.isQuiz ? '❓' : ql.icon);
        const icon = this.add.text(0, 0, iconText, { fontSize: node.isQuiz ? '14px' : '16px' }).setOrigin(0.5);
        container.add(icon);

        // Node title
        const title = this.add.text(0, radius + 10, node.title, {
            fontFamily: FONTS.BODY, fontSize: '10px',
            color: state === 'locked' ? aurora.getTextSecondary() : aurora.getTextPrimary(),
            align: 'center',
        }).setOrigin(0.5);
        container.add(title);

        // XP label
        if (state !== 'complete') {
            const xpLabel = this.add.text(0, radius + 24, `${node.xpReward} XP`, {
                fontFamily: FONTS.MONO, fontSize: '9px',
                color: state === 'locked' ? aurora.getTextSecondary() : hexToCSS(FIFTH.COPPER_HOT),
            }).setOrigin(0.5);
            container.add(xpLabel);
        }

        this.mapContainer.add(container);
        this.nodeSprites.set(node.id, container);

        // Interactive zone
        if (state === 'available' || state === 'in_progress') {
            const zone = this.add.zone(0, 0, radius * 2 + 10, radius * 2 + 10)
                .setInteractive({ useHandCursor: true });
            container.add(zone);

            zone.on('pointerover', () => {
                this.tweens.add({ targets: container, scaleX: 1.15, scaleY: 1.15, duration: 150 });
            });
            zone.on('pointerout', () => {
                this.tweens.add({ targets: container, scaleX: 1, scaleY: 1, duration: 150 });
            });
            zone.on('pointerdown', () => {
                this.onNodeClick(ql, node, nodeIndex);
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

    // ─── NODE INTERACTION ───────────────────────────────

    private onNodeClick(ql: QuestLine, node: QuestNode, nodeIndex: number): void {
        const npc = NPC_MAP[ql.id] || { speaker: 'SLATE', avatar: '⚡' };

        if (node.isQuiz) {
            this.showDialogue({
                speaker: npc.speaker, avatar: npc.avatar,
                text: `Challenge time! "${node.title}" — test your knowledge. Visit the learn center to take this quiz and earn ${node.xpReward} XP.`,
            });
        } else {
            this.showDialogue({
                speaker: npc.speaker, avatar: npc.avatar,
                text: `Quest node "${node.title}" — ready to learn? Completing this section awards ${node.xpReward} XP. Click ✓ in the dialogue to mark complete.`,
            });
        }

        this.input.once('pointerdown', () => {
            if (this.isDialogueVisible) {
                const awarded = QuestSystem.completeNode(ql, node);
                if (awarded > 0) {
                    XPSystem.awardXP(awarded);
                    this.showXPPopup(awarded);
                    const newAch = XPSystem.checkAchievements();
                    if (newAch.length > 0) {
                        this.time.delayedCall(800, () => {
                            this.showDialogue({
                                speaker: 'SLATE', avatar: '⚡',
                                text: `Achievement unlocked: ${newAch.map(a => `${a.icon} ${a.title}`).join(', ')}!`,
                            });
                        });
                    }
                }
                this.hideDialogue();
                this.rebuildMap();
            }
        });
    }

    private showXPPopup(amount: number): void {
        const { width } = this.scale;
        const greenCSS = hexToCSS(hslToHex(sampleAurora(0.33)));
        const popup = this.add.text(width / 2, 60, `+${amount} XP`, {
            fontFamily: FONTS.DISPLAY, fontSize: '24px', fontStyle: WEIGHT.BOLD,
            color: greenCSS, stroke: '#0D0D0D', strokeThickness: 3,
        }).setOrigin(0.5).setDepth(50);

        this.tweens.add({
            targets: popup, y: 30, alpha: 0, duration: 1200, ease: 'Sine.easeOut',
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
        this.dialogueBg = this.add.graphics();
        this.dialogueBg.fillStyle(0xFFFFFF, GLASS.BG_ALPHA);
        this.dialogueBg.fillRoundedRect(w * 0.05, h * 0.72, w * 0.9, h * 0.22, 14);
        this.dialogueBg.lineStyle(1, FIFTH.COPPER_HOT, 0.25);
        this.dialogueBg.strokeRoundedRect(w * 0.05, h * 0.72, w * 0.9, h * 0.22, 14);
        this.dialogueBg.fillStyle(0xFFFFFF, GLASS.SHINE_ALPHA);
        this.dialogueBg.fillRoundedRect(w * 0.05 + 1, h * 0.72 + 1, w * 0.9 - 2, 2, { tl: 14, tr: 14, bl: 0, br: 0 });
        this.dialogueContainer.add(this.dialogueBg);

        this.dialogueAvatar = this.add.text(w * 0.08, h * 0.75, '', { fontSize: '28px' });
        this.dialogueContainer.add(this.dialogueAvatar);

        this.dialogueSpeaker = this.add.text(w * 0.12, h * 0.75, '', {
            fontFamily: FONTS.DISPLAY, fontSize: '14px', fontStyle: WEIGHT.BOLD,
            color: hexToCSS(FIFTH.COPPER_HOT),
        });
        this.dialogueContainer.add(this.dialogueSpeaker);

        this.dialogueText = this.add.text(w * 0.08, h * 0.80, '', {
            fontFamily: FONTS.BODY, fontSize: '14px', color: aurora.getTextPrimary(),
            wordWrap: { width: w * 0.84 }, lineSpacing: 5,
        });
        this.dialogueContainer.add(this.dialogueText);

        const hint = this.add.text(w * 0.92, h * 0.91, '▸ Click to continue', {
            fontFamily: FONTS.BODY, fontSize: '11px', color: aurora.getTextSecondary(),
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
        const btn = this.add.text(w - 30, 60, '🏆', { fontSize: '24px' })
            .setOrigin(0.5).setDepth(25).setInteractive({ useHandCursor: true });

        btn.on('pointerover', () => btn.setScale(1.2));
        btn.on('pointerout', () => btn.setScale(1));
        btn.on('pointerdown', () => { this.scene.start('AchievementScene'); });

        this.add.text(w - 30, 82, 'Achievements', {
            fontFamily: FONTS.BODY, fontSize: '9px', color: aurora.getTextSecondary(),
        }).setOrigin(0.5).setDepth(25);
    }
}
