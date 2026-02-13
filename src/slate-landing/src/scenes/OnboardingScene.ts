// Modified: 2026-02-11T21:40:00-05:00 | Author: Gemini (Antigravity) | Change: Glassmorphism conversion (Spec 044)
// Modified: 2026-02-11T23:35:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora unified theme — all fonts/colors/tokens
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 | Condensed from Spec 025's 12 phases into 5 interactive Phaser phases
// Spec 044 | Glass dialogue box, translucent background, copper accents

import { Scene, GameObjects } from 'phaser';
import { DASHBOARD_CONFIG, GLASS, MOTION } from '../config';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT, FIFTH, ENGINEERING } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { ProgressBridge } from '../systems/ProgressBridge';
import { XPSystem } from '../systems/XPSystem';

interface DialogueLine {
    speaker: string;
    text: string;
    avatar: string;
    typeSpeed: number;
    autoAdvance: number; // 0 = click
}

const PHASE_DIALOGUE: DialogueLine[][] = [
    // Phase 1: AWAKENING
    [
        { speaker: 'SLATE', text: 'Initializing S.L.A.T.E...', avatar: '⚡', typeSpeed: 40, autoAdvance: 2000 },
        { speaker: 'SLATE', text: 'Synchronized Living Architecture for Transformation and Evolution', avatar: '⚡', typeSpeed: 30, autoAdvance: 2500 },
        { speaker: 'SLATE', text: 'Welcome. Your AI orchestration system is powering up.', avatar: '⚡', typeSpeed: 25, autoAdvance: 0 },
    ],
    // Phase 2: DISCOVERY
    [
        { speaker: 'SLATE', text: 'Scanning your system capabilities...', avatar: '⚡', typeSpeed: 30, autoAdvance: 1500 },
        { speaker: 'SLATE', text: 'GPU detected. CPU threads mapped. Storage analyzed.', avatar: '⚡', typeSpeed: 25, autoAdvance: 2000 },
        { speaker: 'SLATE', text: 'System profile generated. You have excellent hardware.', avatar: '⚡', typeSpeed: 25, autoAdvance: 0 },
    ],
    // Phase 3: IDENTITY
    [
        { speaker: 'SLATE', text: 'How will you use SLATE?', avatar: '⚡', typeSpeed: 30, autoAdvance: 0 },
    ],
    // Phase 4: SYSTEMS
    [
        { speaker: 'SLATE', text: 'Choose which systems to activate. Each one adds new capabilities.', avatar: '⚡', typeSpeed: 25, autoAdvance: 0 },
    ],
    // Phase 5: LAUNCH
    [
        { speaker: 'SLATE', text: 'All systems configured. Your SLATE is ready.', avatar: '⚡', typeSpeed: 25, autoAdvance: 2000 },
        { speaker: 'SLATE', text: 'Welcome aboard. Let the quest begin.', avatar: '⚡', typeSpeed: 25, autoAdvance: 0 },
    ],
];

const IDENTITY_CHOICES = [
    { id: 'developer', label: 'Developer', desc: 'Contribute to SLATE core', icon: '💻' },
    { id: 'explorer', label: 'Explorer', desc: 'Learn and experiment with AI', icon: '🔭' },
    { id: 'builder', label: 'Builder', desc: 'Build projects powered by SLATE', icon: '🏗️' },
];

const SYSTEM_TOGGLES = [
    { id: 'ai', label: 'Local AI', icon: '🧠', desc: 'Ollama inference' },
    { id: 'gpu', label: 'GPU Compute', icon: '⚡', desc: 'CUDA acceleration' },
    { id: 'agents', label: 'Agent Framework', icon: '🤖', desc: 'Multi-agent orchestration' },
    { id: 'runner', label: 'CI/CD Runner', icon: '📦', desc: 'GitHub Actions' },
    { id: 'dashboard', label: 'Dashboard', icon: '📊', desc: 'System monitoring' },
    { id: 'docker', label: 'Containers', icon: '🐳', desc: 'Docker services' },
];

