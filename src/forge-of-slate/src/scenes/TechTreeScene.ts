// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Interactive tech tree visualization
import Phaser from 'phaser';
import { SLATE, statusColor, statusHex } from '../config';
import { drawBlueprintGrid, createButton, transitionTo, FPSOverlay, makeTactile } from '../systems/Tactile';
import type { WorkflowMLPlugin } from '../plugins/WorkflowMLPlugin';
import type { TechTreeNode } from '../types';

export class TechTreeScene extends Phaser.Scene {
    private fpsOverlay!: FPSOverlay;
    private treeContainer!: Phaser.GameObjects.Container;
    private detailPanel!: Phaser.GameObjects.Container;
    private isDragging = false;
    private dragStart = { x: 0, y: 0 };

    constructor() { super({ key: 'TechTreeScene' }); }

    create(): void {
        const { width, height } = this.cameras.main;
        const ml = this.workflowML as WorkflowMLPlugin;
        this.cameras.main.fadeIn(SLATE.TACTILE.TRANSITION, 0x0D, 0x1B, 0x2A);
        drawBlueprintGrid(this);
        ml.record('TechTreeScene', 'navigate', 'techtree');

        this.add.text(width / 2, 24, 'TECH TREE', {
            fontFamily: SLATE.FONT.HEADING, fontSize: '20px', fontStyle: 'bold', color: SLATE.HEX.PRIMARY,
        }).setOrigin(0.5);

        createButton(this, 60, 24, '\u2190 Hub', () => { window.location.hash = '#hub'; transitionTo(this, 'HubScene'); }, 80, 28);

        // Tree container (pannable)
        this.treeContainer = this.add.container(0, 0);

        // Detail panel (hidden)
        this.detailPanel = this.add.container(width - 240, 80).setVisible(false).setDepth(100);

        // Pan controls
        this.input.on('pointerdown', (p: Phaser.Input.Pointer) => {
            this.isDragging = true;
            this.dragStart = { x: p.x - this.treeContainer.x, y: p.y - this.treeContainer.y };
        });
        this.input.on('pointermove', (p: Phaser.Input.Pointer) => {
            if (this.isDragging) {
                this.treeContainer.setPosition(p.x - this.dragStart.x, p.y - this.dragStart.y);
            }
        });
        this.input.on('pointerup', () => { this.isDragging = false; });

        // Zoom with scroll
        this.input.on('wheel', (_p: unknown, _go: unknown, _dx: number, dy: number) => {
            const scale = this.treeContainer.scaleX + (dy > 0 ? -0.05 : 0.05);
            this.treeContainer.setScale(Phaser.Math.Clamp(scale, 0.3, 2));
        });

        this.fpsOverlay = new FPSOverlay(this);
        this.renderTree();
        this.game.events.on('slate:update', () => this.renderTree());
    }

    update(): void { this.fpsOverlay.update(this); }

