// Modified: 2026-02-11T20:20:00-05:00 | Author: Gemini (Antigravity) | Change: Create HowItWorksScene — animated data flow
// Modified: 2026-02-11T23:26:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora rebrand — fonts, colors, spectrum particles
// Modified: 2026-02-12T03:35:00-05:00 | Author: Gemini (Antigravity) | Change: Add parallax movement for consistent depth across views
// NOTE: All AIs modifying this file must add a dated comment.
// ─── HowItWorksScene ───────────────────────────────────────────────────────
// Spec 032 Section 3: "HOW IT WORKS" — animated flow diagram
// Target: Hippocampus (memory formation) — Duration: 20-40 seconds
// Shows: Code → SLATE → [Claude | Copilot | Antigravity] → Results

import { Scene, GameObjects } from 'phaser';
import { aurora, sampleAurora, hslToHex, hexToCSS, FONTS, WEIGHT, FIFTH, ENGINEERING } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { DASHBOARD_CONFIG, MOTION, SDK_CONFIG } from '../config';
import { GlassCardFactory } from '../ui/GlassCardFactory';
import { ParallaxManager } from '../systems/ParallaxManager';

interface FlowNode {
    x: number;
    y: number;
    label: string;
    icon: string;
    color: number;
    ring?: GameObjects.Graphics;
}

export class HowItWorksScene extends Scene {
    private elapsed = 0;
    private flowParticles: Array<{ x: number; y: number; targetX: number; targetY: number; progress: number; speed: number; color: number }> = [];
    private particleGraphics: GameObjects.Graphics | null = null;
    private nodes: FlowNode[] = [];
    private parallax!: ParallaxManager;

    constructor() {
        super('HowItWorksScene');
    }