export class OnboardingScene extends Scene {
    private currentPhase = 0;
    private dialogueIndex = 0;
    private dialogueText!: GameObjects.Text;
    private speakerText!: GameObjects.Text;
    private avatarText!: GameObjects.Text;
    private dialogueBg!: GameObjects.Graphics;
    private phaseIndicator!: GameObjects.Text;
    private continueHint!: GameObjects.Text;
    private isTyping = false;
    private typeTimer?: Phaser.Time.TimerEvent;
    private interactiveContainer!: GameObjects.Container;
    private selectedIdentity = '';
    private activeSystems: string[] = ['ai', 'agents', 'dashboard'];

    // Progress bar elements
    private scanBars: GameObjects.Graphics[] = [];
    private logoText!: GameObjects.Text;

    constructor() {
        super('OnboardingScene');
    }

    create(): void {
        const { width, height } = this.scale;
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');

        // Reset state for re-entry
        this.scanBars = [];
        this.dialogueIndex = 0;
        this.isTyping = false;
        this.selectedIdentity = '';
        this.activeSystems = ['ai', 'agents', 'dashboard'];
        if (this.typeTimer) { this.typeTimer.destroy(); this.typeTimer = undefined; }

        // Check if already completed
        const onboard = ProgressBridge.getOnboard();
        if (onboard.completed) {
            this.scene.start('LearnScene');
            return;
        }
        this.currentPhase = onboard.currentPhase;

        // Background overlay (translucent — Spec 044 glassmorphism)
        this.add.rectangle(width / 2, height / 2, width, height, 0x0D1B2A, 0.85).setDepth(0);

        // SLATE Logo (animated)
        this.logoText = this.add.text(width / 2, height * 0.08, 'S.L.A.T.E.', {
            fontFamily: FONTS.DISPLAY,
            fontSize: '48px',
            fontStyle: WEIGHT.BOLD,
            color: hexToCSS(FIFTH.COPPER_HOT),
            stroke: '#0D0D0D',
            strokeThickness: 3,
        }).setOrigin(0.5).setAlpha(0).setDepth(10);

        // Phase indicator
        this.phaseIndicator = this.add.text(width / 2, height * 0.16, '', {
            fontFamily: FONTS.BODY,
            fontSize: '14px',
            color: aurora.getTextSecondary(),
        }).setOrigin(0.5).setDepth(10);

        // Dialogue box background
        this.dialogueBg = this.add.graphics().setDepth(10);
        this.drawDialogueBox(width, height);

        // Speaker + Avatar
        this.avatarText = this.add.text(width * 0.08, height * 0.72, '', {
            fontSize: '32px',
        }).setDepth(11);

        this.speakerText = this.add.text(width * 0.13, height * 0.72, '', {
            fontFamily: FONTS.DISPLAY,
            fontSize: '16px',
            fontStyle: WEIGHT.BOLD,
            color: hexToCSS(FIFTH.COPPER_HOT),
        }).setDepth(11);

        // Dialogue text
        this.dialogueText = this.add.text(width * 0.08, height * 0.78, '', {
            fontFamily: FONTS.BODY,
            fontSize: '16px',
            color: aurora.getTextPrimary(),
            wordWrap: { width: width * 0.84 },
            lineSpacing: 6,
        }).setDepth(11);

        // Continue hint
        this.continueHint = this.add.text(width * 0.92, height * 0.92, '▸ Click to continue', {
            fontFamily: FONTS.BODY,
            fontSize: '12px',
            color: aurora.getTextSecondary(),
        }).setOrigin(1, 0.5).setDepth(11).setAlpha(0);

        // Interactive container for choices
        this.interactiveContainer = this.add.container(0, 0).setDepth(12);

        // Click handler
        this.input.on('pointerdown', () => this.handleClick());

        // Start animation
        this.tweens.add({
            targets: this.logoText,
            alpha: 1,
            duration: 800,
            ease: 'Sine.easeOut',
            onComplete: () => this.startPhase(this.currentPhase),
        });
    }

