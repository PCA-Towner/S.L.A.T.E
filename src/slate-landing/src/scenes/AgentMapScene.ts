// Modified: 2026-02-13T04:00:00Z | Author: COPILOT | Change: Add fadeIn transition for NavBar lifecycle
// Modified: 2026-02-11T23:25:00-05:00 | Author: Gemini (Antigravity) | Change: Aurora rebrand — fonts, colors, spectrum connections
// NOTE: All AIs modifying this file must add a dated comment.

import { Scene, GameObjects } from 'phaser';
import { aurora, sampleAurora, hslToHex, FONTS, WEIGHT } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { LANDING_CONFIG, DASHBOARD_CONFIG } from '../config';

interface AgentNode {
    id: string;
    name: string;
    role: string;
    color: number;
    x: number;
    y: number;
    sprite: GameObjects.Image;
    ring: GameObjects.Image;
    glow: GameObjects.Image;
    label: GameObjects.Text;
    roleLabel: GameObjects.Text;
    pulseOffset: number;
}

export class AgentMapScene extends Scene {
    private nodes: Map<string, AgentNode> = new Map();
    private connectionGraphics!: GameObjects.Graphics;
    private dataFlowGraphics!: GameObjects.Graphics;
    private elapsed = 0;

    constructor() {
        super('AgentMapScene');
    }

    create(): void {
        const { width, height } = this.scale;

        // Fade in for smooth transition
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');

        // Connection lines (drawn behind nodes)
        this.connectionGraphics = this.add.graphics();
        this.dataFlowGraphics = this.add.graphics();

        // Create agent nodes
        for (const agent of LANDING_CONFIG.AGENTS) {
            const ax = agent.x * width;
            const ay = agent.y * height;

            const glow = this.add.image(ax, ay, 'glow')
                .setScale(1.5)
                .setTint(agent.color)
                .setAlpha(0.3);

            const ring = this.add.image(ax, ay, 'ring')
                .setTint(agent.color)
                .setAlpha(0.5);

            const sprite = this.add.image(ax, ay, 'agent_node')
                .setTint(agent.color)
                .setScale(0.5) // Adjust scale for the sprite
                .setAlpha(0.9)
                .setInteractive({ useHandCursor: true });

            const label = this.add.text(ax, ay + 35, agent.name, {
                fontFamily: FONTS.BODY,
                fontSize: '13px',
                color: aurora.getTextPrimary(),
                fontStyle: WEIGHT.BOLD,
                align: 'center',
            }).setOrigin(0.5);

            const roleLabel = this.add.text(ax, ay + 52, agent.role, {
                fontFamily: FONTS.MONO,
                fontSize: '10px',
                color: aurora.getTextSecondary(),
                align: 'center',
            }).setOrigin(0.5);

            const node: AgentNode = {
                id: agent.id,
                name: agent.name,
                role: agent.role,
                color: agent.color,
                x: ax,
                y: ay,
                sprite,
                ring,
                glow,
                label,
                roleLabel,
                pulseOffset: Math.random() * Math.PI * 2,
            };

            // Hover effects
            sprite.on('pointerover', () => {
                this.tweens.add({ targets: [sprite, ring], scale: 1.0, duration: 200, ease: 'Back.easeOut' });
                glow.setAlpha(0.6);
                label.setStyle({ color: '#FFFFFF', fontSize: '15px' });
            });

            sprite.on('pointerout', () => {
                this.tweens.add({ targets: sprite, scale: 0.6, duration: 200 });
                this.tweens.add({ targets: ring, scale: 1.0, duration: 200 });
                glow.setAlpha(0.3);
                label.setStyle({ color: aurora.getTextPrimary(), fontSize: '13px' });
            });

            this.nodes.set(agent.id, node);
        }

        // Draw static connections
        this.drawConnections();

        // ─── BRANDING GRID (Swarm Intelligence) ──────────────────
        // Recovered asset: branding_a.png (Agent Grid)
        const grid = this.add.image(width / 2, height / 2, 'branding_a')
            .setAlpha(0)
            .setScale(Math.max(width / 1024, height / 662) * 0.8) // Cover most of screen
            .setBlendMode(Phaser.BlendModes.ADD);

        this.tweens.add({
            targets: grid,
            alpha: 0.15, // Subtle background integration
            duration: 2000,
            ease: 'Sine.easeInOut'
        });

        // Rotate grid slowly for "living" feel
        this.tweens.add({
            targets: grid,
            angle: 3,
            duration: 8000,
            yoyo: true,
            repeat: -1,
            ease: 'Sine.easeInOut'
        });
    }

    update(_time: number, delta: number): void {
        this.elapsed += delta / 1000;

        // Animate node pulses
        for (const node of this.nodes.values()) {
            const pulse = Math.sin(this.elapsed * 1.5 + node.pulseOffset) * 0.1 + 1.0;
            node.ring.setScale(pulse);
            node.glow.setScale(1.3 + Math.sin(this.elapsed * 0.8 + node.pulseOffset) * 0.2);
        }

        // Animate data flow along connections
        this.drawDataFlow();
    }

    private drawConnections(): void {
        const g = this.connectionGraphics;
        g.clear();

        for (const [fromId, toId] of LANDING_CONFIG.CONNECTIONS) {
            const from = this.nodes.get(fromId);
            const to = this.nodes.get(toId);
            if (!from || !to) continue;

            g.lineStyle(1.5, aurora.getBorderColor(), 0.3);
            g.moveTo(from.x, from.y);
            g.lineTo(to.x, to.y);
        }

        g.strokePath();
    }

    private drawDataFlow(): void {
        const g = this.dataFlowGraphics;
        g.clear();

        for (let i = 0; i < LANDING_CONFIG.CONNECTIONS.length; i++) {
            const [fromId, toId] = LANDING_CONFIG.CONNECTIONS[i];
            const from = this.nodes.get(fromId);
            const to = this.nodes.get(toId);
            if (!from || !to) continue;

            // Animated dot along connection — aurora spectrum colored
            const t = ((this.elapsed * 0.3 + i * 0.15) % 1);
            const dx = Phaser.Math.Linear(from.x, to.x, t);
            const dy = Phaser.Math.Linear(from.y, to.y, t);

            const dotAlpha = Math.sin(t * Math.PI) * 0.8;
            const dotColor = hslToHex(sampleAurora(i * 0.1 + this.elapsed * 0.1));

            // Core
            g.fillStyle(dotColor, dotAlpha);
            g.fillCircle(dx, dy, 3);

            // Glow
            g.fillStyle(dotColor, dotAlpha * 0.3);
            g.fillCircle(dx, dy, 8);
        }
    }
}