    private renderTree(): void {
        this.treeContainer.removeAll(true);
        const ml = this.workflowML as WorkflowMLPlugin;
        const nodes = ml.techTree;

        if (nodes.length === 0) {
            const text = this.add.text(SLATE.CANVAS_WIDTH / 2, SLATE.CANVAS_HEIGHT / 2, 'No tech tree data\n(Connect to SLATE backend)', {
                fontFamily: SLATE.FONT.MONO, fontSize: '14px', color: SLATE.HEX.ON_SURFACE_DIM, align: 'center',
            }).setOrigin(0.5);
            this.treeContainer.add(text);
            return;
        }

        // Layout: assign positions if not provided
        const positioned = this.layoutNodes(nodes);

        // Draw connections first
        const gfx = this.add.graphics();
        this.treeContainer.add(gfx);
        positioned.forEach(node => {
            node.dependencies.forEach(depId => {
                const dep = positioned.find(n => n.id === depId);
                if (dep && node.x !== undefined && node.y !== undefined && dep.x !== undefined && dep.y !== undefined) {
                    gfx.lineStyle(1.5, SLATE.COLOR.CONNECTION, 0.4);
                    gfx.lineBetween(dep.x, dep.y, node.x, node.y);
                }
            });
        });

        // Draw nodes
        positioned.forEach(node => {
            if (node.x === undefined || node.y === undefined) return;
            const color = statusColor(node.status);
            const circle = this.add.circle(node.x, node.y, 18, SLATE.COLOR.SURFACE_ELEVATED, 0.9)
                .setStrokeStyle(2, color, 0.8)
                .setInteractive({ useHandCursor: true });

            makeTactile(this, circle);
            circle.on('pointerdown', () => this.showDetail(node));

            // Inner jewel
            this.add.circle(node.x, node.y, 6, color, 0.7);

            // Label
            const label = node.name.length > 16 ? node.name.slice(0, 14) + '..' : node.name;
            this.add.text(node.x, node.y + 26, label, {
                fontFamily: SLATE.FONT.MONO, fontSize: '8px', color: statusHex(node.status),
            }).setOrigin(0.5);

            this.treeContainer.add([circle, this.treeContainer.list[this.treeContainer.list.length - 1]]);
        });

        // Stats
        const complete = nodes.filter(n => n.status === 'complete').length;
        this.add.text(SLATE.CANVAS_WIDTH / 2, SLATE.CANVAS_HEIGHT - 30,
            `${complete}/${nodes.length} complete (${Math.round(complete / nodes.length * 100)}%)`, {
            fontFamily: SLATE.FONT.MONO, fontSize: '11px', color: SLATE.HEX.BLUEPRINT_ACCENT,
        }).setOrigin(0.5);
    }

    private layoutNodes(nodes: TechTreeNode[]): TechTreeNode[] {
        const cx = SLATE.CANVAS_WIDTH / 2;
        const cy = SLATE.CANVAS_HEIGHT / 2;
        return nodes.map((node, i) => {
            if (node.x !== undefined && node.y !== undefined) return node;
            // Auto-layout: spiral
            const angle = i * 0.7;
            const radius = 60 + i * 18;
            return { ...node, x: cx + Math.cos(angle) * radius, y: cy + Math.sin(angle) * radius };
        });
    }

    private showDetail(node: TechTreeNode): void {
        this.detailPanel.removeAll(true);
        const w = 220, h = 160;
        const bg = this.add.rectangle(0, 0, w, h, SLATE.COLOR.SURFACE, 0.95)
            .setStrokeStyle(1, SLATE.COLOR.PRIMARY, 0.6);
        const title = this.add.text(-w / 2 + 12, -h / 2 + 12, node.name, {
            fontFamily: SLATE.FONT.BODY, fontSize: '13px', fontStyle: 'bold', color: SLATE.HEX.ON_SURFACE,
            wordWrap: { width: w - 24 },
        });
        const status = this.add.text(-w / 2 + 12, -h / 2 + 36, `Status: ${node.status}`, {
            fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: statusHex(node.status),
        });
        const cat = this.add.text(-w / 2 + 12, -h / 2 + 52, `Category: ${node.category}`, {
            fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE_DIM,
        });
        const spec = this.add.text(-w / 2 + 12, -h / 2 + 68, `Spec: ${node.spec || 'none'}`, {
            fontFamily: SLATE.FONT.MONO, fontSize: '10px', color: SLATE.HEX.ON_SURFACE_DIM,
        });
        const deps = this.add.text(-w / 2 + 12, -h / 2 + 84, `Deps: ${node.dependencies.length ? node.dependencies.join(', ') : 'none'}`, {
            fontFamily: SLATE.FONT.MONO, fontSize: '9px', color: SLATE.HEX.ON_SURFACE_DIM,
            wordWrap: { width: w - 24 },
        });

        this.detailPanel.add([bg, title, status, cat, spec, deps]);
        this.detailPanel.setVisible(true);

        const ml = this.workflowML as WorkflowMLPlugin;
        ml.record('TechTreeScene', 'click', node.id, { status: node.status });
    }
}