    private drawDialogueBox(w: number, h: number): void {
        this.dialogueBg.clear();
        // Glass dialogue box (Spec 044: translucent, border-only definition)
        this.dialogueBg.fillStyle(0xFFFFFF, GLASS.BG_ALPHA);
        this.dialogueBg.fillRoundedRect(w * 0.05, h * 0.68, w * 0.9, h * 0.28, 14);
        this.dialogueBg.lineStyle(1, FIFTH.COPPER_HOT, 0.25);
        this.dialogueBg.strokeRoundedRect(w * 0.05, h * 0.68, w * 0.9, h * 0.28, 14);
        // Top edge shine
        this.dialogueBg.fillStyle(0xFFFFFF, GLASS.SHINE_ALPHA);
        this.dialogueBg.fillRoundedRect(w * 0.05 + 1, h * 0.68 + 1, w * 0.9 - 2, 2, { tl: 14, tr: 14, bl: 0, br: 0 });
    }

    private startPhase(phase: number): void {
        this.currentPhase = phase;
        this.dialogueIndex = 0;
        this.interactiveContainer.removeAll(true);

        // Update phase indicators
        const dots = Array.from({ length: 5 }, (_, i) =>
            i < phase ? '●' : i === phase ? '◐' : '○'
        ).join(' ');
        this.phaseIndicator.setText(`${dots}  Phase ${phase + 1} of 5`);

        // Save progress
        const onboard = ProgressBridge.getOnboard();
        onboard.currentPhase = phase;
        ProgressBridge.saveOnboard(onboard);

        // Build phase-specific interactive elements
        if (phase === 1) this.buildScanBars();
        if (phase === 2) this.buildIdentityCards();
        if (phase === 3) this.buildSystemToggles();
        if (phase === 4) this.buildLaunchCelebration();

        // Start dialogue
        this.showDialogue(PHASE_DIALOGUE[phase][0]);
    }

    private showDialogue(line: DialogueLine): void {
        this.isTyping = true;
        this.continueHint.setAlpha(0);
        this.avatarText.setText(line.avatar);
        this.speakerText.setText(line.speaker);
        this.dialogueText.setText('');

        // Typewriter effect
        let charIndex = 0;
        if (this.typeTimer) this.typeTimer.destroy();
        this.typeTimer = this.time.addEvent({
            delay: line.typeSpeed,
            repeat: line.text.length - 1,
            callback: () => {
                charIndex++;
                this.dialogueText.setText(line.text.substring(0, charIndex));
                if (charIndex >= line.text.length) {
                    this.isTyping = false;
                    if (line.autoAdvance > 0) {
                        this.time.delayedCall(line.autoAdvance, () => this.advanceDialogue());
                    } else {
                        this.tweens.add({ targets: this.continueHint, alpha: 0.6, duration: 400 });
                    }
                }
            },
        });
    }

    private handleClick(): void {
        if (this.isTyping) {
            // Skip typewriter — show full text immediately
            if (this.typeTimer) this.typeTimer.destroy();
            const line = PHASE_DIALOGUE[this.currentPhase][this.dialogueIndex];
            this.dialogueText.setText(line.text);
            this.isTyping = false;
            if (line.autoAdvance > 0) {
                this.time.delayedCall(line.autoAdvance, () => this.advanceDialogue());
            } else {
                this.tweens.add({ targets: this.continueHint, alpha: 0.6, duration: 400 });
            }
        } else {
            this.advanceDialogue();
        }
    }

    private advanceDialogue(): void {
        const phaseLines = PHASE_DIALOGUE[this.currentPhase];
        this.dialogueIndex++;

        if (this.dialogueIndex < phaseLines.length) {
            this.showDialogue(phaseLines[this.dialogueIndex]);
        } else {
            // Phase complete — move to next
            this.nextPhase();
        }
    }

    private nextPhase(): void {
        if (this.currentPhase >= 4) {
            // Onboarding complete
            const onboard = ProgressBridge.getOnboard();
            onboard.completed = true;
            onboard.identity = this.selectedIdentity || 'explorer';
            onboard.activeSystems = this.activeSystems;
            ProgressBridge.saveOnboard(onboard);

            // Award XP
            XPSystem.awardXP(300); // 25 per phase (5 phases) + 175 bonus

            // Transition to learn scene
            this.cameras.main.fadeOut(600, 13, 27, 42);
            this.time.delayedCall(700, () => {
                this.scene.start('LearnScene');
            });
        } else {
            this.startPhase(this.currentPhase + 1);
        }
    }

