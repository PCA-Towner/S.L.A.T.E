import { Scene, GameObjects } from 'phaser';
import { aurora, FONTS, WEIGHT, SPACING } from '../systems/AuroraTheme';
import { AuroraSliderBridge } from '../systems/AuroraSliderBridge';
import { TECH_TREE, DASHBOARD_CONFIG } from '../config';

interface TechNodeConfig {
    id: string;
    name: string;
    icon: string;
    description: string;
    x: number;
    y: number;
    category: string;
    state: string;
    cost: number;
    children: readonly string[];
}

interface TechNode {
    id: string;
    config: TechNodeConfig;
    x: number;
    y: number;
    sprite: GameObjects.Container;
    lines: GameObjects.Graphics[];
}

export class TechTreeScene extends Scene {
    private nodes: Map<string, TechNode> = new Map();
    private lineLayer!: GameObjects.Graphics;

    constructor() {
        super('TechTreeScene');
    }

    create(): void {
        const { width, height } = this.scale;

        // Background and fade
        this.add.rectangle(0, 0, width, height, aurora.getSurface(), 0.9).setOrigin(0).setInteractive();
        this.cameras.main.fadeIn(DASHBOARD_CONFIG.SCENE_FADE_MS, 0, 0, 0);
        AuroraSliderBridge.wire(this, 'restart');

        // Layers
        this.lineLayer = this.add.graphics();

        // Normalize coordinates to screen space
        const safeW = width * 0.8;
        const safeH = height * 0.7;
        const offX = width * 0.1;
        const offY = height * 0.15;

        // Create Nodes
        TECH_TREE.forEach((tech: any) => {
            const tx = offX + tech.x * safeW;
            const ty = offY + tech.y * safeH;

            const nodeContainer = this.createNodeVisual(tx, ty, tech);

            this.nodes.set(tech.id, {
                id: tech.id,
                config: tech,
                x: tx,
                y: ty,
                sprite: nodeContainer,
                lines: []
            });
        });

        // Draw Connections
        this.drawConnections();

        // Title
        this.add.text(width / 2, 40, 'RESEARCH & DEVELOPMENT', {
            fontFamily: FONTS.DISPLAY,
            fontSize: '24px',
            color: aurora.getTextPrimary(),
            fontStyle: WEIGHT.BOLD,
        }).setOrigin(0.5);

        // Back button
        const backBtn = this.add.text(40, 40, '← BACK', {
            fontFamily: FONTS.MONO, fontSize: '14px', color: aurora.getTextSecondary()
        }).setInteractive({ useHandCursor: true });

        backBtn.on('pointerdown', () => {
            this.scene.stop();
            // Resuming DashboardScene isn't enough if it was stopped. 
            // In SlateConsolePlugin, showConsole() starts DashboardScene.
            // If we launched TechTreeScene on top, we just stop it.
            // But if we switched to it, we need to start DashboardScene.
            if (this.scene.get('DashboardScene').sys.isVisible()) {
                // It was launched over dashboard
            } else {
                this.scene.start('DashboardScene');
            }
        });
    }

    private createNodeVisual(x: number, y: number, tech: TechNodeConfig): GameObjects.Container {
        const container = this.add.container(x, y);

        const isLocked = tech.state === 'locked';
        const color = isLocked ? 0x555555 : aurora.getBrandColors('slate').primary;
        const alpha = isLocked ? 0.5 : 1.0;

        // Hexagon graphics
        const r = 24;
        const bg = this.add.graphics();

        const points: { x: number; y: number }[] = [];
        for (let i = 0; i < 6; i++) {
            const angle = Phaser.Math.DegToRad(60 * i - 30);
            points.push({ x: Math.cos(angle) * r, y: Math.sin(angle) * r });
        }

        bg.fillStyle(color, isLocked ? 0.2 : 0.8);
        bg.fillPoints(points, true);
        bg.lineStyle(2, color, alpha);
        bg.strokePoints(points, true);

        // Icon
        const icon = this.add.text(0, 0, tech.icon, { fontSize: '20px' }).setOrigin(0.5);
        if (isLocked) icon.setAlpha(0.5);

        // Label
        const label = this.add.text(0, r + 10, tech.name.toUpperCase(), {
            fontFamily: FONTS.MONO,
            fontSize: '10px',
            color: aurora.getTextSecondary(),
            align: 'center'
        }).setOrigin(0.5);

        container.add([bg, icon, label]);

        // Interaction using a hit circle (invisible)
        const hitArea = this.add.circle(0, 0, r, 0x000000, 0).setInteractive({ useHandCursor: true });
        container.add(hitArea);

        hitArea
            .on('pointerover', () => {
                this.tweens.add({ targets: container, scale: 1.1, duration: 200 });
            })
            .on('pointerout', () => {
                this.tweens.add({ targets: container, scale: 1.0, duration: 200 });
            });

        return container;
    }

    private drawConnections(): void {
        this.lineLayer.clear();
        this.lineLayer.lineStyle(2, aurora.getBorderColor(), 0.3);

        TECH_TREE.forEach((tech: any) => {
            const parentNode = this.nodes.get(tech.id);
            if (!parentNode) return;

            tech.children.forEach((childId: string) => {
                const childNode = this.nodes.get(childId);
                if (childNode) {
                    this.lineLayer.lineBetween(parentNode.x, parentNode.y, childNode.x, childNode.y);
                }
            });
        });
    }
}