    create(): void {
        const { width, height } = this.scale;
        const cx = width * 0.5;

        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');
        this.parallax = new ParallaxManager(this);

        // ── Section header ─────────────────────────────────────
        const label = this.add.text(cx, height * 0.04, 'HOW IT WORKS', {
            fontFamily: FONTS.MONO,
            fontSize: '11px',
            color: hexToCSS(FIFTH.COPPER_HOT),
            letterSpacing: 6,
        }).setOrigin(0.5).setAlpha(0);

        const heading = this.add.text(cx, height * 0.10, 'Your Code. Three Agents.\nOne Orchestrator.', {
            fontFamily: FONTS.DISPLAY,
            fontSize: '32px',
            fontStyle: WEIGHT.BOLD,
            color: aurora.getTextPrimary(),
            align: 'center',
            lineSpacing: 8,
        }).setOrigin(0.5).setAlpha(0);
        this.parallax.register(heading, 0.02);

        // ── Flow diagram nodes ─────────────────────────────────
        const slateBrand = aurora.getBrandColors('slate');
        const emeraldColor = hslToHex(sampleAurora(0.33)); // green zone

        this.nodes = [
            { x: cx - width * 0.35, y: height * 0.40, label: 'YOUR CODE', icon: '💻', color: aurora.getSurface() },
            { x: cx, y: height * 0.40, label: 'S.L.A.T.E.', icon: '⚙', color: slateBrand.primary },
            { x: cx + width * 0.20, y: height * 0.28, label: SDK_CONFIG.COPILOT.LABEL, icon: SDK_CONFIG.COPILOT.ICON, color: SDK_CONFIG.COPILOT.COLOR },
            { x: cx + width * 0.20, y: height * 0.40, label: SDK_CONFIG.CLAUDE.LABEL, icon: SDK_CONFIG.CLAUDE.ICON, color: SDK_CONFIG.CLAUDE.COLOR },
            { x: cx + width * 0.20, y: height * 0.52, label: SDK_CONFIG.ANTIGRAVITY.LABEL, icon: SDK_CONFIG.ANTIGRAVITY.ICON, color: SDK_CONFIG.ANTIGRAVITY.COLOR },
            { x: cx + width * 0.35, y: height * 0.40, label: 'RESULTS', icon: '✨', color: emeraldColor },
        ];

        // Draw connection lines
        const linesGfx = this.add.graphics();
        linesGfx.lineStyle(1, aurora.getBorderColor(), 0.25);

        // Code → SLATE
        linesGfx.lineBetween(this.nodes[0].x + 50, this.nodes[0].y, this.nodes[1].x - 50, this.nodes[1].y);
        // SLATE → Each agent
        for (let i = 2; i <= 4; i++) {
            linesGfx.lineBetween(this.nodes[1].x + 50, this.nodes[1].y, this.nodes[i].x - 50, this.nodes[i].y);
        }
        // Each agent → Results
        for (let i = 2; i <= 4; i++) {
            linesGfx.lineBetween(this.nodes[i].x + 50, this.nodes[i].y, this.nodes[5].x - 50, this.nodes[5].y);
        }

        // Create node visual circles + labels
        this.nodes.forEach((node, idx) => {
            // Glass circle node
            const ring = this.add.graphics();
            ring.lineStyle(2, node.color, 0.5);
            ring.strokeCircle(node.x, node.y, 35);
            ring.fillStyle(node.color, 0.05);
            ring.fillCircle(node.x, node.y, 35);
            node.ring = ring;

            // Icon
            const icon = this.add.text(node.x, node.y - 4, node.icon, {
                fontSize: '24px',
            }).setOrigin(0.5).setAlpha(0);

            // Label
            const labelText = this.add.text(node.x, node.y + 28, node.label, {
                fontFamily: FONTS.MONO,
                fontSize: '10px',
                fontStyle: WEIGHT.BOLD,
                color: aurora.getTextSecondary(),
                align: 'center',
                letterSpacing: 1,
            }).setOrigin(0.5).setAlpha(0);

            // Stagger animation
            const delay = 600 + idx * MOTION.STAGGER.DRAMATIC;
            this.tweens.add({ targets: icon, alpha: 1, duration: MOTION.DURATION.REVEAL, delay, ease: 'Sine.easeOut' });
            this.tweens.add({ targets: labelText, alpha: 0.7, duration: MOTION.DURATION.REVEAL, delay: delay + 100, ease: 'Sine.easeOut' });
        });

        // ── Step descriptions ──────────────────────────────────
        const steps = [
            { num: '01', title: 'Write Code', desc: 'Work in your IDE with any combination of AI agents', color: aurora.getSurface() },
            { num: '02', title: 'SLATE Routes', desc: 'Orchestrator picks the best agent for each task', color: slateBrand.primary },
            { num: '03', title: 'Agents Execute', desc: 'Claude, Copilot, and Antigravity work in parallel', color: hslToHex(sampleAurora(0.12)) },
            { num: '04', title: 'Results Merge', desc: 'Context flows back — every agent knows what happened', color: emeraldColor },
        ];

        const stepY = height * 0.72;
        const stepWidth = Math.min(240, (width - 80) / 4 - 16);
        GlassCardFactory.createRow(this, steps.map(s => ({
            icon: s.num,
            title: s.title,
            desc: s.desc,
            color: s.color,
        })), stepY, stepWidth, 120, 20);

        // ── Data flow particles ────────────────────────────────
        this.particleGraphics = this.add.graphics();
        this.initFlowParticles();

        // ── Animations ─────────────────────────────────────────
        this.tweens.add({ targets: label, alpha: 0.7, duration: MOTION.DURATION.REVEAL, delay: 200 });
        this.tweens.add({ targets: heading, alpha: 1, duration: MOTION.DURATION.REVEAL, delay: 400 });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;
        this.parallax.update();

        // Animate flow particles along paths
        if (this.particleGraphics && this.flowParticles.length > 0) {
            this.particleGraphics.clear();
            for (const p of this.flowParticles) {
                p.progress += p.speed * (delta / 1000);
                if (p.progress > 1) p.progress = 0;

                const currentX = p.x + (p.targetX - p.x) * p.progress;
                const currentY = p.y + (p.targetY - p.y) * p.progress;
                const alpha = Math.sin(p.progress * Math.PI) * 0.6;

                this.particleGraphics.fillStyle(p.color, alpha);
                this.particleGraphics.fillCircle(currentX, currentY, 2);
            }
        }

        // Pulse node rings
        for (const node of this.nodes) {
            if (node.ring) {
                const pulse = 0.4 + Math.sin(this.elapsed * 1.5 + node.x * 0.01) * 0.15;
                node.ring.setAlpha(pulse);
            }
        }
    }

    private initFlowParticles(): void {
        if (this.nodes.length < 6) return;

        // Code → SLATE particles — aurora spectrum
        const blueColor = hslToHex(sampleAurora(0.55));
        for (let i = 0; i < 5; i++) {
            this.flowParticles.push({
                x: this.nodes[0].x, y: this.nodes[0].y,
                targetX: this.nodes[1].x, targetY: this.nodes[1].y,
                progress: Math.random(), speed: 0.3 + Math.random() * 0.2,
                color: blueColor,
            });
        }

        // SLATE → Each agent
        for (let i = 2; i <= 4; i++) {
            for (let j = 0; j < 3; j++) {
                this.flowParticles.push({
                    x: this.nodes[1].x, y: this.nodes[1].y,
                    targetX: this.nodes[i].x, targetY: this.nodes[i].y,
                    progress: Math.random(), speed: 0.25 + Math.random() * 0.15,
                    color: this.nodes[i].color,
                });
            }
        }

        // Agents → Results
        const emeraldColor = hslToHex(sampleAurora(0.33));
        for (let i = 2; i <= 4; i++) {
            for (let j = 0; j < 2; j++) {
                this.flowParticles.push({
                    x: this.nodes[i].x, y: this.nodes[i].y,
                    targetX: this.nodes[5].x, targetY: this.nodes[5].y,
                    progress: Math.random(), speed: 0.35 + Math.random() * 0.15,
                    color: emeraldColor,
                });
            }
        }
    }
}