    // --- Phase-specific interactive elements ---

    private buildScanBars(): void {
        const { width, height } = this.scale;
        const labels = ['GPU', 'CPU', 'Storage', 'Network'];
        const targets = [92, 96, 88, 78];

        labels.forEach((label, i) => {
            const y = height * 0.28 + i * 50;
            // Label
            const lbl = this.add.text(width * 0.15, y, label, {
                fontFamily: FONTS.MONO, fontSize: '14px', color: hexToCSS(hslToHex(sampleAurora(0.55))),
            });
            this.interactiveContainer.add(lbl);

            // Bar background
            const bg = this.add.graphics();
            bg.fillStyle(0xFFFFFF, 0.08);
            bg.fillRoundedRect(width * 0.3, y, width * 0.45, 16, 4);
            this.interactiveContainer.add(bg);

            // Animated fill
            const fill = this.add.graphics();
            this.interactiveContainer.add(fill);
            this.scanBars.push(fill);

            // Animate
            this.tweens.addCounter({
                from: 0, to: targets[i],
                duration: 1200 + i * 400,
                ease: 'Sine.easeOut',
                onUpdate: (tween) => {
                    fill.clear();
                    fill.fillStyle(0xB85A3C, 0.8);
                    const val = tween.getValue() ?? 0;
                    const w = (width * 0.45) * (val / 100);
                    fill.fillRoundedRect(width * 0.3, y, w, 16, 4);
                },
            });

            // Percentage text
            const pctText = this.add.text(width * 0.78, y, '0%', {
                fontFamily: FONTS.MONO, fontSize: '14px', color: aurora.getTextSecondary(),
            });
            this.interactiveContainer.add(pctText);
            this.tweens.addCounter({
                from: 0, to: targets[i],
                duration: 1200 + i * 400,
                onUpdate: (tween) => pctText.setText(`${Math.round(tween.getValue() ?? 0)}%`),
            });
        });
    }

    private buildIdentityCards(): void {
        const { width, height } = this.scale;

        IDENTITY_CHOICES.forEach((choice, i) => {
            const x = width * (0.2 + i * 0.3);
            const y = height * 0.42;

            // Card background
            const card = this.add.graphics();
            card.fillStyle(0x1A1A1A, 0.9);
            card.fillRoundedRect(x - 80, y - 60, 160, 120, 10);
            card.lineStyle(2, 0x78716C, 0.3);
            card.strokeRoundedRect(x - 80, y - 60, 160, 120, 10);
            this.interactiveContainer.add(card);

            // Icon
            const icon = this.add.text(x, y - 30, choice.icon, { fontSize: '28px' }).setOrigin(0.5);
            this.interactiveContainer.add(icon);

            // Label
            const label = this.add.text(x, y + 5, choice.label, {
                fontFamily: FONTS.BODY, fontSize: '16px', fontStyle: WEIGHT.BOLD, color: aurora.getTextPrimary(),
            }).setOrigin(0.5);
            this.interactiveContainer.add(label);

            // Description
            const desc = this.add.text(x, y + 28, choice.desc, {
                fontFamily: FONTS.BODY, fontSize: '11px', color: aurora.getTextSecondary(),
            }).setOrigin(0.5);
            this.interactiveContainer.add(desc);

            // Interactive zone
            const zone = this.add.zone(x, y, 160, 120).setInteractive({ useHandCursor: true });
            this.interactiveContainer.add(zone);

            zone.on('pointerover', () => {
                card.clear();
                card.fillStyle(0x1A1A1A, 0.9);
                card.fillRoundedRect(x - 80, y - 60, 160, 120, 10);
                card.lineStyle(2, 0xB85A3C, 0.8);
                card.strokeRoundedRect(x - 80, y - 60, 160, 120, 10);
            });
            zone.on('pointerout', () => {
                if (this.selectedIdentity !== choice.id) {
                    card.clear();
                    card.fillStyle(0x1A1A1A, 0.9);
                    card.fillRoundedRect(x - 80, y - 60, 160, 120, 10);
                    card.lineStyle(2, 0x78716C, 0.3);
                    card.strokeRoundedRect(x - 80, y - 60, 160, 120, 10);
                }
            });
            zone.on('pointerdown', () => {
                this.selectedIdentity = choice.id;
                card.clear();
                card.fillStyle(0x1A1A1A, 0.9);
                card.fillRoundedRect(x - 80, y - 60, 160, 120, 10);
                card.lineStyle(2, 0x22C55E, 0.9);
                card.strokeRoundedRect(x - 80, y - 60, 160, 120, 10);
                // Auto-advance after selection
                this.time.delayedCall(600, () => this.advanceDialogue());
            });
        });
    }

    private buildSystemToggles(): void {
        const { width, height } = this.scale;

        SYSTEM_TOGGLES.forEach((sys, i) => {
            const col = i % 3;
            const row = Math.floor(i / 3);
            const x = width * (0.22 + col * 0.28);
            const y = height * (0.30 + row * 0.18);
            const isActive = this.activeSystems.includes(sys.id);

            const card = this.add.graphics();
            this.drawToggleCard(card, x, y, isActive);
            this.interactiveContainer.add(card);

            const icon = this.add.text(x, y - 12, sys.icon, { fontSize: '22px' }).setOrigin(0.5);
            this.interactiveContainer.add(icon);

            const label = this.add.text(x, y + 14, sys.label, {
                fontFamily: FONTS.BODY, fontSize: '13px', fontStyle: WEIGHT.BOLD, color: aurora.getTextPrimary(),
            }).setOrigin(0.5);
            this.interactiveContainer.add(label);

            const desc = this.add.text(x, y + 32, sys.desc, {
                fontFamily: FONTS.BODY, fontSize: '10px', color: aurora.getTextSecondary(),
            }).setOrigin(0.5);
            this.interactiveContainer.add(desc);

            const zone = this.add.zone(x, y + 5, 140, 80).setInteractive({ useHandCursor: true });
            this.interactiveContainer.add(zone);

            zone.on('pointerdown', () => {
                const idx = this.activeSystems.indexOf(sys.id);
                if (idx >= 0) { this.activeSystems.splice(idx, 1); }
                else { this.activeSystems.push(sys.id); }
                const nowActive = this.activeSystems.includes(sys.id);
                this.drawToggleCard(card, x, y, nowActive);
            });
        });
    }

    private drawToggleCard(g: GameObjects.Graphics, x: number, y: number, active: boolean): void {
        g.clear();
        g.fillStyle(active ? 0x1A2A1A : 0x1A1A1A, 0.9);
        g.fillRoundedRect(x - 70, y - 35, 140, 80, 8);
        g.lineStyle(2, active ? 0x22C55E : 0x78716C, active ? 0.8 : 0.2);
        g.strokeRoundedRect(x - 70, y - 35, 140, 80, 8);
    }

    private buildLaunchCelebration(): void {
        const { width, height } = this.scale;

        // Star burst particles
        for (let i = 0; i < 20; i++) {
            const star = this.add.text(
                width / 2,
                height * 0.4,
                '✦',
                { fontSize: '16px', color: '#D4785A' }
            ).setOrigin(0.5).setAlpha(0);
            this.interactiveContainer.add(star);

            const angle = (i / 20) * Math.PI * 2;
            const dist = Phaser.Math.Between(80, 200);

            this.tweens.add({
                targets: star,
                x: width / 2 + Math.cos(angle) * dist,
                y: height * 0.4 + Math.sin(angle) * dist,
                alpha: { from: 1, to: 0 },
                scale: { from: 1, to: 0.3 },
                duration: 1200,
                delay: i * 50,
                ease: 'Sine.easeOut',
            });
        }

        // "READY" text
        const ready = this.add.text(width / 2, height * 0.4, 'SYSTEM READY', {
            fontFamily: FONTS.DISPLAY,
            fontSize: '36px',
            fontStyle: WEIGHT.BOLD,
            color: '#22C55E',
            stroke: '#0D1B2A',
            strokeThickness: 3,
        }).setOrigin(0.5).setAlpha(0).setScale(0.5);
        this.interactiveContainer.add(ready);

        this.tweens.add({
            targets: ready,
            alpha: 1,
            scale: 1,
            duration: 800,
            delay: 500,
            ease: 'Back.easeOut',
        });
    }
}
