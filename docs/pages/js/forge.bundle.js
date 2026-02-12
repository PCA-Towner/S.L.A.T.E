// forge.bundle.js — auto-generated, do not edit directly
// Built from docs/pages/dragon/js/*.js — Project Phoenix
'use strict';

// ── renderer.js ─────────────────────────────────────────────────
/**
 * Project Phoenix — Renderer
 * Modified: 2026-02-16T03:00:00Z | Author: COPILOT | Change: Extract renderer.js source file from forge.bundle.js, add drawRoom/drawCombatOverlay/drawHUD/drawTransition methods
 * Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Add drawChapterIntro, drawBranchChoice overlays for 5-chapter story; update HUD with chapter info
 *
 * Handles Canvas 2.5D rendering with "Blueprint" aesthetic.
 * Uses SLATE Design Tokens for color scheme.
 */

class ProjectPhoenixRenderer {
    constructor(canvas, config) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d', { alpha: false });
        this.config = config || {};

        this.width = 0;
        this.height = 0;

        // SLATE Design Token Colors
        this.col = {
            bg: '#0D1B2A',
            grid: '#1B3A4B',
            accent: '#98C1D9',
            node: '#E0FBFC',
            alert: '#FF4B4B',
            gold: '#FFD700',
            potion: '#66FF66'
        };

        this.init();
    }

    init() {
        this.resize();
        window.addEventListener('resize', () => this.resize());
    }

    resize() {
        this.width = window.innerWidth;
        this.height = window.innerHeight;
        this.canvas.width = this.width;
        this.canvas.height = this.height;
        this.ctx.imageSmoothingEnabled = false;
    }

    /** World X -> Screen X (camera transform) */
    applyCamera(x, state) {
        return x - state.camera.x;
    }

    // ─── Core Render ────────────────────────────────────────

    render(state) {
        // Clear
        this.ctx.fillStyle = this.col.bg;
        this.ctx.fillRect(0, 0, this.width, this.height);

        // 1. Background Layers (parallax grid)
        this.drawGrid(state.camera.x * 0.5, 0.5, this.col.grid); // Far
        this.drawGrid(state.camera.x * 1.0, 1.0, this.col.grid); // Near

        // 2. Ground line
        this.ctx.strokeStyle = this.col.accent;
        this.ctx.lineWidth = 2;
        this.ctx.beginPath();
        this.ctx.moveTo(0, this.height - 100);
        this.ctx.lineTo(this.width, this.height - 100);
        this.ctx.stroke();

        if (state.hazards) {
            this.drawHazards(state.hazards, state);
        }

        // 3. Entities
        if (state.player) {
            this.drawPlayer(state.player, state);
        }

        // 4. Foreground / UI Effects
        this.drawParticles(state.particles, state);

        // Victory Line
        if (state.victoryX) {
            this.drawVictoryLine(state);
        }

        // Glitch Overlay if Dead
        if (state.player && state.player.dead) {
            this.drawGlitchEffect();
        }
    }

    // ─── Background ─────────────────────────────────────────

    drawGrid(offsetX, scale, color) {
        const gridSize = 50 * scale;
        const w = this.width;
        const h = this.height;

        this.ctx.strokeStyle = color;
        this.ctx.lineWidth = 1 * scale;
        this.ctx.globalAlpha = 0.3 * scale;

        const xStart = -(offsetX % gridSize);

        this.ctx.beginPath();
        for (let x = xStart; x < w; x += gridSize) {
            this.ctx.moveTo(x, 0);
            this.ctx.lineTo(x, h);
        }
        for (let y = 0; y < h; y += gridSize) {
            this.ctx.moveTo(0, y);
            this.ctx.lineTo(w, y);
        }
        this.ctx.stroke();
        this.ctx.globalAlpha = 1.0;
    }

    // ─── Player ─────────────────────────────────────────────

    drawPlayer(player, state) {
        const x = this.applyCamera(player.x, state);
        const y = this.height - 100 - player.y;

        // Jitter if dead
        const jitterX = player.dead ? (Math.random() - 0.5) * 10 : 0;
        const jitterY = player.dead ? (Math.random() - 0.5) * 10 : 0;

        this.ctx.strokeStyle = player.dead ? this.col.alert : this.col.node;
        this.ctx.fillStyle = this.col.bg;
        this.ctx.lineWidth = 2;

        // Head
        this.ctx.beginPath();
        this.ctx.arc(x + jitterX, y - 20 + jitterY, 20, 0, Math.PI * 2);
        this.ctx.fill();
        this.ctx.stroke();

        // Crosshair / limbs
        this.ctx.beginPath();
        this.ctx.moveTo(x - 20 + jitterX, y - 20 + jitterY);
        this.ctx.lineTo(x + 20 + jitterX, y - 20 + jitterY);
        this.ctx.moveTo(x + jitterX, y - 40 + jitterY);
        this.ctx.lineTo(x + jitterX, y + jitterY);
        this.ctx.stroke();
    }

    // ─── Room Rendering ─────────────────────────────────────

    drawRoom(room, state) {
        if (!room) return;
        const ctx = this.ctx;

        // Room name
        ctx.fillStyle = this.col.accent;
        ctx.font = '14px monospace';
        ctx.textAlign = 'left';
        ctx.fillText(room.name, 10, 20);

        // Platforms
        ctx.fillStyle = this.col.accent;
        for (const p of room.platforms) {
            const x = this.applyCamera(p.x, state);
            const y = this.height - 100 - p.y;
            ctx.fillRect(x, y, p.w, p.h);
        }

        // Doors
        for (const d of room.doors) {
            const x = this.applyCamera(d.x, state);
            const y = this.height - 100 - d.h;
            ctx.fillStyle = this.col.gold;
            ctx.fillRect(x, y, d.w, d.h);
            ctx.font = '10px monospace';
            ctx.fillText(d.side === 'left' ? '◄' : '►', x + 8, y + d.h / 2);
        }

        // Items
        for (const item of room.items) {
            if (item.collected) continue;
            const x = this.applyCamera(item.x, state);
            const y = this.height - 110;
            ctx.fillStyle = item.type === 'potion' ? this.col.potion : this.col.gold;
            ctx.fillRect(x, y, 12, 12);
            ctx.fillStyle = '#000';
            ctx.font = '8px monospace';
            ctx.fillText(item.type === 'potion' ? '+' : '$', x + 2, y + 10);
        }

        // NPCs — friendly characters with icon + name label
        // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add NPC rendering in room
        for (const npc of (room.npcs || [])) {
            const x = this.applyCamera(npc.x, state);
            const y = this.height - 100;

            // NPC body (friendly diamond shape)
            ctx.fillStyle = '#44AAFF';
            ctx.strokeStyle = '#88CCFF';
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(x, y - 35);
            ctx.lineTo(x - 12, y - 15);
            ctx.lineTo(x, y);
            ctx.lineTo(x + 12, y - 15);
            ctx.closePath();
            ctx.fill();
            ctx.stroke();

            // NPC icon above
            ctx.fillStyle = this.col.node;
            ctx.font = '16px monospace';
            ctx.textAlign = 'center';
            ctx.fillText(npc.icon, x, y - 42);

            // NPC name below
            ctx.fillStyle = '#88CCFF';
            ctx.font = '9px monospace';
            ctx.fillText(npc.name, x, y + 12);

            // "Talk" prompt if player is nearby
            const px = state.player ? state.player.x : 0;
            if (Math.abs(px - npc.x) < 50) {
                ctx.fillStyle = this.col.gold;
                ctx.font = '11px monospace';
                ctx.fillText('[E] Talk', x, y - 55);
            }
            ctx.textAlign = 'left';
        }

        // Enemies
        ctx.strokeStyle = this.col.alert;
        ctx.lineWidth = 2;
        for (const e of room.enemies) {
            if (!e.alive) continue;
            const x = this.applyCamera(e.x, state);
            const y = this.height - 100;
            ctx.beginPath();
            ctx.moveTo(x, y - 30);
            ctx.lineTo(x - 15, y);
            ctx.lineTo(x + 15, y);
            ctx.closePath();
            ctx.stroke();
            ctx.fillStyle = this.col.alert;
            ctx.font = '10px monospace';
            ctx.textAlign = 'center';
            ctx.fillText(e.name, x, y - 35);
            ctx.textAlign = 'left';
        }
    }

    // ─── NPC Dialogue Overlay ───────────────────────────────
    // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add dialogue box overlay for NPC conversations

    drawDialogueOverlay(dialogueState) {
        if (!dialogueState || !dialogueState.active) return;
        const ctx = this.ctx;
        const w = this.width;
        const h = this.height;

        // Semi-transparent backdrop (bottom third)
        const boxH = 160;
        const boxY = h - boxH - 20;
        const boxX = 40;
        const boxW = w - 80;

        ctx.fillStyle = 'rgba(13, 27, 42, 0.92)';
        ctx.fillRect(boxX, boxY, boxW, boxH);
        ctx.strokeStyle = '#44AAFF';
        ctx.lineWidth = 2;
        ctx.strokeRect(boxX, boxY, boxW, boxH);

        // NPC icon + name header
        ctx.fillStyle = '#88CCFF';
        ctx.font = '18px monospace';
        ctx.textAlign = 'left';
        ctx.fillText(`${dialogueState.npcIcon} ${dialogueState.npcName}`, boxX + 12, boxY + 28);

        // Tier badge
        ctx.fillStyle = this.col.accent;
        ctx.font = '10px monospace';
        ctx.fillText(`Tier ${dialogueState.tier}`, boxX + boxW - 60, boxY + 28);

        // Dialogue text (word-wrapped)
        ctx.fillStyle = this.col.node;
        ctx.font = '14px monospace';
        const text = dialogueState.text || '...';
        const maxLineW = boxW - 30;
        const words = text.split(' ');
        let line = '';
        let lineY = boxY + 55;
        for (const word of words) {
            const test = line + word + ' ';
            if (ctx.measureText(test).width > maxLineW && line) {
                ctx.fillText(line.trim(), boxX + 15, lineY);
                line = word + ' ';
                lineY += 20;
                if (lineY > boxY + boxH - 35) break; // Don't overflow
            } else {
                line = test;
            }
        }
        if (line.trim()) ctx.fillText(line.trim(), boxX + 15, lineY);

        // Source indicator (small)
        if (dialogueState.source) {
            ctx.fillStyle = dialogueState.source === 'ollama' ? this.col.potion : this.col.accent;
            ctx.font = '9px monospace';
            ctx.textAlign = 'right';
            ctx.fillText(dialogueState.source === 'ollama' ? '⚡ AI' : '📄 Cached', boxX + boxW - 10, boxY + boxH - 8);
        }

        // Action hints
        ctx.fillStyle = this.col.gold;
        ctx.font = '11px monospace';
        ctx.textAlign = 'center';
        const topics = dialogueState.topics || [];
        let hintX = w / 2 - (topics.length * 60) / 2;
        for (let i = 0; i < topics.length; i++) {
            ctx.fillText(`[${i + 1}] ${topics[i]}`, hintX + i * 70, boxY + boxH - 10);
        }
        ctx.fillText('[ESC] Close', w / 2 + topics.length * 35 + 30, boxY + boxH - 10);
        ctx.textAlign = 'left';
    }

    // ─── Combat Overlay ─────────────────────────────────────

    drawCombatOverlay(combat) {
        if (!combat || !combat.active) return;
        const ctx = this.ctx;
        const w = this.width;
        const h = this.height;
        const enemy = combat.currentEnemy;

        // Backdrop
        ctx.fillStyle = 'rgba(13, 27, 42, 0.85)';
        ctx.fillRect(0, 0, w, h);

        ctx.fillStyle = this.col.node;
        ctx.font = '24px monospace';
        ctx.textAlign = 'center';
        ctx.fillText('COMBAT', w / 2, 50);

        if (enemy) {
            ctx.fillStyle = this.col.alert;
            ctx.font = '18px monospace';
            ctx.fillText(enemy.name, w / 2, 90);

            // Enemy HP bar
            const barW = 200, barH = 12;
            const barX = (w - barW) / 2;
            const ratio = Math.max(0, enemy.hp / enemy.maxHp);
            ctx.fillStyle = '#333';
            ctx.fillRect(barX, 100, barW, barH);
            ctx.fillStyle = ratio > 0.5 ? this.col.potion : ratio > 0.25 ? this.col.gold : this.col.alert;
            ctx.fillRect(barX, 100, barW * ratio, barH);
            ctx.strokeStyle = this.col.accent;
            ctx.strokeRect(barX, 100, barW, barH);
            ctx.fillStyle = this.col.node;
            ctx.font = '12px monospace';
            ctx.fillText(`HP: ${enemy.hp}/${enemy.maxHp}`, w / 2, 130);
        }

        // Combat log
        ctx.textAlign = 'left';
        ctx.font = '14px monospace';
        const logs = combat.combatLog.slice(-6);
        for (let i = 0; i < logs.length; i++) {
            ctx.fillStyle = i === logs.length - 1 ? this.col.node : this.col.accent;
            ctx.fillText(logs[i], 40, 160 + i * 22);
        }

        // Actions (player turn idle)
        if (combat.turn === 'player' && combat.turnPhase === 'idle') {
            ctx.font = '16px monospace';
            ctx.textAlign = 'center';
            const actions = ['[A] Attack', '[S] Skill', '[F] Flee'];
            for (let i = 0; i < actions.length; i++) {
                ctx.fillStyle = i === combat.selectedAction ? this.col.gold : this.col.accent;
                ctx.fillText(actions[i], w / 2 - 120 + i * 120, h - 80);
            }
        }
        ctx.textAlign = 'left';
    }

    // ─── HUD ────────────────────────────────────────────────

    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Show chapter name + number in HUD
    drawHUD(player, chapter, chapterData) {
        if (!player) return;
        const ctx = this.ctx;
        const barW = 150, barH = 10;
        const ratio = Math.max(0, player.stats.hp / player.stats.maxHp);

        // HP bar (positioned to avoid minimap at top-left)
        const hpX = this.width - barW - 20;
        const hpY = 10;

        ctx.fillStyle = '#333';
        ctx.fillRect(hpX, hpY, barW, barH);
        ctx.fillStyle = ratio > 0.5 ? this.col.potion : ratio > 0.25 ? this.col.gold : this.col.alert;
        ctx.fillRect(hpX, hpY, barW * ratio, barH);
        ctx.strokeStyle = this.col.accent;
        ctx.strokeRect(hpX, hpY, barW, barH);

        ctx.fillStyle = this.col.node;
        ctx.font = '12px monospace';
        ctx.textAlign = 'right';
        ctx.fillText(`HP: ${player.stats.hp}/${player.stats.maxHp}`, this.width - 20, hpY + barH + 16);
        if (player.xp !== undefined) ctx.fillText(`XP: ${player.xp}`, this.width - 20, hpY + barH + 32);

        // Chapter indicator
        if (chapter && chapterData) {
            ctx.fillStyle = this.col.gold;
            ctx.fillText(`Ch.${chapter}: ${chapterData.name}`, this.width - 20, hpY + barH + 48);
        }
        ctx.textAlign = 'left';
    }

    // ─── Inventory Overlay ──────────────────────────────────

    drawInventory(inventory, gold) {
        const ctx = this.ctx;
        const w = this.width, h = this.height;

        // Semi-transparent backdrop
        ctx.fillStyle = 'rgba(13, 27, 42, 0.9)';
        ctx.fillRect(0, 0, w, h);

        ctx.fillStyle = this.col.node;
        ctx.font = '24px monospace';
        ctx.textAlign = 'center';
        ctx.fillText('INVENTORY', w / 2, 50);

        ctx.fillStyle = this.col.gold;
        ctx.font = '16px monospace';
        ctx.fillText(`Gold: ${gold || 0}`, w / 2, 80);

        ctx.textAlign = 'left';
        ctx.font = '14px monospace';

        if (!inventory || inventory.length === 0) {
            ctx.fillStyle = this.col.accent;
            ctx.fillText('Empty — explore to find items', w / 2 - 140, 120);
        } else {
            for (let i = 0; i < inventory.length; i++) {
                const item = inventory[i];
                const y = 120 + i * 28;
                ctx.fillStyle = this.col.gold;
                ctx.fillText(`[${i + 1}]`, w / 2 - 160, y);
                ctx.fillStyle = item.type === 'potion' ? this.col.potion : this.col.node;
                ctx.fillText(`${item.name} x${item.count}`, w / 2 - 120, y);
                ctx.fillStyle = this.col.accent;
                ctx.fillText(`(${item.value})`, w / 2 + 60, y);
            }
        }

        ctx.fillStyle = this.col.accent;
        ctx.font = '12px monospace';
        ctx.textAlign = 'center';
        ctx.fillText('Press I to close | Number keys to use item', w / 2, h - 40);
        ctx.textAlign = 'left';
    }

    // ─── Chapter Intro Overlay ────────────────────────────────
    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Full-screen chapter intro with name, intro text, and continue prompt

    drawChapterIntro(chapterNum, chapterData) {
        if (!chapterData) return;
        const ctx = this.ctx;
        const w = this.width, h = this.height;

        // Full backdrop
        ctx.fillStyle = chapterData.bg || 'rgba(13, 27, 42, 0.95)';
        ctx.fillRect(0, 0, w, h);
        ctx.fillStyle = 'rgba(0, 0, 0, 0.5)';
        ctx.fillRect(0, 0, w, h);

        // Chapter number
        ctx.textAlign = 'center';
        ctx.fillStyle = this.col.gold;
        ctx.font = '14px monospace';
        ctx.fillText(`— CHAPTER ${chapterNum} —`, w / 2, h / 2 - 80);

        // Chapter name
        ctx.fillStyle = '#E0FBFC';
        ctx.font = '28px monospace';
        ctx.fillText(chapterData.name, w / 2, h / 2 - 45);

        // Intro text (word-wrapped)
        ctx.fillStyle = this.col.node;
        ctx.font = '14px monospace';
        const maxLineW = w - 160;
        const words = (chapterData.intro || '').split(' ');
        let line = '';
        let lineY = h / 2;
        for (const word of words) {
            const test = line + word + ' ';
            if (ctx.measureText(test).width > maxLineW && line) {
                ctx.fillText(line.trim(), w / 2, lineY);
                line = word + ' ';
                lineY += 22;
            } else {
                line = test;
            }
        }
        if (line.trim()) ctx.fillText(line.trim(), w / 2, lineY);

        // Continue prompt (pulsing)
        const pulse = Math.sin(Date.now() / 400) * 0.3 + 0.7;
        ctx.globalAlpha = pulse;
        ctx.fillStyle = this.col.gold;
        ctx.font = '16px monospace';
        ctx.fillText('Press SPACE to enter', w / 2, h - 60);
        ctx.globalAlpha = 1;
        ctx.textAlign = 'left';
    }

    // ─── Branch Choice Overlay ──────────────────────────────
    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Branching path choice screen between chapters

    drawBranchChoice(branch) {
        if (!branch) return;
        const ctx = this.ctx;
        const w = this.width, h = this.height;

        // Dim backdrop
        ctx.fillStyle = 'rgba(13, 27, 42, 0.92)';
        ctx.fillRect(0, 0, w, h);

        ctx.textAlign = 'center';

        // Title
        ctx.fillStyle = this.col.gold;
        ctx.font = '22px monospace';
        ctx.fillText('THE PATH DIVIDES', w / 2, h / 2 - 80);

        // Branch text (word-wrapped)
        ctx.fillStyle = this.col.node;
        ctx.font = '14px monospace';
        const maxLineW = w - 160;
        const words = (branch.text || '').split(' ');
        let line = '';
        let lineY = h / 2 - 40;
        for (const word of words) {
            const test = line + word + ' ';
            if (ctx.measureText(test).width > maxLineW && line) {
                ctx.fillText(line.trim(), w / 2, lineY);
                line = word + ' ';
                lineY += 22;
            } else {
                line = test;
            }
        }
        if (line.trim()) ctx.fillText(line.trim(), w / 2, lineY);

        // Options
        const options = branch.options || [];
        for (let i = 0; i < options.length; i++) {
            const optY = h / 2 + 40 + i * 35;
            ctx.fillStyle = this.col.gold;
            ctx.font = '18px monospace';
            ctx.fillText(`[${i + 1}] ${options[i]}`, w / 2, optY);
        }

        ctx.textAlign = 'left';
    }

    // ─── Transitions ────────────────────────────────────────

    drawTransition(alpha) {
        if (alpha <= 0) return;
        this.ctx.fillStyle = `rgba(13, 27, 42, ${alpha})`;
        this.ctx.fillRect(0, 0, this.width, this.height);
    }

    // ─── Hazards ────────────────────────────────────────────

    drawHazards(hazards, state) {
        for (const h of hazards) {
            const x = this.applyCamera(h.x, state);
            const y = this.height - 100 - h.y - h.h;

            this.ctx.fillStyle = this.col.alert;
            this.ctx.strokeStyle = this.col.alert;
            this.ctx.lineWidth = 2;

            if (h.type === 'spike') {
                this.ctx.beginPath();
                this.ctx.moveTo(x, y + h.h);
                this.ctx.lineTo(x + h.w / 2, y);
                this.ctx.lineTo(x + h.w, y + h.h);
                this.ctx.closePath();
                this.ctx.stroke();
            } else if (h.type === 'lava') {
                this.ctx.fillStyle = this.col.alert;
                this.ctx.fillRect(x, y + h.h - 10, h.w, 10);
            } else if (h.type === 'mine') {
                this.ctx.beginPath();
                this.ctx.arc(x + h.w / 2, y + h.h / 2, h.w / 2, 0, Math.PI * 2);
                this.ctx.stroke();
                this.ctx.beginPath();
                this.ctx.arc(x + h.w / 2, y + h.h / 2, 4, 0, Math.PI * 2);
                this.ctx.fill();
            }
        }
    }

    // ─── Victory Line ───────────────────────────────────────

    drawVictoryLine(state) {
        const vx = this.applyCamera(state.victoryX, state);
        const y = this.height - 100;

        this.ctx.strokeStyle = this.col.gold;
        this.ctx.lineWidth = 4;
        this.ctx.beginPath();
        this.ctx.moveTo(vx, y);
        this.ctx.lineTo(vx, y - 200);
        this.ctx.stroke();

        this.ctx.fillStyle = this.col.gold;
        this.ctx.font = '20px monospace';
        this.ctx.fillText('GOAL', vx - 20, y - 210);
    }

    // ─── Glitch Effect ──────────────────────────────────────

    drawGlitchEffect() {
        const w = this.width;
        const h = this.height;

        for (let i = 0; i < 5; i++) {
            const y = Math.random() * h;
            const hSlice = Math.random() * 50;

            this.ctx.fillStyle = `rgba(${Math.random() > 0.5 ? 255 : 0}, ${Math.random() * 50}, ${Math.random() * 255}, 0.2)`;
            this.ctx.fillRect(0, y, w, hSlice);

            this.ctx.fillStyle = 'rgba(255, 0, 255, 0.5)';
            this.ctx.fillRect(Math.random() * w, Math.random() * h, 100, 2);
        }
    }

    // ─── Particles ──────────────────────────────────────────

    // Modified: 2026-02-11T22:24:00-05:00 | Author: Gemini (Antigravity) | Change: Add smoke/spark particle types for enemy death effects
    // NOTE: All AIs modifying this file must add a dated comment.
    drawParticles(particles, state) {
        if (!particles) return;

        for (const p of particles) {
            const x = this.applyCamera(p.x, state);
            const y = this.height - 100 - p.y;
            const alpha = Math.max(0, Math.min(1, p.life || 0));

            if (p.type === 'smoke') {
                // ── Smoke puff — Da Vinci copper/amber gradient ──
                const size = (p.size || 8) * (1 + (1 - alpha) * 0.6); // Expands as it fades
                this.ctx.save();
                this.ctx.globalAlpha = alpha * 0.6;
                const grad = this.ctx.createRadialGradient(x, y, 0, x, y, size);
                // Copper core → amber edge → transparent
                const hue = p.hue || 25; // 15-35 range = copper to amber
                grad.addColorStop(0, `hsla(${hue}, 80%, 45%, 0.9)`);
                grad.addColorStop(0.4, `hsla(${hue + 10}, 60%, 35%, 0.5)`);
                grad.addColorStop(1, `hsla(${hue + 20}, 40%, 25%, 0)`);
                this.ctx.fillStyle = grad;
                this.ctx.beginPath();
                this.ctx.arc(x, y, size, 0, Math.PI * 2);
                this.ctx.fill();
                this.ctx.restore();
            } else if (p.type === 'spark') {
                // ── Bright spark — gold/amber flash ──
                this.ctx.save();
                this.ctx.globalAlpha = alpha;
                const sparkSize = (p.size || 2) * alpha;
                this.ctx.fillStyle = p.color || '#FFD700';
                this.ctx.shadowBlur = 6;
                this.ctx.shadowColor = p.color || '#FFD700';
                this.ctx.fillRect(x - sparkSize / 2, y - sparkSize / 2, sparkSize, sparkSize);
                this.ctx.shadowBlur = 0;
                this.ctx.restore();
            } else if (p.type === 'glitch') {
                this.ctx.fillStyle = `hsl(${Math.random() * 360}, 100%, 50%)`;
                this.ctx.fillRect(x, y, Math.random() * 15, Math.random() * 5);
            } else {
                this.ctx.fillStyle = this.col.node;
                this.ctx.globalAlpha = alpha;
                this.ctx.fillRect(x, y, 3, 3);
                this.ctx.globalAlpha = 1.0;
            }
        }
    }
}


// ── systems.js ──────────────────────────────────────────────────
/**
 * Project Phoenix — Gameplay Systems
 * Modified: 2026-02-10T20:15:00-05:00 | Author: Claude Opus 4.6 | Change: Expand player.skills to 30 flags matching SKILL_TREE, add sprint/stealth movement modifiers
 * Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Add checksum validation, death count tracking, AI epitaph fetch, enhanced permadeath
 *
 * Handles game state, physics, input, permadeath, and particle effects.
 * Central state object consumed by renderer, combat, dungeon, and map subsystems.
 */

class ProjectPhoenixSystems {
    constructor(callbacks) {
        this.callbacks = callbacks || {};

        // Cross-references set by game.js after construction
        this.combat = null;
        this.dungeon = null;

        this.state = {
            active: false,
            gameTime: 0,
            inCombat: false,
            camera: { x: 0, y: 0 },
            player: {
                x: 100,
                y: 0,
                vx: 0,
                vy: 0,
                grounded: true,
                dead: false,
                xp: 0,
                stats: { hp: 100, maxHp: 100 },
                skills: {
                    // Core
                    survival: true,
                    // Combat branch
                    combat_1: false,
                    power_strike: false,
                    critical_hit: false,
                    shield_block: false,
                    multi_hit: false,
                    berserker_rage: false,
                    assassinate: false,
                    fortress: false,
                    // Magic branch
                    magic_1: false,
                    fireball: false,
                    heal: false,
                    lightning: false,
                    meteor: false,
                    chain_lightning: false,
                    resurrect: false,
                    // Exploration branch
                    exploration_1: false,
                    lockpick: false,
                    trapfind: false,
                    stealth: false,
                    sprint: false,
                    master_thief: false,
                    shadow_step: false,
                    // Chemistry branch
                    chemistry_1: false,
                    combustion: false,
                    potion_craft: false,
                    steam_power: false,
                    lightning_rod: false,
                    dragons_bane: false,
                    // Engineering branch
                    engineering_1: false,
                    crossbow: false,
                    fortify: false,
                    fire_bolts: false,
                    clockwork: false,
                    grand_mechanism: false
                }
            },
            input: {
                keys: {},
                mouse: { x: 0, y: 0, down: false }
            },
            inventory: [],  // { type, name, value, count }
            gold: 0,
            particles: [],
            hazards: [],
            victoryX: null
        };

        this.constants = {
            gravity: 0.5,
            jumpForce: 12,
            moveSpeed: 5,
            friction: 0.85,
            groundY: 0
        };

        this.setupInput();
        this.checkPermadeath();
    }

    // ─── Input ──────────────────────────────────────────────

    setupInput() {
        window.addEventListener('keydown', (e) => this.state.input.keys[e.code] = true);
        window.addEventListener('keyup', (e) => this.state.input.keys[e.code] = false);
        window.addEventListener('mousedown', () => this.state.input.mouse.down = true);
        window.addEventListener('mouseup', () => this.state.input.mouse.down = false);
        window.addEventListener('mousemove', (e) => {
            this.state.input.mouse.x = e.clientX;
            this.state.input.mouse.y = e.clientY;
        });
    }

    // ─── Checksum Utilities ────────────────────────────────
    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Add FNV-1a checksum for save integrity

    static computeChecksum(data) {
        // FNV-1a 32-bit hash — fast, deterministic, no crypto dependency
        const str = JSON.stringify(data);
        let hash = 0x811c9dc5;
        for (let i = 0; i < str.length; i++) {
            hash ^= str.charCodeAt(i);
            hash = Math.imul(hash, 0x01000193);
        }
        return (hash >>> 0).toString(16).padStart(8, '0');
    }

    static validateChecksum(saveObj) {
        if (!saveObj || !saveObj.checksum) return false;
        const stored = saveObj.checksum;
        const copy = { ...saveObj };
        delete copy.checksum;
        return ProjectPhoenixSystems.computeChecksum(copy) === stored;
    }

    // ─── Death Count Tracking ──────────────────────────────
    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Track death count across permadeaths for unique dialogue seeds

    getDeathCount() {
        return parseInt(localStorage.getItem('project_phoenix_deaths') || '0', 10);
    }

    incrementDeathCount() {
        const count = this.getDeathCount() + 1;
        localStorage.setItem('project_phoenix_deaths', String(count));
        return count;
    }

    // ─── Permadeath ─────────────────────────────────────────

    checkPermadeath() {
        const dead = localStorage.getItem('project_phoenix_dead');
        if (dead === 'true') {
            console.log('Systems: PERMADEATH DETECTED. User is locked out.');
            if (this.callbacks.onPermadeath) this.callbacks.onPermadeath();
        }
    }

    // ─── Game Lifecycle ─────────────────────────────────────

    startGame() {
        if (localStorage.getItem('project_phoenix_dead') === 'true') {
            console.warn('Systems: Cannot start. Subject is terminated.');
            if (this.callbacks.onPermadeath) this.callbacks.onPermadeath();
            return;
        }

        this.state.active = true;
        this.state.gameTime = 0;
        this.state.inCombat = false;
        this.resetPlayer();
        console.log('Systems: Game Started');
    }

    resetPlayer() {
        const p = this.state.player;
        p.x = 100;
        p.y = 0;
        p.vx = 0;
        p.vy = 0;
        p.grounded = true;
        p.dead = false;
        p.stats.hp = p.stats.maxHp;
        this.state.particles = [];
        this.state.camera.x = 0;
    }

    die() {
        if (this.state.player.dead) return;

        console.log('Systems: CRITICAL FAILURE. Subject Terminated.');
        this.state.player.dead = true;
        this.state.active = false;

        // Death particles
        this.spawnParticles(this.state.player.x, this.state.player.y, 40, 'glitch');

        // PERMADEATH: Wipe save, mark dead, track death count
        // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Clear save on death, increment death counter
        localStorage.removeItem('project_phoenix_save');
        localStorage.setItem('project_phoenix_dead', 'true');
        this.incrementDeathCount();

        if (this.callbacks.onDeath) this.callbacks.onDeath();
    }

    win() {
        if (this.state.player.dead) return;

        console.log('Systems: MISSION COMPLETE.');
        this.state.active = false;

        if (this.callbacks.onVictory) this.callbacks.onVictory();
    }

    reboot() {
        console.log('Systems: SYSTEM REBOOT. Clearing Permadeath state.');
        localStorage.removeItem('project_phoenix_dead');
        localStorage.removeItem('project_phoenix_save');
        this.resetPlayer();
    }

    // ─── AI Epitaph ─────────────────────────────────────────
    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Fetch AI-generated death epitaph via Ollama REST

    async fetchEpitaph(chapter, xp, deathCount) {
        const fallbacks = [
            'Another soul claimed by the Forge. The embers remember.',
            'They ventured too deep. The darkness was patient.',
            'The gears ground on. One more name lost to the machine.',
            'Ash to ash. The Forge does not mourn.',
            'So ends the chronicle. The flame flickers, but does not die.',
            'Brave, foolish, or both — the Forge cares not.',
            'The echoes of their footsteps fade. The dungeon remembers.',
            'Neither sword nor spell could save them. The Forge endures.'
        ];

        try {
            const prompt = `Write a 1-2 sentence dark fantasy epitaph for a dungeon explorer who died in chapter ${chapter} of the Forge of SLATE with ${xp} XP. Death #${deathCount}. Be poetic and ominous. No quotes.`;
            const resp = await fetch('http://127.0.0.1:11434/api/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    model: 'slate-fast',
                    prompt: prompt,
                    stream: false,
                    options: { temperature: 0.9, num_predict: 80 }
                }),
                signal: AbortSignal.timeout(4000)
            });
            if (resp.ok) {
                const data = await resp.json();
                if (data.response && data.response.trim().length > 10) {
                    return data.response.trim().replace(/"/g, '');
                }
            }
        } catch (_) { /* Ollama unavailable — use fallback */ }

        // Deterministic fallback selection using death count
        return fallbacks[(deathCount - 1) % fallbacks.length];
    }

    // ─── Update Loop ────────────────────────────────────────

    update(deltaTime) {
        // Always update particles
        this.updateParticles(deltaTime);

        if (!this.state.active) return;
        if (this.state.inCombat) return; // Freeze movement during combat

        this.state.gameTime += deltaTime;

        this.updatePlayer();
        this.updateCamera();

        // Room-aware hazard collision
        this.checkHazards();

        // Fall off world → death
        if (this.state.player.y < -500) {
            this.die();
        }
    }

    // ─── Particles ──────────────────────────────────────────

    // Modified: 2026-02-11T22:24:00-05:00 | Author: Gemini (Antigravity) | Change: Type-aware particle physics — smoke floats, sparks fall, configurable decay
    // NOTE: All AIs modifying this file must add a dated comment.
    updateParticles(dt) {
        for (let i = this.state.particles.length - 1; i >= 0; i--) {
            const p = this.state.particles[i];
            const decayRate = p.decay || 1.0;
            p.life -= dt * decayRate;
            p.x += p.vx;
            p.y += p.vy;

            if (p.type === 'smoke') {
                // Smoke drifts upward, slows down, organic waft
                p.vx *= 0.97;
                p.vy *= 0.98;
                p.x += Math.sin(p.life * 6) * 0.3; // Gentle waft
            } else if (p.type === 'spark') {
                // Sparks have gravity + friction
                p.vy -= 0.3;
                p.vx *= 0.96;
            } else {
                // Default behavior (backward compat)
                p.vy -= 0.5; // Gravity
                p.x += Math.sin(p.life * 10) * 0.5; // Waft
            }

            if (p.life <= 0) {
                this.state.particles.splice(i, 1);
            }
        }
    }

    spawnParticles(x, y, count, type) {
        for (let i = 0; i < count; i++) {
            this.state.particles.push({
                x: x,
                y: y,
                vx: (Math.random() - 0.5) * 8,
                vy: (Math.random() * 8) + 2,
                life: 0.5 + Math.random() * 0.5,
                type: type // 'spark', 'dust', 'glitch'
            });
        }
    }

    // ─── Collision ──────────────────────────────────────────

    checkHazards() {
        const p = this.state.player;
        if (p.dead) return;

        // Get hazards from current dungeon room if available
        let hazards = this.state.hazards;
        if (this.dungeon) {
            const room = this.dungeon.getCurrentRoom();
            if (room) hazards = room.hazards;
        }

        const playerBox = {
            x: p.x - 20,
            y: p.y,
            w: 40,
            h: 40
        };

        for (const h of hazards) {
            if (playerBox.x < h.x + h.w &&
                playerBox.x + playerBox.w > h.x &&
                playerBox.y < h.y + h.h &&
                playerBox.y + playerBox.h > h.y) {
                this.die();
                return;
            }
        }
    }

    // ─── Player Physics ─────────────────────────────────────

    updatePlayer() {
        const p = this.state.player;
        const k = this.state.input.keys;
        const c = this.constants;

        if (p.dead) return;

        // Movement (sprint skill increases speed)
        const moveBoost = p.skills.sprint ? 1.5 : 1;
        if (k['KeyD'] || k['ArrowRight']) p.vx += 1 * moveBoost;
        if (k['KeyA'] || k['ArrowLeft']) p.vx -= 1 * moveBoost;

        // Jump (steam_power gives higher jump)
        if ((k['Space'] || k['ArrowUp']) && p.grounded) {
            p.vy = p.skills.steam_power ? c.jumpForce * 1.3 : c.jumpForce;
            p.grounded = false;
            this.spawnParticles(p.x, p.y, 5, 'dust');
        }

        // Physics
        p.vx *= c.friction;
        p.x += p.vx;

        if (!p.grounded) {
            p.vy -= c.gravity;
            p.y += p.vy;
        } else {
            if (p.vy < -2) this.spawnParticles(p.x, p.y, 8, 'dust');
            p.vy = 0;
        }

        // Floor Collision (floor is y=0)
        if (p.y <= 0) {
            p.y = 0;
            p.grounded = true;
        }

        // Room boundary clamping (if dungeon is active)
        if (this.dungeon) {
            const room = this.dungeon.getCurrentRoom();
            if (room) {
                if (p.x < 0) p.x = 0;
                if (p.x > room.width) p.x = room.width;
            }
        }
    }

    // ─── Camera ─────────────────────────────────────────────

    updateCamera() {
        const targetX = this.state.player.x - 200;
        this.state.camera.x += (targetX - this.state.camera.x) * 0.1;
    }
}


// ── audio.js ────────────────────────────────────────────────────
// ── ProjectPhoenixAudio ─────────────────────────────────────────────
// Modified: 2026-02-12T07:30:00Z | Author: COPILOT | Change: Procedural Web Audio API sound system — zero dependencies
// Architecture: slate-coder provided skeleton, COPILOT refined oscillator lifecycle + synthesis

class ProjectPhoenixAudio {

    constructor() {
        this.ctx = null;
        this.master = null;
        this.chapter = 1;
        this.volume = 0.3;
        this.muted = false;
        this.ambientNode = null;
        this.ambientGain = null;
        this.initialized = false;
    }

    // Must call from user gesture (click/touch) to satisfy autoplay policy
    init() {
        if (this.initialized) return;
        try {
            this.ctx = new (window.AudioContext || window.webkitAudioContext)();
            this.master = this.ctx.createGain();
            this.master.gain.value = this.volume;
            this.master.connect(this.ctx.destination);
            this.initialized = true;
        } catch (e) {
            console.warn('Audio unavailable:', e.message);
        }
    }

    // Resume suspended context (mobile requires user gesture)
    resume() {
        if (this.ctx && this.ctx.state === 'suspended') {
            this.ctx.resume();
        }
    }

    // ── Sound Definitions ────────────────────────────────────────
    // Each sound creates short-lived oscillator nodes (Web Audio best practice)

    play(name) {
        if (!this.initialized || this.muted) return;
        this.resume();
        const fn = this._sounds[name];
        if (fn) fn.call(this);
    }

    get _sounds() {
        return {
            footstep:           () => this._tone('square',   120, 0.04, 0.08),
            jump:               () => this._sweep('square',  200, 500, 0.12, 0.15),
            attack_swing:       () => this._sweep('sawtooth', 300, 150, 0.10, 0.12),
            hit_enemy:          () => { this._tone('triangle', 180, 0.10, 0.06); this._noise(0.08, 0.10); },
            take_damage:        () => { this._tone('sawtooth', 100, 0.12, 0.08); this._noise(0.12, 0.15); },
            door_open:          () => this._sweep('sine',     150, 400, 0.15, 0.25),
            item_pickup:        () => { this._tone('sine', 600, 0.08, 0.06); this._tone('sine', 900, 0.08, 0.06, 0.07); },
            potion_drink:       () => this._sweep('sine',     300, 600, 0.10, 0.3),
            level_up:           () => { this._tone('sine', 400, 0.10, 0.08); this._tone('sine', 600, 0.10, 0.08, 0.1); this._tone('sine', 800, 0.12, 0.08, 0.2); },
            boss_roar:          () => { this._sweep('sawtooth', 80, 40, 0.20, 0.5); this._noise(0.15, 0.5); },
            death:              () => { this._sweep('sawtooth', 300, 50, 0.15, 0.6); this._noise(0.10, 0.4); },
            menu_select:        () => this._tone('sine',     500, 0.06, 0.05),
            chapter_transition: () => { this._sweep('sine', 200, 800, 0.10, 0.4); this._tone('triangle', 400, 0.08, 0.06, 0.3); },
            npc_talk:           () => this._tone('sine',     450 + Math.random() * 200, 0.04, 0.04),
            skill_unlock:       () => { this._tone('sine', 500, 0.08, 0.06); this._tone('sine', 750, 0.08, 0.06, 0.08); this._tone('sine', 1000, 0.10, 0.06, 0.16); },
            potion_use:         () => this._sweep('triangle', 400, 800, 0.08, 0.2),
            save_game:          () => { this._tone('sine', 600, 0.05, 0.04); this._tone('sine', 800, 0.05, 0.04, 0.06); },
        };
    }

    // ── Synthesis Primitives ─────────────────────────────────────

    _tone(wave, freq, vol, dur, delay = 0) {
        const t = this.ctx.currentTime + delay;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = wave;
        osc.frequency.setValueAtTime(freq, t);
        gain.gain.setValueAtTime(0, t);
        gain.gain.linearRampToValueAtTime(vol, t + 0.005);
        gain.gain.linearRampToValueAtTime(0, t + dur);
        osc.connect(gain);
        gain.connect(this.master);
        osc.start(t);
        osc.stop(t + dur + 0.01);
    }

    _sweep(wave, freqStart, freqEnd, vol, dur, delay = 0) {
        const t = this.ctx.currentTime + delay;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = wave;
        osc.frequency.setValueAtTime(freqStart, t);
        osc.frequency.linearRampToValueAtTime(freqEnd, t + dur);
        gain.gain.setValueAtTime(0, t);
        gain.gain.linearRampToValueAtTime(vol, t + 0.005);
        gain.gain.linearRampToValueAtTime(0, t + dur);
        osc.connect(gain);
        gain.connect(this.master);
        osc.start(t);
        osc.stop(t + dur + 0.01);
    }

    _noise(vol, dur, delay = 0) {
        const t = this.ctx.currentTime + delay;
        const bufSize = this.ctx.sampleRate * dur;
        const buf = this.ctx.createBuffer(1, bufSize, this.ctx.sampleRate);
        const data = buf.getChannelData(0);
        for (let i = 0; i < bufSize; i++) {
            data[i] = (Math.random() * 2 - 1) * 0.5;
        }
        const src = this.ctx.createBufferSource();
        const gain = this.ctx.createGain();
        src.buffer = buf;
        gain.gain.setValueAtTime(0, t);
        gain.gain.linearRampToValueAtTime(vol, t + 0.005);
        gain.gain.linearRampToValueAtTime(0, t + dur);
        src.connect(gain);
        gain.connect(this.master);
        src.start(t);
    }

    // ── Ambient Background ───────────────────────────────────────
    // Low drone that shifts per chapter — gives each area a distinct sonic feel

    setChapter(num) {
        this.chapter = num;
        if (!this.initialized) return;
        this._startAmbient();
    }

    _startAmbient() {
        this._stopAmbient();

        // Chapter-specific drone frequencies (Hz)
        const drones = {
            1: [55, 82],     // The Crucible — deep, grounding
            2: [65, 98],     // Chemical Depths — slightly unsettling
            3: [73, 110],    // Clockwork Halls — mechanical hum
            4: [82, 123],    // Dragon's Forge — rising tension
            5: [49, 73],     // Aetherwyrm's Lair — ominous low
        };
        const [f1, f2] = drones[this.chapter] || drones[1];

        this.ambientGain = this.ctx.createGain();
        this.ambientGain.gain.value = 0;
        this.ambientGain.connect(this.master);

        // Two detuned oscillators for rich drone
        const osc1 = this.ctx.createOscillator();
        const osc2 = this.ctx.createOscillator();
        osc1.type = 'sine';
        osc2.type = 'sine';
        osc1.frequency.value = f1;
        osc2.frequency.value = f2;

        // Low-pass filter for warmth
        const filter = this.ctx.createBiquadFilter();
        filter.type = 'lowpass';
        filter.frequency.value = 200;

        osc1.connect(filter);
        osc2.connect(filter);
        filter.connect(this.ambientGain);

        osc1.start();
        osc2.start();

        // Fade in over 2 seconds
        this.ambientGain.gain.linearRampToValueAtTime(0.04, this.ctx.currentTime + 2);

        this.ambientNode = { osc1, osc2, filter };
    }

    _stopAmbient() {
        if (this.ambientNode) {
            try {
                this.ambientNode.osc1.stop();
                this.ambientNode.osc2.stop();
            } catch (e) { /* already stopped */ }
            this.ambientNode = null;
        }
        if (this.ambientGain) {
            this.ambientGain.disconnect();
            this.ambientGain = null;
        }
    }

    // ── Volume Control ───────────────────────────────────────────

    setVolume(v) {
        this.volume = Math.max(0, Math.min(1, v));
        if (this.master) {
            this.master.gain.setValueAtTime(this.volume, this.ctx.currentTime);
        }
    }

    toggleMute() {
        this.muted = !this.muted;
        if (this.master) {
            this.master.gain.setValueAtTime(this.muted ? 0 : this.volume, this.ctx.currentTime);
        }
        return this.muted;
    }
}


// ── lighting.js ─────────────────────────────────────────────────
/**
 * Project Phoenix — Dynamic Lighting System
 * Modified: 2026-02-12T07:45:00Z | Author: COPILOT | Change: Create offscreen lightmap-based 2D lighting with chapter ambience
 *
 * Architecture: slate-coder designed API, COPILOT implemented compositing.
 * Uses an offscreen canvas as a "darkness layer". Radial gradients punch
 * light holes through the darkness using destination-out compositing.
 * The result is overlaid on the game canvas with multiply blending.
 *
 * Performance: One offscreen canvas, ~5-10 gradient draws per frame.
 * Runs at 60fps on mid-range hardware (no WebGL required).
 */

class ProjectPhoenixLighting {
    constructor() {
        this.lights = [];
        this.playerLight = { x: 0, y: 0, radius: 140, flicker: 0 };
        this.ambientDarkness = 0.7;    // 0 = full bright, 1 = pitch black
        this.ambientColor = [13, 27, 42]; // Matches SLATE bg (#0D1B2A)
        this.enabled = true;
        this.chapter = 1;

        // Offscreen lightmap canvas (created on first render)
        this._lightCanvas = null;
        this._lightCtx = null;
        this._w = 0;
        this._h = 0;
        this._time = 0;
    }

    // ── Setup ──────────────────────────────────────────────────

    /** Ensure offscreen canvas matches game size */
    _ensureCanvas(w, h) {
        if (this._lightCanvas && this._w === w && this._h === h) return;
        this._lightCanvas = document.createElement('canvas');
        this._lightCanvas.width = w;
        this._lightCanvas.height = h;
        this._lightCtx = this._lightCanvas.getContext('2d');
        this._w = w;
        this._h = h;
    }

    // ── Light Management ───────────────────────────────────────

    /**
     * Add a light source for the current frame.
     * Call this each frame for persistent lights (torches, braziers).
     * @param {number} x - Center X
     * @param {number} y - Center Y
     * @param {number} radius - Light radius in pixels
     * @param {string} color - CSS color for the light center (e.g. 'rgba(255,180,60,1)')
     * @param {number} [intensity=1] - Brightness multiplier (0-1)
     */
    addLight(x, y, radius, color, intensity = 1) {
        this.lights.push({ x, y, radius, color, intensity });
    }

    /** Clear all frame lights (call at start of each frame) */
    clearLights() {
        this.lights.length = 0;
    }

    // ── Chapter Ambience ───────────────────────────────────────

    /**
     * Set chapter-specific ambient lighting.
     * Each chapter has a different darkness level and tint.
     */
    setChapter(num) {
        this.chapter = num;
        switch (num) {
            case 1: // The Ember Depths — warm, moderate darkness
                this.ambientDarkness = 0.65;
                this.ambientColor = [30, 15, 8];
                break;
            case 2: // The Verdant Hollow — greenish, lighter
                this.ambientDarkness = 0.55;
                this.ambientColor = [8, 25, 15];
                break;
            case 3: // The Crystal Spire — blue-white, bright
                this.ambientDarkness = 0.50;
                this.ambientColor = [10, 15, 35];
                break;
            case 4: // The Shadow Forge — very dark, purple tint
                this.ambientDarkness = 0.80;
                this.ambientColor = [20, 5, 25];
                break;
            case 5: // The Aether Summit — ethereal, moderate
                this.ambientDarkness = 0.60;
                this.ambientColor = [5, 10, 30];
                break;
            default:
                this.ambientDarkness = 0.70;
                this.ambientColor = [13, 27, 42];
        }
    }

    // ── Per-Frame Update ───────────────────────────────────────

    /**
     * Update player light position and flicker.
     * @param {number} playerX - Player screen X
     * @param {number} playerY - Player screen Y
     * @param {number} dt - Delta time in seconds
     * @param {object} room - Current room object (for auto-placing torches)
     */
    update(playerX, playerY, dt, room) {
        this.playerLight.x = playerX;
        this.playerLight.y = playerY;
        this._time += dt;

        // Organic torch flicker using layered sine waves
        this.playerLight.flicker =
            Math.sin(this._time * 8.0) * 4 +
            Math.sin(this._time * 13.7) * 3 +
            Math.sin(this._time * 21.3) * 2;

        // Auto-place room lights (torches at doors, brazier at center)
        if (room) {
            this._addRoomLights(room);
        }
    }

    /**
     * Automatically add lights based on room layout.
     * Torches at every door, a central brazier, boss rooms get extra drama.
     */
    _addRoomLights(room) {
        const groundY = room.groundY || (this._h * 0.75);
        const flickerA = Math.sin(this._time * 6.0) * 3;
        const flickerB = Math.sin(this._time * 9.5) * 2;

        // Torch at each door
        if (room.doors) {
            for (let i = 0; i < room.doors.length; i++) {
                const door = room.doors[i];
                const dx = door.x + (door.w || 30) / 2;
                const f = (i % 2 === 0) ? flickerA : flickerB;
                this.addLight(dx, groundY - 30, 90 + f, 'rgba(255,160,40,1)', 0.8);
            }
        }

        // Central room light (dim)
        const cx = (room.width || this._w) / 2;
        this.addLight(cx, groundY - 20, 70 + flickerB, 'rgba(200,180,120,1)', 0.4);

        // Boss room: dramatic side lights
        if (room.type === 'boss') {
            this.addLight(cx - 120, groundY - 60, 130, 'rgba(200,30,30,1)', 0.7);
            this.addLight(cx + 120, groundY - 60, 130, 'rgba(150,20,180,1)', 0.7);
        }

        // NPC rooms: warm glow
        if (room.npcs && room.npcs.length > 0) {
            for (const npc of room.npcs) {
                this.addLight(npc.x, groundY - 20, 80, 'rgba(255,220,150,1)', 0.5);
            }
        }
    }

    // ── Rendering ──────────────────────────────────────────────

    /**
     * Render the lighting overlay onto the game canvas.
     * Call this AFTER all game elements are drawn.
     * @param {CanvasRenderingContext2D} ctx - The game's canvas context
     */
    render(ctx) {
        if (!this.enabled) return;

        const w = ctx.canvas.width;
        const h = ctx.canvas.height;
        this._ensureCanvas(w, h);

        const lctx = this._lightCtx;

        // Step 1: Fill lightmap with chapter-tinted darkness
        const [r, g, b] = this.ambientColor;
        lctx.globalCompositeOperation = 'source-over';
        lctx.fillStyle = `rgba(${r},${g},${b},${this.ambientDarkness})`;
        lctx.fillRect(0, 0, w, h);

        // Step 2: Punch light holes using destination-out
        lctx.globalCompositeOperation = 'destination-out';

        // Player's torch (with flicker)
        const pl = this.playerLight;
        const pRadius = pl.radius + pl.flicker;
        this._drawLight(lctx, pl.x, pl.y, pRadius, 1.0);

        // Room & dynamic lights
        for (const light of this.lights) {
            this._drawLight(lctx, light.x, light.y, light.radius, light.intensity);
        }

        // Step 3: Reset compositing and overlay lightmap onto game
        lctx.globalCompositeOperation = 'source-over';
        ctx.save();
        ctx.globalCompositeOperation = 'multiply';
        ctx.drawImage(this._lightCanvas, 0, 0);
        ctx.restore();
    }

    /**
     * Draw a single radial light "hole" in the darkness.
     * Uses a radial gradient from opaque center to transparent edge.
     */
    _drawLight(lctx, x, y, radius, intensity) {
        if (radius <= 0) return;
        const grad = lctx.createRadialGradient(x, y, 0, x, y, radius);
        grad.addColorStop(0, `rgba(0,0,0,${intensity})`);
        grad.addColorStop(0.4, `rgba(0,0,0,${intensity * 0.6})`);
        grad.addColorStop(1, 'rgba(0,0,0,0)');
        lctx.fillStyle = grad;
        lctx.beginPath();
        lctx.arc(x, y, radius, 0, Math.PI * 2);
        lctx.fill();
    }

    // ── Controls ───────────────────────────────────────────────

    /** Toggle lighting on/off (for debug or accessibility) */
    toggle() {
        this.enabled = !this.enabled;
    }

    /** Adjust ambient darkness (0 = bright, 1 = pitch black) */
    setDarkness(level) {
        this.ambientDarkness = Math.max(0, Math.min(1, level));
    }
}


// ── rooms.js ────────────────────────────────────────────────────
/**
 * Project Phoenix - Dungeon Room System
 * Procedural rooms with platforms, hazards, enemies, items, NPC spawns, and door transitions.
 * Generated with assistance from slate-coder (Ollama local), fixed by Claude Opus 4.6.
 * Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add NPC spawn system — 5 NPC types mapped to room types and SLATE tiers
 * Modified: 2026-02-12T00:10:00Z | Author: COPILOT | Change: Add 5-chapter story progression with chapter-specific bosses, room configs, and branching
 */

// ── NPC Definitions (mapped to SLATE permission tiers) ──────────
const NPC_DEFS = {
    sage:            { name: 'The Sage',               icon: '🧙', tier: 0, rooms: ['start'],    topics: ['help', 'lore', 'warning'] },
    alchemist:       { name: 'The Alchemist',          icon: '⚗️', tier: 1, rooms: ['corridor'],  topics: ['help', 'trade', 'lore'] },
    blacksmith:      { name: 'The Blacksmith',         icon: '⚒️', tier: 2, rooms: ['chamber'],   topics: ['help', 'trade', 'lore'] },
    architect:       { name: 'The Architect',          icon: '📐', tier: 4, rooms: ['treasure'],  topics: ['help', 'lore'] },
    aetherwyrm_echo: { name: 'Echo of the Aetherwyrm', icon: '🐉', tier: 5, rooms: ['boss'],     topics: ['warning', 'taunt'] },
};

// ── Chapter Definitions (5-chapter story arc — spec 028) ────────
// Modified: 2026-02-12T00:10:00Z | Author: COPILOT | Change: Define 5 chapters with bosses, enemies, room configs
const CHAPTERS = {
    1: {
        name: 'Village Ruins',
        intro: 'The village lies in ashes. Goblins have overrun the forge district. Only the faintest glow of the ancient bellows remains...',
        rooms: ['start', 'corridor', 'chamber', 'corridor', 'boss'],
        boss: { name: 'Goblin Tinker', maxHp: 40, ac: 13, atk: 4, dmg: 5, xp: 30 },
        enemies: [
            { name: 'Goblin Scout', maxHp: 12, ac: 11, atk: 2, dmg: 3, xp: 8 },
            { name: 'Goblin Arsonist', maxHp: 15, ac: 10, atk: 3, dmg: 4, xp: 12 }
        ],
        roomNames: { start: 'Ruined Entrance', corridor: 'Ash-Covered Path', chamber: 'Broken Smithy', boss: 'Tinker\'s Workshop' },
        bg: '#1A0F0A',
        branch: { text: 'The tunnel splits. Left descends into darkness. Right glows with forge-light.', options: ['The Dark Descent', 'The Glowing Forge'] }
    },
    2: {
        name: 'The Descent',
        intro: 'Deeper you go, where the dead walk and bones line the walls. A forge hammer echoes from below — something is being built...',
        rooms: ['start', 'corridor', 'chamber', 'treasure', 'corridor', 'boss'],
        boss: { name: 'Skeleton Forgemaster', maxHp: 65, ac: 14, atk: 5, dmg: 7, xp: 45 },
        enemies: [
            { name: 'Skeleton Warrior', maxHp: 22, ac: 13, atk: 3, dmg: 5, xp: 15 },
            { name: 'Bone Archer', maxHp: 16, ac: 12, atk: 4, dmg: 4, xp: 12 },
            { name: 'Tomb Guardian', maxHp: 30, ac: 14, atk: 4, dmg: 6, xp: 20 }
        ],
        roomNames: { start: 'Crypt Entrance', corridor: 'Bone Corridor', chamber: 'Catacombs', treasure: 'Tomb Vault', boss: 'The Dead Forge' },
        bg: '#0A0A1A',
        branch: { text: 'The Forgemaster\'s notes reveal two paths deeper. The Workshops — or the Abandoned Mines.', options: ['The Workshops', 'The Abandoned Mines'] }
    },
    3: {
        name: 'The Workshops',
        intro: 'Gears grind. Steam hisses. Forgotten automatons still patrol the assembly lines of a civilization long past...',
        rooms: ['start', 'corridor', 'chamber', 'chamber', 'treasure', 'corridor', 'boss'],
        boss: { name: 'Clockwork Golem', maxHp: 90, ac: 16, atk: 6, dmg: 8, xp: 60 },
        enemies: [
            { name: 'Steam Spider', maxHp: 18, ac: 12, atk: 3, dmg: 4, xp: 14 },
            { name: 'Clockwork Sentry', maxHp: 28, ac: 15, atk: 5, dmg: 6, xp: 22 },
            { name: 'Gear Wraith', maxHp: 35, ac: 13, atk: 4, dmg: 7, xp: 25 }
        ],
        roomNames: { start: 'Assembly Gate', corridor: 'Steam Tunnels', chamber: 'Gear Chamber', treasure: 'Component Vault', boss: 'The Great Engine' },
        bg: '#0F1A0F',
        branch: { text: 'The Golem\'s core reveals a map. The Dragon\'s Forge lies ahead — through fire or through shadow.', options: ['Path of Fire', 'Path of Shadow'] }
    },
    4: {
        name: 'Dragon\'s Forge',
        intro: 'The heat is unbearable. Rivers of molten metal flow between obsidian pillars. The Dragon\'s servants are everywhere...',
        rooms: ['start', 'corridor', 'chamber', 'treasure', 'chamber', 'corridor', 'treasure', 'boss'],
        boss: { name: 'Drake Lieutenant', maxHp: 120, ac: 17, atk: 7, dmg: 10, xp: 80 },
        enemies: [
            { name: 'Fire Imp', maxHp: 20, ac: 11, atk: 4, dmg: 5, xp: 16 },
            { name: 'Lava Hound', maxHp: 35, ac: 14, atk: 5, dmg: 7, xp: 28 },
            { name: 'Drake Guard', maxHp: 45, ac: 16, atk: 6, dmg: 8, xp: 35 },
            { name: 'Inferno Mage', maxHp: 25, ac: 12, atk: 7, dmg: 9, xp: 30 }
        ],
        roomNames: { start: 'Obsidian Gate', corridor: 'Lava Channels', chamber: 'Forge Hall', treasure: 'Dragon Hoard', boss: 'Lieutenant\'s Throne' },
        bg: '#1A0A00',
        branch: { text: 'The Lieutenant falls. Beyond lies the Final Chamber. There is no turning back.', options: ['Face the Aetherwyrm'] }
    },
    5: {
        name: 'The Final Chamber',
        intro: 'The air itself burns with ancient power. The Aetherwyrm awaits — the source of all creation and destruction in the Forge...',
        rooms: ['start', 'corridor', 'chamber', 'treasure', 'corridor', 'chamber', 'treasure', 'corridor', 'boss'],
        boss: { name: 'The Aetherwyrm', maxHp: 200, ac: 19, atk: 9, dmg: 14, xp: 150 },
        enemies: [
            { name: 'Wyrm Cultist', maxHp: 30, ac: 13, atk: 5, dmg: 6, xp: 22 },
            { name: 'Aether Shade', maxHp: 40, ac: 15, atk: 6, dmg: 8, xp: 30 },
            { name: 'Corrupted Golem', maxHp: 50, ac: 16, atk: 7, dmg: 9, xp: 40 },
            { name: 'Dragon Aspect', maxHp: 60, ac: 17, atk: 8, dmg: 11, xp: 50 }
        ],
        roomNames: { start: 'Threshold of Eternity', corridor: 'Aether Corridor', chamber: 'Soul Furnace', treasure: 'Primordial Cache', boss: 'The Aetherwyrm\'s Crucible' },
        bg: '#0A001A',
        branch: null
    }
};

class DungeonRoom {
    constructor(id, type, config = {}) {
        this.id = id;
        this.type = type; // 'start' | 'corridor' | 'chamber' | 'treasure' | 'boss'
        this.width = config.width || 800;
        this.height = config.height || 400;
        this.name = config.name || `Room ${id}`;
        this.cleared = false;
        this.visited = false;
        this.doors = [];      // { side, targetRoom, x, y, w, h }
        this.platforms = [];
        this.hazards = [];
        this.enemies = [];
        this.items = [];
        this.npcs = [];       // { key, name, icon, tier, x, y, topics, talked }
        this.background = config.background || '#0D1B2A';
    }

    generateNPCs() {
        // Spawn NPCs that match this room type
        for (const [key, def] of Object.entries(NPC_DEFS)) {
            if (!def.rooms.includes(this.type)) continue;
            // 80% chance to spawn in matching room (always for start/boss)
            if (this.type !== 'start' && this.type !== 'boss' && Math.random() > 0.8) continue;
            this.npcs.push({
                key,
                name: def.name,
                icon: def.icon,
                tier: def.tier,
                x: Math.floor(Math.random() * (this.width - 200)) + 100,
                y: 0,
                topics: [...def.topics],
                talked: false,
            });
        }
    }

    generatePlatforms() {
        const count = Math.floor(Math.random() * 4) + 3;
        for (let i = 0; i < count; i++) {
            this.platforms.push({
                x: Math.floor(Math.random() * (this.width - 200)) + 50,
                y: Math.floor(Math.random() * 250) + 50,
                w: Math.floor(Math.random() * 140) + 60,
                h: 16
            });
        }
    }

    generateHazards(floor) {
        const count = Math.floor(Math.random() * 3) + 1;
        for (let i = 0; i < count; i++) {
            let type = 'spike';
            if (floor >= 3 && Math.random() < 0.3) type = 'mine';
            else if (floor >= 2 && Math.random() < 0.4) type = 'lava';
            this.hazards.push({
                x: Math.floor(Math.random() * (this.width - 100)) + 50,
                y: 0, w: 50, h: 50, type
            });
        }
    }

    generateEnemies(floor, chapterEnemies, chapterBoss) {
        if (this.type === 'start') return;
        const count = Math.floor(Math.random() * 3);
        // Modified: 2026-02-12T00:10:00Z | Author: COPILOT | Change: Use chapter-specific enemy types and bosses
        const types = chapterEnemies || [
            { name: 'Skeleton', maxHp: 20, ac: 12, atk: 3, dmg: 4, xp: 15 },
            { name: 'Slime',    maxHp: 15, ac: 10, atk: 2, dmg: 3, xp: 10 }
        ];
        for (let i = 0; i < count; i++) {
            const template = types[Math.floor(Math.random() * Math.min(types.length, Math.max(1, floor)))];
            this.enemies.push({
                ...template,
                x: Math.floor(Math.random() * (this.width - 100)) + 100,
                y: 0, alive: true
            });
        }
        if (this.type === 'boss') {
            const boss = chapterBoss || { name: 'Dragon', maxHp: 100, ac: 16, atk: 8, dmg: 10, xp: 50 };
            this.enemies.push({
                ...boss,
                x: this.width / 2, y: 0, alive: true
            });
        }
    }

    generateItems(type) {
        if (type !== 'treasure' && type !== 'chamber') return;
        const count = type === 'treasure' ? Math.floor(Math.random() * 2) + 1 : (Math.random() < 0.3 ? 1 : 0);
        for (let i = 0; i < count; i++) {
            const isPotion = Math.random() < 0.5;
            this.items.push({
                x: Math.floor(Math.random() * (this.width - 100)) + 50,
                y: 0,
                type: isPotion ? 'potion' : 'gold',
                value: isPotion ? 20 : Math.floor(Math.random() * 41) + 10,
                collected: false
            });
        }
    }
}

class DungeonSystem {
    constructor(systems) {
        this.systems = systems;
        this.rooms = new Map();
        this.currentRoomId = 0;
        this.totalRooms = 0;
        this.dungeonGenerated = false;
        this.transitionTimer = 0;
        this.transitioning = false;
        this.transitionTarget = null;
        this.transitionAlpha = 0;
        this.roomsCleared = 0;
        // Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Add DungeonMap reference for minimap/fog-of-war
        this.map = null; // Set after DungeonMap is instantiated
    }

    // Modified: 2026-02-12T00:10:00Z | Author: COPILOT | Change: Chapter-aware dungeon generation with chapter-specific rooms, enemies, bosses
    generate(floorNumber) {
        this.rooms.clear();
        const chapter = CHAPTERS[floorNumber] || CHAPTERS[1];
        this.currentChapter = floorNumber;

        const sequence = chapter.rooms || ['start', 'corridor', 'chamber', 'boss'];

        // Track room-type counters for unique naming
        const typeCounters = {};

        for (let i = 0; i < sequence.length; i++) {
            const type = sequence[i];
            typeCounters[type] = (typeCounters[type] || 0) + 1;
            const room = new DungeonRoom(i, type, {
                width: this._roomWidth(type),
                name: this._chapterRoomName(chapter, type, typeCounters[type], i),
                background: chapter.bg
            });
            room.generatePlatforms();
            room.generateHazards(floorNumber);
            room.generateEnemies(floorNumber, chapter.enemies, chapter.boss);
            room.generateItems(type);
            room.generateNPCs();

            if (i > 0) {
                room.doors.push({ side: 'left', targetRoom: i - 1, x: 0, y: 0, w: 30, h: 60 });
                this.rooms.get(i - 1).doors.push({
                    side: 'right', targetRoom: i,
                    x: this.rooms.get(i - 1).width - 30, y: 0, w: 30, h: 60
                });
            }
            this.rooms.set(i, room);
        }

        this.totalRooms = sequence.length;
        this.currentRoomId = 0;
        this.dungeonGenerated = true;
        this.rooms.get(0).visited = true;
        // Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Invalidate minimap layout on dungeon generation
        if (this.map) this.map.invalidateLayout();
    }

    _roomWidth(type) {
        switch (type) {
            case 'start': return 600;
            case 'corridor': return Math.floor(Math.random() * 400) + 800;
            case 'chamber': return Math.floor(Math.random() * 500) + 1000;
            case 'treasure': return 600;
            case 'boss': return 1500;
            default: return 800;
        }
    }

    _roomName(type, index, floor) {
        switch (type) {
            case 'start': return 'Entrance Hall';
            case 'corridor': return `Passage ${index}`;
            case 'chamber': return `Chamber ${index}`;
            case 'treasure': return 'Treasury';
            case 'boss': return 'Dragon Lair';
            default: return `Room ${index}`;
        }
    }

    // Modified: 2026-02-12T00:10:00Z | Author: COPILOT | Change: Chapter-specific room names from CHAPTERS definition
    _chapterRoomName(chapter, type, typeCount, index) {
        const names = chapter.roomNames || {};
        const baseName = names[type] || this._roomName(type, index, 1);
        // Append counter if multiple rooms of same type
        return typeCount > 1 ? `${baseName} ${typeCount}` : baseName;
    }

    getChapterData() {
        return CHAPTERS[this.currentChapter] || null;
    }

    getCurrentRoom() {
        return this.rooms.get(this.currentRoomId) || null;
    }

    transitionToRoom(targetRoomId) {
        if (this.transitioning || !this.rooms.has(targetRoomId)) return;
        this.transitionTarget = targetRoomId;
        this.transitioning = true;
        this.transitionTimer = 0;
        this.transitionAlpha = 0;
    }

    update(deltaTime) {
        if (!this.transitioning) return;
        this.transitionTimer += deltaTime;
        this.transitionAlpha = Math.min(1, this.transitionTimer / 0.5);
        if (this.transitionTimer > 0.5) {
            this.currentRoomId = this.transitionTarget;
            const room = this.getCurrentRoom();
            if (room) room.visited = true;
        }
        if (this.transitionTimer > 1.0) {
            this.transitioning = false;
            this.transitionAlpha = 0;
        }
    }
}


// ── combat.js ───────────────────────────────────────────────────
/**
 * Project Phoenix — Combat System
 * Modified: 2026-02-10T20:20:00-05:00 | Author: Claude Opus 4.6 | Change: Expand getPlayerStats to handle all 30 skills — combat, magic, chemistry, engineering bonuses
 *
 * d20-based turn-based combat with hit/miss, damage, and death.
 * Integrates with systems.js state and renderer.js for battle UI.
 */

class CombatSystem {
    constructor(systems) {
        this.systems = systems;
        this.active = false;
        this.turn = 'player'; // 'player' | 'enemy'
        this.turnPhase = 'idle'; // 'idle' | 'rolling' | 'resolving' | 'animating' | 'victory'
        this.currentEnemy = null;
        this.combatLog = [];
        this.rollResult = null;
        this.animTimer = 0;
        this.shakeTimer = 0;
        this.damageFlash = 0;
        this.playerDamageFlash = 0;
        this.victoryTimer = 0;
        this.selectedAction = 0; // 0=Attack, 1=Skill, 2=Flee
    }

    /** Roll a d20 die */
    d20() {
        return Math.floor(Math.random() * 20) + 1;
    }

    /** Roll NdS dice (e.g., 2d6) */
    roll(count, sides) {
        let total = 0;
        for (let i = 0; i < count; i++) {
            total += Math.floor(Math.random() * sides) + 1;
        }
        return total;
    }

    /** Get player combat stats (including skill bonuses from all 30 skills) */
    getPlayerStats() {
        const p = this.systems.state.player;
        const skills = p.skills || {};
        let atk = 3;       // Base attack modifier
        let def = 10;      // Base AC
        let dmgBonus = 0;
        let critRange = 20; // Natural 20 = crit
        let healPerTurn = 0;
        let bonusVsDragon = 0;

        // Core
        if (skills.survival) { def += 1; }

        // Combat branch
        if (skills.power_strike) { dmgBonus += 2; }
        if (skills.critical_hit) { critRange = 19; }    // Crit on 19-20
        if (skills.shield_block) { def += 2; }
        if (skills.multi_hit) { atk += 1; }
        if (skills.berserker_rage) { dmgBonus += 4; def -= 2; } // Glass cannon
        if (skills.assassinate) { critRange = Math.min(critRange, 17); } // Crit on 17-20
        if (skills.fortress) { def += 4; }

        // Magic branch
        if (skills.fireball) { dmgBonus += 1; }         // Fire bonus
        if (skills.heal) { healPerTurn = 2; }            // Regen per turn
        if (skills.lightning) { atk += 1; }              // Shock precision
        if (skills.meteor) { dmgBonus += 3; }            // AoE devastation
        if (skills.chain_lightning) { atk += 2; }        // Multi-target
        if (skills.resurrect) { healPerTurn += 3; }      // Strong regen

        // Exploration branch (mostly non-combat, small bonuses)
        if (skills.stealth) { atk += 1; }               // Sneak attack
        if (skills.shadow_step) { def += 2; }            // Evasion

        // Chemistry branch
        if (skills.combustion) { dmgBonus += 1; }        // Fire dmg
        if (skills.potion_craft) { healPerTurn += 1; }   // Potion regen
        if (skills.steam_power) { atk += 1; }            // Mechanized strikes
        if (skills.lightning_rod) { dmgBonus += 2; }     // Electric surge
        if (skills.dragons_bane) { bonusVsDragon = 10; } // Dragon killer

        // Engineering branch
        if (skills.crossbow) { atk += 1; }              // Ranged accuracy
        if (skills.fortify) { def += 2; }               // Structural defense
        if (skills.fire_bolts) { dmgBonus += 2; }       // Incendiary bolts
        if (skills.clockwork) { atk += 1; def += 1; }   // Companion assist
        if (skills.grand_mechanism) { dmgBonus += 3; def += 3; } // Ultimate engineer

        return {
            atk, def, dmgBonus, critRange, healPerTurn, bonusVsDragon,
            maxHp: p.stats.maxHp, hp: p.stats.hp
        };
    }

    /** Start combat encounter with an enemy */
    startCombat(enemy) {
        this.active = true;
        this.turn = 'player';
        this.turnPhase = 'idle';
        this.selectedAction = 0;
        this.combatLog = [];
        this.currentEnemy = {
            ...enemy,
            hp: enemy.maxHp,
            shaking: false
        };
        this.log(`⚔️ ${enemy.name} appears!`);
        this.log(`Your turn — choose an action.`);

        // Pause world movement
        this.systems.state.inCombat = true;
    }

    // Modified: 2026-02-11T22:24:00-05:00 | Author: Gemini (Antigravity) | Change: Spawn smoke/spark particles on enemy defeat
    // NOTE: All AIs modifying this file must add a dated comment.
    /** End combat (victory or flee) */
    endCombat(victory) {
        if (victory && this.currentEnemy) {
            const xpGain = this.currentEnemy.xp || 10;
            this.systems.state.player.xp = (this.systems.state.player.xp || 0) + xpGain;
            this.log(`🏆 Victory! +${xpGain} XP`);
            this.victoryTimer = 1.5;

            // ── Smoke death effect — copper/amber puffs + gold sparks ──
            const px = this.systems.state.player.x;
            const particles = this.systems.state.particles;

            // 15 smoke puffs — organic upward drift
            for (let i = 0; i < 15; i++) {
                particles.push({
                    type: 'smoke',
                    x: px + (Math.random() - 0.5) * 50,
                    y: (Math.random() * 30) + 10, // Above ground
                    vx: (Math.random() - 0.5) * 1.2,
                    vy: Math.random() * 2.5 + 1.0, // Drift upward
                    life: 1.0,
                    decay: 0.3 + Math.random() * 0.3, // 0.3-0.6 per sec
                    size: 6 + Math.random() * 10,
                    hue: 15 + Math.random() * 20 // 15-35 copper→amber range
                });
            }

            // 8 sparks — fast outward burst
            for (let i = 0; i < 8; i++) {
                const angle = (Math.PI * 2 * i) / 8 + Math.random() * 0.3;
                particles.push({
                    type: 'spark',
                    x: px + (Math.random() - 0.5) * 20,
                    y: 20 + Math.random() * 10,
                    vx: Math.cos(angle) * (3 + Math.random() * 2),
                    vy: Math.sin(angle) * (2 + Math.random()) + 1.5,
                    life: 1.0,
                    decay: 1.2 + Math.random() * 0.5, // Fast fade
                    size: 2 + Math.random() * 2,
                    color: ['#FFD700', '#B85A3C', '#FFA500', '#FF8C00'][Math.floor(Math.random() * 4)]
                });
            }
        }
        this.turnPhase = 'victory';
    }

    /** Finalize combat cleanup */
    finalizeCombat() {
        this.active = false;
        this.currentEnemy = null;
        this.systems.state.inCombat = false;
        this.combatLog = [];
    }

    /** Add message to combat log */
    log(msg) {
        this.combatLog.push(msg);
        if (this.combatLog.length > 8) this.combatLog.shift();
    }

    /** Player attacks enemy */
    playerAttack() {
        if (this.turnPhase !== 'idle' || this.turn !== 'player') return;

        this.turnPhase = 'rolling';
        this.animTimer = 0.6;

        const stats = this.getPlayerStats();
        const attackRoll = this.d20();
        const totalAttack = attackRoll + stats.atk;
        const enemy = this.currentEnemy;

        this.rollResult = { roll: attackRoll, total: totalAttack, target: enemy.ac };

        // Dragon's Bane bonus
        const dragonBonus = (enemy.name === 'Dragon' && stats.bonusVsDragon) ? stats.bonusVsDragon : 0;
        const isCrit = attackRoll >= stats.critRange;

        if (attackRoll === 1) {
            // Critical miss
            this.log(`🎲 Rolled 1 — CRITICAL MISS!`);
        } else if (totalAttack >= enemy.ac) {
            // Hit — apply crit multiplier and dragon bonus
            let damage = this.roll(1, 8) + stats.dmgBonus + dragonBonus;
            if (isCrit) damage = Math.floor(damage * 2);
            enemy.hp = Math.max(0, enemy.hp - damage);
            const tag = isCrit ? 'CRITICAL HIT' : 'HIT';
            const dragonTag = dragonBonus > 0 ? " (Dragon's Bane!)" : '';
            this.log(`🎲 Rolled ${attackRoll} — ${tag}! ${damage} damage${dragonTag}`);
        } else {
            // Miss
            this.log(`🎲 Rolled ${attackRoll} — MISS!`);
        }

        // Heal per turn (from heal/resurrect/potion_craft)
        if (stats.healPerTurn > 0) {
            const p = this.systems.state.player;
            const healed = Math.min(stats.healPerTurn, p.stats.maxHp - p.stats.hp);
            if (healed > 0) {
                p.stats.hp += healed;
                this.log(`💚 Regenerated ${healed} HP`);
            }
        }

        if (enemy.hp <= 0) {
            this.endCombat(true);
        } else {
            this.turnPhase = 'resolving';
            setTimeout(() => { this.enemyTurn(); }, 1000);
        }
    }

    /** Enemy attacks player */
    enemyAttack() {
        if (this.turnPhase !== 'idle' || this.turn !== 'enemy') return;

        this.turnPhase = 'rolling';
        this.animTimer = 0.6;

        const enemy = this.currentEnemy;
        const attackRoll = this.d20();
        const totalAttack = attackRoll + (enemy.atk || 3);
        const playerStats = this.getPlayerStats();

        this.rollResult = { roll: attackRoll, total: totalAttack, target: playerStats.def };

        if (totalAttack >= playerStats.def) {
            // Hit — mutate actual player state, not the local copy
            const damage = enemy.dmg || this.roll(1, 6);
            const p = this.systems.state.player;
            p.stats.hp = Math.max(0, p.stats.hp - damage);
            this.log(`🎲 ${enemy.name} rolled ${attackRoll} — HIT! ${damage} damage`);
        } else {
            // Miss
            this.log(`🎲 ${enemy.name} rolled ${attackRoll} — MISS!`);
        }

        if (this.systems.state.player.stats.hp <= 0) {
            this.systems.die();
        } else {
            this.turnPhase = 'resolving';
            setTimeout(() => { this.playerTurn('idle'); }, 1000);
        }
    }

    /** Enemy turn loop */
    enemyTurn() {
        if (this.currentEnemy.hp <= 0 || this.turnPhase !== 'resolving') return;

        this.turn = 'enemy';
        this.turnPhase = 'idle';
        this.enemyAttack();
    }

    /** Player turn loop */
    playerTurn(phase) {
        if (!this.active || this.turnPhase !== phase) return;

        this.turn = 'player';
        this.turnPhase = 'idle';

        // Combat UI is drawn by renderer during render loop — no explicit call needed
    }
}

// Enemy classes
class Enemy {
    constructor(name, maxHp, ac, atk, dmg, xp) {
        this.name = name;
        this.maxHp = maxHp;
        this.ac = ac || 10;
        this.atk = atk || 3;
        this.dmg = dmg;
        this.xp = xp;
    }
}

const SKELETON = new Enemy('Skeleton', 20, 12, 3, 4, 15);
const SLIME = new Enemy('Slime', 15, 10, 2, 3, 10);
const DRAGON = new Enemy('Dragon', 100, 16, 8, 10, 50);


// ── map.js ──────────────────────────────────────────────────────
/**
 * Project Phoenix — Minimap & Dungeon Map System
 * Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Create minimap with fog of war, full overlay (M key), room connections, current room highlight
 *
 * Renders a corner minimap showing explored rooms as colored squares and
 * a full-screen dungeon map overlay toggled with M. Integrates with
 * DungeonSystem from rooms.js.
 */

class DungeonMap {
    /**
     * @param {DungeonSystem} dungeonSystem - Reference to the dungeon system
     * @param {CanvasRenderingContext2D} ctx - Canvas 2D context for drawing
     */
    constructor(dungeonSystem, ctx) {
        this.dungeon = dungeonSystem;
        this.ctx = ctx;
        this.fullMapOpen = false;

        // Layout cache — recalculated when dungeon is (re)generated
        this.layout = new Map(); // roomId -> { x, y, w, h } in abstract grid coords
        this.layoutDirty = true;

        // Minimap config (corner HUD)
        this.mini = {
            x: 16,           // top-left offset
            y: 16,
            maxWidth: 200,
            maxHeight: 120,
            padding: 8,
            roomSize: 20,    // px per room node
            gap: 10          // px between connected rooms
        };

        // Full map config (overlay)
        this.full = {
            roomSize: 50,
            gap: 24,
            padding: 60
        };

        // Colors by room type
        this.typeColors = {
            start:     '#4FC3F7', // light blue
            corridor:  '#78909C', // blue-grey
            chamber:   '#AB47BC', // purple
            treasure:  '#FFD54F', // gold
            boss:      '#EF5350', // red
            exit:      '#66BB6A', // green
            _default:  '#90A4AE'
        };

        this.fogColor = 'rgba(13, 27, 42, 0.85)';
        this.bgColor  = 'rgba(13, 27, 42, 0.92)';
        this.lineColor = 'rgba(152, 193, 217, 0.5)';
        this.currentRoomGlow = '#E0FBFC';
        this.visitedBorder = '#98C1D9';
        this.unvisitedFill = '#1B2838';

        this._bindInput();
    }

    // ─── Input ──────────────────────────────────────────────

    _bindInput() {
        this._keyHandler = (e) => {
            if (e.code === 'KeyM') {
                this.fullMapOpen = !this.fullMapOpen;
            }
        };
        window.addEventListener('keydown', this._keyHandler);
    }

    destroy() {
        window.removeEventListener('keydown', this._keyHandler);
    }

    // ─── Layout Computation ─────────────────────────────────

    /**
     * Build an abstract grid layout from the dungeon room graph.
     * Rooms are laid out left-to-right along a line with branching
     * for any non-linear connections.
     */
    computeLayout() {
        this.layout.clear();
        if (!this.dungeon || !this.dungeon.rooms || this.dungeon.rooms.size === 0) return;

        const visited = new Set();
        const queue = [{ id: 0, col: 0, row: 0 }];
        let maxCol = 0;
        let maxRow = 0;

        while (queue.length > 0) {
            const { id, col, row } = queue.shift();
            if (visited.has(id)) continue;

            const room = this.dungeon.rooms.get(id);
            if (!room) continue;

            visited.add(id);
            this.layout.set(id, { col, row });
            if (col > maxCol) maxCol = col;
            if (row > maxRow) maxRow = row;

            // Enqueue connected rooms via doors
            let rightCount = 0;
            let downCount = 0;
            for (const door of room.doors) {
                if (visited.has(door.targetRoom)) continue;
                if (door.side === 'right') {
                    queue.push({ id: door.targetRoom, col: col + 1, row });
                    rightCount++;
                } else if (door.side === 'left') {
                    // already visited via parent — skip
                } else if (door.side === 'top' || door.side === 'bottom') {
                    downCount++;
                    queue.push({ id: door.targetRoom, col, row: row + downCount });
                } else {
                    // Fallback: place to the right
                    queue.push({ id: door.targetRoom, col: col + 1, row });
                }
            }
        }

        this.gridCols = maxCol + 1;
        this.gridRows = maxRow + 1;
        this.layoutDirty = false;
    }

    // ─── Color helpers ──────────────────────────────────────

    _roomColor(room) {
        return this.typeColors[room.type] || this.typeColors._default;
    }

    // ─── Drawing: Minimap (corner HUD) ──────────────────────

    drawMinimap() {
        if (!this.dungeon.dungeonGenerated) return;
        if (this.layoutDirty || this.layout.size === 0) this.computeLayout();

        const ctx = this.ctx;
        const m = this.mini;
        const rs = m.roomSize;
        const gap = m.gap;

        const totalW = this.gridCols * (rs + gap) - gap + m.padding * 2;
        const totalH = this.gridRows * (rs + gap) - gap + m.padding * 2;

        // Scale to fit within maxWidth × maxHeight
        const scaleX = Math.min(1, m.maxWidth / totalW);
        const scaleY = Math.min(1, m.maxHeight / totalH);
        const scale = Math.min(scaleX, scaleY);

        ctx.save();
        ctx.translate(m.x, m.y);
        ctx.scale(scale, scale);

        // Background panel
        ctx.fillStyle = this.bgColor;
        ctx.strokeStyle = this.visitedBorder;
        ctx.lineWidth = 1;
        this._roundRect(0, 0, totalW, totalH, 6);
        ctx.fill();
        ctx.stroke();

        // Label
        ctx.fillStyle = this.visitedBorder;
        ctx.font = '10px monospace';
        ctx.textAlign = 'left';
        ctx.fillText('MAP', m.padding, m.padding - 1);

        // Draw connections first (behind rooms)
        this._drawConnections(m.padding, m.padding + 10, rs, gap, false);

        // Draw rooms
        this._drawRooms(m.padding, m.padding + 10, rs, gap, false);

        ctx.restore();
    }

    // ─── Drawing: Full Map Overlay ──────────────────────────

    drawFullMap(canvasWidth, canvasHeight) {
        if (!this.fullMapOpen) return;
        if (!this.dungeon.dungeonGenerated) return;
        if (this.layoutDirty || this.layout.size === 0) this.computeLayout();

        const ctx = this.ctx;
        const f = this.full;
        const rs = f.roomSize;
        const gap = f.gap;

        // Semi-transparent dark overlay
        ctx.fillStyle = this.bgColor;
        ctx.fillRect(0, 0, canvasWidth, canvasHeight);

        const totalW = this.gridCols * (rs + gap) - gap;
        const totalH = this.gridRows * (rs + gap) - gap;
        const offsetX = (canvasWidth - totalW) / 2;
        const offsetY = (canvasHeight - totalH) / 2;

        // Title
        ctx.fillStyle = this.currentRoomGlow;
        ctx.font = 'bold 20px monospace';
        ctx.textAlign = 'center';
        ctx.fillText('DUNGEON MAP', canvasWidth / 2, offsetY - 24);

        // Subtitle
        ctx.fillStyle = this.visitedBorder;
        ctx.font = '12px monospace';
        const currentRoom = this.dungeon.getCurrentRoom();
        const roomName = currentRoom ? currentRoom.name : '';
        const explored = this._countVisited();
        ctx.fillText(
            `${roomName}  ·  ${explored}/${this.dungeon.totalRooms} explored  ·  Press M to close`,
            canvasWidth / 2, offsetY - 8
        );

        // Draw connections
        this._drawConnections(offsetX, offsetY, rs, gap, true);

        // Draw rooms
        this._drawRooms(offsetX, offsetY, rs, gap, true);

        // Legend
        this._drawLegend(canvasWidth, canvasHeight);
    }

    // ─── Shared drawing helpers ─────────────────────────────

    /**
     * Draw doors/connections between rooms as lines.
     */
    _drawConnections(ox, oy, roomSize, gap, showLabels) {
        const ctx = this.ctx;
        const drawn = new Set();

        for (const [id, pos] of this.layout) {
            const room = this.dungeon.rooms.get(id);
            if (!room) continue;

            const cx = ox + pos.col * (roomSize + gap) + roomSize / 2;
            const cy = oy + pos.row * (roomSize + gap) + roomSize / 2;

            for (const door of room.doors) {
                const targetPos = this.layout.get(door.targetRoom);
                if (!targetPos) continue;

                const key = [Math.min(id, door.targetRoom), Math.max(id, door.targetRoom)].join('-');
                if (drawn.has(key)) continue;
                drawn.add(key);

                const targetRoom = this.dungeon.rooms.get(door.targetRoom);
                const bothVisited = room.visited && targetRoom && targetRoom.visited;

                const tx = ox + targetPos.col * (roomSize + gap) + roomSize / 2;
                const ty = oy + targetPos.row * (roomSize + gap) + roomSize / 2;

                ctx.strokeStyle = bothVisited ? this.lineColor : 'rgba(40, 50, 60, 0.4)';
                ctx.lineWidth = bothVisited ? 2 : 1;
                ctx.setLineDash(bothVisited ? [] : [4, 4]);
                ctx.beginPath();
                ctx.moveTo(cx, cy);
                ctx.lineTo(tx, ty);
                ctx.stroke();
                ctx.setLineDash([]);
            }
        }
    }

    /**
     * Draw room nodes.
     */
    _drawRooms(ox, oy, roomSize, gap, showLabels) {
        const ctx = this.ctx;
        const currentId = this.dungeon.currentRoomId;

        for (const [id, pos] of this.layout) {
            const room = this.dungeon.rooms.get(id);
            if (!room) continue;

            const rx = ox + pos.col * (roomSize + gap);
            const ry = oy + pos.row * (roomSize + gap);

            if (room.visited) {
                // Visited room — colored fill
                const color = this._roomColor(room);

                // Current room glow
                if (id === currentId) {
                    ctx.shadowColor = this.currentRoomGlow;
                    ctx.shadowBlur = showLabels ? 14 : 6;
                }

                ctx.fillStyle = color;
                ctx.strokeStyle = id === currentId ? this.currentRoomGlow : this.visitedBorder;
                ctx.lineWidth = id === currentId ? 2.5 : 1;
                this._roundRect(rx, ry, roomSize, roomSize, 4);
                ctx.fill();
                ctx.stroke();

                ctx.shadowBlur = 0;

                // Cleared indicator (check mark)
                if (room.cleared) {
                    ctx.fillStyle = '#0D1B2A';
                    ctx.font = `${Math.floor(roomSize * 0.5)}px monospace`;
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'middle';
                    ctx.fillText('✓', rx + roomSize / 2, ry + roomSize / 2);
                }

                // Type icon for full map
                if (showLabels && !room.cleared) {
                    ctx.fillStyle = '#0D1B2A';
                    ctx.font = `${Math.floor(roomSize * 0.4)}px monospace`;
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'middle';
                    ctx.fillText(this._typeIcon(room.type), rx + roomSize / 2, ry + roomSize / 2);
                }

                // Room name label (full map only)
                if (showLabels) {
                    ctx.fillStyle = this.visitedBorder;
                    ctx.font = '10px monospace';
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'top';
                    ctx.fillText(room.name, rx + roomSize / 2, ry + roomSize + 4);
                }
            } else {
                // Unvisited room — fog of war (dark square with ?)
                ctx.fillStyle = this.unvisitedFill;
                ctx.strokeStyle = 'rgba(60, 70, 80, 0.5)';
                ctx.lineWidth = 1;
                this._roundRect(rx, ry, roomSize, roomSize, 4);
                ctx.fill();
                ctx.stroke();

                if (showLabels) {
                    ctx.fillStyle = 'rgba(100, 110, 120, 0.6)';
                    ctx.font = `${Math.floor(roomSize * 0.45)}px monospace`;
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'middle';
                    ctx.fillText('?', rx + roomSize / 2, ry + roomSize / 2);
                }
            }
        }

        // Reset text baseline
        ctx.textBaseline = 'alphabetic';
    }

    /**
     * Draw a legend in the bottom-right of the full map overlay.
     */
    _drawLegend(canvasWidth, canvasHeight) {
        const ctx = this.ctx;
        const entries = [
            { label: 'Start',    color: this.typeColors.start },
            { label: 'Corridor', color: this.typeColors.corridor },
            { label: 'Chamber',  color: this.typeColors.chamber },
            { label: 'Treasure', color: this.typeColors.treasure },
            { label: 'Boss',     color: this.typeColors.boss },
            { label: 'Unknown',  color: this.unvisitedFill }
        ];
        const entryH = 18;
        const boxSize = 12;
        const x = canvasWidth - 140;
        const y = canvasHeight - entries.length * entryH - 20;

        ctx.fillStyle = 'rgba(13, 27, 42, 0.7)';
        this._roundRect(x - 10, y - 6, 140, entries.length * entryH + 12, 6);
        ctx.fill();

        for (let i = 0; i < entries.length; i++) {
            const ey = y + i * entryH;
            ctx.fillStyle = entries[i].color;
            ctx.fillRect(x, ey, boxSize, boxSize);
            ctx.strokeStyle = this.visitedBorder;
            ctx.lineWidth = 0.5;
            ctx.strokeRect(x, ey, boxSize, boxSize);

            ctx.fillStyle = this.visitedBorder;
            ctx.font = '11px monospace';
            ctx.textAlign = 'left';
            ctx.fillText(entries[i].label, x + boxSize + 6, ey + boxSize - 1);
        }
    }

    // ─── Utility ────────────────────────────────────────────

    _typeIcon(type) {
        switch (type) {
            case 'start':    return '▶';
            case 'corridor': return '═';
            case 'chamber':  return '◆';
            case 'treasure': return '★';
            case 'boss':     return '☠';
            case 'exit':     return '◀';
            default:         return '·';
        }
    }

    _countVisited() {
        let count = 0;
        for (const [, room] of this.dungeon.rooms) {
            if (room.visited) count++;
        }
        return count;
    }

    /**
     * Draw a rounded rectangle path (fill/stroke separately).
     */
    _roundRect(x, y, w, h, r) {
        const ctx = this.ctx;
        ctx.beginPath();
        ctx.moveTo(x + r, y);
        ctx.lineTo(x + w - r, y);
        ctx.quadraticCurveTo(x + w, y, x + w, y + r);
        ctx.lineTo(x + w, y + h - r);
        ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
        ctx.lineTo(x + r, y + h);
        ctx.quadraticCurveTo(x, y + h, x, y + h - r);
        ctx.lineTo(x, y + r);
        ctx.quadraticCurveTo(x, y, x + r, y);
        ctx.closePath();
    }

    /**
     * Mark layout as dirty — call after dungeon regeneration.
     */
    invalidateLayout() {
        this.layoutDirty = true;
    }

    /**
     * Render both minimap and full overlay.
     * Call this from the main render loop AFTER world rendering.
     */
    render(canvasWidth, canvasHeight) {
        // Always draw corner minimap (unless full map is open)
        if (!this.fullMapOpen) {
            this.drawMinimap();
        }

        // Full map overlay on top of everything
        this.drawFullMap(canvasWidth, canvasHeight);
    }
}


// ── game.js ─────────────────────────────────────────────────────
/**
 * Project Phoenix — Game Initialization & Main Loop
 * Modified: 2026-02-10T20:30:00-05:00 | Author: Claude Opus 4.6 | Change: Add skill unlock system — auto-unlock based on XP + prereqs from SKILL_TREE
 * Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add AI NPC dialogue system — Ollama REST API + pre-baked fallback
 * Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Add 5-chapter story progression with branching choices, boss defeat tracking, chapter intro/branch screens
 * Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Add permadeath with AI epitaph, checksum save validation, death counter
 * Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Add mobile touch controls — virtual D-pad + action buttons, responsive viewport
 *
 * Connects all subsystems: renderer, systems, dungeon, combat, map.
 * Manages game screens (loading → title → playing → permadeath/victory).
 */

// ── Skill Tree (30 nodes across 5 branches — spec 028) ─────────
// Modified: 2026-02-10T19:45:00-05:00 | Author: Claude Opus 4.6 | Change: Expand to 30 nodes, add Chemistry + Engineering branches per spec 028
const SKILL_TREE = {
    // ── Root ──
    survival:          { xp: 0,   prereqs: [],                  label: 'Survivalist',      branch: 'core' },

    // ── Combat Branch ──
    combat_1:          { xp: 50,  prereqs: ['survival'],         label: 'Combatant',        branch: 'combat' },
    power_strike:      { xp: 100, prereqs: ['combat_1'],         label: 'Power Strike',     branch: 'combat' },
    critical_hit:      { xp: 150, prereqs: ['combat_1'],         label: 'Critical Hit',     branch: 'combat' },
    shield_block:      { xp: 100, prereqs: ['combat_1'],         label: 'Shield Block',     branch: 'combat' },
    multi_hit:         { xp: 200, prereqs: ['power_strike'],     label: 'Multi-Hit',        branch: 'combat' },
    berserker_rage:    { xp: 300, prereqs: ['multi_hit'],        label: 'Berserker Rage',   branch: 'combat' },
    assassinate:       { xp: 250, prereqs: ['critical_hit'],     label: 'Assassinate',      branch: 'combat' },
    fortress:          { xp: 200, prereqs: ['shield_block'],     label: 'Fortress',         branch: 'combat' },

    // ── Magic Branch ──
    magic_1:           { xp: 50,  prereqs: ['survival'],         label: 'Mage',             branch: 'magic' },
    fireball:          { xp: 100, prereqs: ['magic_1'],          label: 'Fireball',         branch: 'magic' },
    heal:              { xp: 100, prereqs: ['magic_1'],          label: 'Heal',             branch: 'magic' },
    lightning:         { xp: 150, prereqs: ['magic_1'],          label: 'Lightning',        branch: 'magic' },
    meteor:            { xp: 250, prereqs: ['fireball'],         label: 'Meteor',           branch: 'magic' },
    chain_lightning:   { xp: 250, prereqs: ['lightning'],        label: 'Chain Lightning',  branch: 'magic' },
    resurrect:         { xp: 300, prereqs: ['heal'],             label: 'Resurrect',        branch: 'magic' },

    // ── Exploration Branch ──
    exploration_1:     { xp: 50,  prereqs: ['survival'],         label: 'Explorer',         branch: 'exploration' },
    lockpick:          { xp: 75,  prereqs: ['exploration_1'],    label: 'Lockpick',         branch: 'exploration' },
    trapfind:          { xp: 75,  prereqs: ['exploration_1'],    label: 'Trap Finder',      branch: 'exploration' },
    stealth:           { xp: 100, prereqs: ['exploration_1'],    label: 'Stealth',          branch: 'exploration' },
    sprint:            { xp: 75,  prereqs: ['exploration_1'],    label: 'Sprint',           branch: 'exploration' },
    master_thief:      { xp: 200, prereqs: ['lockpick'],         label: 'Master Thief',     branch: 'exploration' },
    shadow_step:       { xp: 200, prereqs: ['stealth'],          label: 'Shadow Step',      branch: 'exploration' },

    // ── Chemistry Branch (spec 028: Apprentice → Combustion → Steam → Lightning Rod → Dragon's Bane) ──
    chemistry_1:       { xp: 50,  prereqs: ['survival'],         label: 'Apprentice Chemist', branch: 'chemistry' },
    combustion:        { xp: 100, prereqs: ['chemistry_1'],      label: 'Combustion Theory',  branch: 'chemistry' },
    potion_craft:      { xp: 100, prereqs: ['chemistry_1'],      label: 'Potion Craft',       branch: 'chemistry' },
    steam_power:       { xp: 200, prereqs: ['combustion'],       label: 'Steam Engine',       branch: 'chemistry' },
    lightning_rod:     { xp: 250, prereqs: ['steam_power'],      label: 'Lightning Rod',      branch: 'chemistry' },
    dragons_bane:      { xp: 400, prereqs: ['lightning_rod'],    label: "Dragon's Bane",      branch: 'chemistry' },

    // ── Engineering Branch (spec 028: Apprentice → Crossbow → Fire Bolts → Clockwork → Grand Mechanism) ──
    engineering_1:     { xp: 50,  prereqs: ['survival'],         label: 'Apprentice Engineer', branch: 'engineering' },
    crossbow:          { xp: 100, prereqs: ['engineering_1'],    label: 'Crossbow',            branch: 'engineering' },
    fortify:           { xp: 100, prereqs: ['engineering_1'],    label: 'Fortify',             branch: 'engineering' },
    fire_bolts:        { xp: 200, prereqs: ['crossbow'],         label: 'Fire Bolts',          branch: 'engineering' },
    clockwork:         { xp: 300, prereqs: ['fire_bolts'],       label: 'Clockwork Companion', branch: 'engineering' },
    grand_mechanism:   { xp: 400, prereqs: ['clockwork'],        label: 'Grand Mechanism',     branch: 'engineering' }
};

// ── Main Game Class ─────────────────────────────────────────────
class ProjectPhoenixGame {
    constructor() {
        this.canvas = document.getElementById('forge-canvas');
        if (!this.canvas) {
            console.error('Game: forge-canvas not found');
            return;
        }

        // Subsystem instantiation
        this.renderer = new ProjectPhoenixRenderer(this.canvas);
        this.audio    = new ProjectPhoenixAudio();
        this.lighting = new ProjectPhoenixLighting();
        this.systems  = new ProjectPhoenixSystems({
            onDeath:     () => this.onDeath(),
            onVictory:   () => this.onVictory(),
            onPermadeath:() => this.showPermadeath()
        });
        this.dungeon = new DungeonSystem(this.systems);
        this.combat  = new CombatSystem(this.systems);
        this.map     = new DungeonMap(this.dungeon, this.renderer.ctx);

        // Wire cross-references so subsystems can talk to each other
        this.systems.combat  = this.combat;
        this.systems.dungeon = this.dungeon;
        this.dungeon.map     = this.map;   // rooms.js calls this.map.invalidateLayout()

        this.screen        = 'loading';
        this.lastTime      = 0;
        this.inventoryOpen = false;

        // NPC dialogue state
        // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add NPC dialogue state tracking
        this.dialogue = {
            active: false,
            npcName: '',
            npcIcon: '',
            tier: 0,
            text: '',
            source: '',
            topics: [],
            topicIndex: 0,
            npcKey: '',
            loading: false
        };
        this._forgeContentCache = null;

        // Chapter progression state
        // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Add chapter tracking for 5-chapter story arc
        this.chapter = 1;
        this.chapterScreen = null; // null | 'intro' | 'branch'
        this.branchOptions = null; // { text, options[] } from CHAPTERS[n].branch

        // Permadeath state
        // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Track epitaph and death stats for permadeath screen
        this.deathEpitaph = null;
        this.deathStats = null;

        // Mobile touch controls
        // Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Virtual D-pad and action buttons for touch devices
        this.isTouchDevice = ('ontouchstart' in window) || (navigator.maxTouchPoints > 0);
        this.touchState = {
            left: false,
            right: false,
            jump: false,
            attack: false,
            interact: false,
            inventory: false,
            map: false,
            potion: false
        };
        this.activeTouches = new Map(); // trackingId → button name

        this.setupInput();
        if (this.isTouchDevice) this.setupTouchInput();
        this.init();
    }

    // ── Loading Screen ──────────────────────────────────────────
    init() {
        // Check permadeath flag
        if (localStorage.getItem('project_phoenix_dead') === 'true') {
            this.screen = 'permadeath';
            this.hideLoading();
            this.loop(0);
            return;
        }

        // Simulate loading progress
        const loadingFill = document.getElementById('loading-fill');
        let progress = 0;
        const interval = setInterval(() => {
            progress += Math.random() * 15 + 5;
            if (loadingFill) loadingFill.style.width = Math.min(progress, 100) + '%';
            if (progress >= 100) {
                clearInterval(interval);
                setTimeout(() => {
                    this.hideLoading();
                    this.screen = 'title';
                    this.loop(0);
                }, 300);
            }
        }, 100);
    }

    hideLoading() {
        const el = document.getElementById('forge-loading');
        if (el) el.style.display = 'none';
    }

    // ── Input ───────────────────────────────────────────────────
    setupInput() {
        window.addEventListener('keydown', (e) => {
            // Title screen
            if (this.screen === 'title') {
                if (e.code === 'Space' || e.code === 'Enter') {
                    this.startGame();
                    return;
                }
                if (e.code === 'KeyC' && this.hasSaveGame()) {
                    this.loadGame();
                    return;
                }
            }

            // Permadeath — reboot
            if (this.screen === 'permadeath' && e.code === 'KeyR') {
                this.systems.reboot();
                this.screen = 'title';
                return;
            }

            if (this.screen !== 'playing') return;

            // Chapter intro screen — press SPACE to start chapter
            // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Chapter intro/branch screen input handling
            if (this.chapterScreen === 'intro') {
                if (e.code === 'Space' || e.code === 'Enter') {
                    this.chapterScreen = null;
                }
                return;
            }

            // Chapter branch screen — pick path with number keys
            if (this.chapterScreen === 'branch') {
                if (this.branchOptions && e.code >= 'Digit1' && e.code <= 'Digit9') {
                    const idx = parseInt(e.code.replace('Digit', '')) - 1;
                    if (idx < this.branchOptions.options.length) {
                        this.advanceChapter();
                    }
                }
                return;
            }

            // NPC dialogue input — intercepts all other gameplay input
            // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add dialogue keyboard controls
            if (this.dialogue.active) {
                if (e.code === 'Escape') {
                    this.closeDialogue();
                } else if (e.code >= 'Digit1' && e.code <= 'Digit9') {
                    const topicIdx = parseInt(e.code.replace('Digit', '')) - 1;
                    if (topicIdx < this.dialogue.topics.length) {
                        this.dialogue.topicIndex = topicIdx;
                        this.fetchNPCDialogue(this.dialogue.npcKey, this.dialogue.topics[topicIdx]);
                    }
                }
                return;
            }

            // Combat input (attack / flee / use potion)
            if (this.combat.active) {
                if (e.code === 'KeyA' || e.code === 'Enter') { this.audio.play('attack_swing'); this.combat.playerAttack(); }
                else if (e.code === 'KeyF') this.combat.finalizeCombat();
                else if (e.code === 'KeyP') {
                    // Use first potion in inventory during combat
                    const potionIdx = this.systems.state.inventory.findIndex(i => i.type === 'potion');
                    if (potionIdx >= 0) this.useInventoryItem(potionIdx);
                }
                return;
            }

            // Toggle inventory overlay
            if (e.code === 'KeyI') {
                this.audio.play('menu_select');
                this.inventoryOpen = !this.inventoryOpen;
                return;
            }

            // Use inventory item by number key (1-9)
            if (this.inventoryOpen && e.code >= 'Digit1' && e.code <= 'Digit9') {
                const idx = parseInt(e.code.replace('Digit', '')) - 1;
                this.useInventoryItem(idx);
                return;
            }

            // Save/Load
            if (e.code === 'F5') { this.saveGame(); return; }
            if (e.code === 'F9') { this.loadGame(); return; }

            // Map overlay is handled by DungeonMap's own key listener (M key)

            // Interact
            if (e.code === 'KeyE') this.tryInteract();
        });
    }

    // ── Touch Input ──────────────────────────────────────────
    // Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Handle touch events for virtual D-pad and action buttons
    setupTouchInput() {
        // Ensure viewport is set for mobile
        if (!document.querySelector('meta[name="viewport"]')) {
            const meta = document.createElement('meta');
            meta.name = 'viewport';
            meta.content = 'width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no';
            document.head.appendChild(meta);
        }

        // Prevent default touch behaviors (scrolling, zooming)
        this.canvas.addEventListener('touchstart', (e) => { e.preventDefault(); this._handleTouches(e); }, { passive: false });
        this.canvas.addEventListener('touchmove', (e) => { e.preventDefault(); this._handleTouches(e); }, { passive: false });
        this.canvas.addEventListener('touchend', (e) => { e.preventDefault(); this._handleTouchEnd(e); }, { passive: false });
        this.canvas.addEventListener('touchcancel', (e) => { e.preventDefault(); this._handleTouchEnd(e); }, { passive: false });
    }

    _getTouchButtons() {
        // Virtual button layout (positions are ratios of canvas dimensions)
        const w = this.renderer.width;
        const h = this.renderer.height;
        const bSize = Math.min(60, w * 0.08); // Button size adapts to screen
        const pad = bSize * 0.4;
        const dpadX = bSize * 1.8;
        const dpadY = h - bSize * 3.2;

        return {
            left:      { x: dpadX - bSize - pad, y: dpadY, w: bSize, h: bSize, key: 'ArrowLeft' },
            right:     { x: dpadX + bSize + pad, y: dpadY, w: bSize, h: bSize, key: 'ArrowRight' },
            jump:      { x: dpadX,               y: dpadY - bSize - pad, w: bSize, h: bSize, key: 'Space' },
            attack:    { x: w - bSize * 2.5,     y: h - bSize * 2.2, w: bSize, h: bSize, key: 'KeyA' },
            interact:  { x: w - bSize * 1.2,     y: h - bSize * 3.5, w: bSize, h: bSize, key: 'KeyE' },
            inventory: { x: w - bSize * 3.8,     y: h - bSize * 3.5, w: bSize, h: bSize, key: 'KeyI' },
            potion:    { x: w - bSize * 1.2,     y: h - bSize * 2.2, w: bSize, h: bSize, key: 'KeyP' }
        };
    }

    _hitTestButton(tx, ty, btn) {
        // Enlarge hit area by 25% for fat-finger friendliness
        const margin = btn.w * 0.25;
        return tx >= btn.x - margin && tx <= btn.x + btn.w + margin &&
               ty >= btn.y - margin && ty <= btn.y + btn.h + margin;
    }

    _handleTouches(e) {
        const buttons = this._getTouchButtons();
        const keys = this.systems.state.input.keys;

        // Reset all touch-driven keys
        for (const name of Object.keys(buttons)) {
            this.touchState[name] = false;
        }

        // Map active touches to buttons
        this.activeTouches.clear();
        for (let i = 0; i < e.touches.length; i++) {
            const t = e.touches[i];
            const rect = this.canvas.getBoundingClientRect();
            const tx = t.clientX - rect.left;
            const ty = t.clientY - rect.top;

            for (const [name, btn] of Object.entries(buttons)) {
                if (this._hitTestButton(tx, ty, btn)) {
                    this.touchState[name] = true;
                    this.activeTouches.set(t.identifier, name);
                }
            }

            // Screen-level taps for menu screens
            if (this.screen === 'title') {
                this.startGame();
            } else if (this.screen === 'permadeath') {
                this.systems.reboot();
                this.screen = 'title';
            } else if (this.chapterScreen === 'intro') {
                this.chapterScreen = null;
            }
        }

        // Sync touch state to key state
        for (const [name, btn] of Object.entries(buttons)) {
            keys[btn.key] = this.touchState[name];
        }
    }

    _handleTouchEnd(e) {
        const buttons = this._getTouchButtons();
        const keys = this.systems.state.input.keys;

        // Remove ended touches
        for (let i = 0; i < e.changedTouches.length; i++) {
            this.activeTouches.delete(e.changedTouches[i].identifier);
        }

        // Recalculate from remaining touches
        for (const name of Object.keys(buttons)) {
            this.touchState[name] = false;
        }
        for (const name of this.activeTouches.values()) {
            this.touchState[name] = true;
        }

        // Sync
        for (const [name, btn] of Object.entries(buttons)) {
            keys[btn.key] = this.touchState[name];
        }
    }

    // ── Draw Touch Controls ─────────────────────────────────────
    // Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Virtual D-pad + action button overlay for mobile
    drawTouchControls() {
        const ctx = this.renderer.ctx;
        const buttons = this._getTouchButtons();
        const ts = this.touchState;

        ctx.save();
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';

        for (const [name, btn] of Object.entries(buttons)) {
            const pressed = ts[name];
            const r = btn.r;

            // Button disc
            ctx.beginPath();
            ctx.arc(btn.x, btn.y, r, 0, Math.PI * 2);
            ctx.fillStyle = pressed ? 'rgba(0,200,255,0.45)' : 'rgba(0,200,255,0.15)';
            ctx.fill();
            ctx.lineWidth = 2;
            ctx.strokeStyle = pressed ? 'rgba(0,200,255,0.9)' : 'rgba(0,200,255,0.4)';
            ctx.stroke();

            // Label
            const labels = {
                left: '\u25C0', right: '\u25B6', jump: '\u25B2',
                attack: 'A', interact: 'E', inventory: 'I', potion: 'P'
            };
            ctx.font = `${Math.round(r * 0.7)}px monospace`;
            ctx.fillStyle = pressed ? 'rgba(255,255,255,0.95)' : 'rgba(200,220,255,0.7)';
            ctx.fillText(labels[name] || name[0].toUpperCase(), btn.x, btn.y);
        }

        ctx.restore();
    }

    // ── Start Game ──────────────────────────────────────────────
    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Start at chapter 1 with intro screen
    startGame() {
        this.audio.init();    // Must be in user-gesture handler
        this.audio.resume();
        this.systems.startGame();
        this.chapter = 1;
        this.dungeon.generate(this.chapter);
        this.systems.state.player.xp = 0;
        this.systems.state.player.skills = { survival: true };
        this.screen = 'playing';
        this.chapterScreen = 'intro';
        this.audio.setChapter(1);
        this.audio.play('chapter_transition');
        this.lighting.setChapter(1);
    }

    // ── Skill Unlock System ─────────────────────────────────────
    /**
     * Check all skills in SKILL_TREE and unlock any whose XP threshold
     * is met and whose prerequisites are all unlocked.
     * Returns array of newly unlocked skill keys.
     */
    checkSkillUnlocks() {
        const p = this.systems.state.player;
        const skills = p.skills;
        const unlocked = [];

        for (const [key, node] of Object.entries(SKILL_TREE)) {
            if (skills[key]) continue; // Already unlocked
            if (p.xp < node.xp) continue; // Not enough XP
            // Check prerequisites
            const prereqsMet = node.prereqs.every(req => skills[req]);
            if (!prereqsMet) continue;

            skills[key] = true;
            unlocked.push(key);
        }

        return unlocked;
    }

    // ── Interaction: doors, NPCs, enemies, items ─────────────
    // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add NPC interaction before enemies
    tryInteract() {
        const room = this.dungeon.getCurrentRoom();
        if (!room) return;
        const px = this.systems.state.player.x;

        // Doors — transition to connected room
        for (const door of room.doors) {
            if (Math.abs(px - door.x - door.w / 2) < 40) {
                this.audio.play('door_open');
                this.dungeon.transitionToRoom(door.targetRoom);
                const target = this.dungeon.rooms.get(door.targetRoom);
                if (target) {
                    this.systems.state.player.x = door.side === 'right' ? 60 : target.width - 60;
                }
                return;
            }
        }

        // NPCs — open dialogue (before enemies so friendly NPCs take priority)
        for (const npc of (room.npcs || [])) {
            if (Math.abs(px - npc.x) < 50) {
                this.tryTalkToNPC(npc);
                return;
            }
        }

        // Enemies — start combat
        for (const enemy of room.enemies) {
            if (enemy.alive && Math.abs(px - enemy.x) < 50) {
                this.combat.startCombat(enemy);
                return;
            }
        }

        // Items — pick up into inventory
        for (const item of room.items) {
            if (!item.collected && Math.abs(px - item.x) < 30) {
                item.collected = true;
                this.audio.play('item_pickup');
                if (item.type === 'gold') {
                    this.systems.state.gold += item.value;
                    this.systems.state.player.xp = (this.systems.state.player.xp || 0) + Math.floor(item.value / 2);
                    this.checkSkillUnlocks();
                } else {
                    this.addToInventory(item.type, item.value);
                }
            }
        }
    }

    // ── NPC Dialogue System ─────────────────────────────────────
    // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: NPC talk + REST API fetch with offline fallback

    tryTalkToNPC(npc) {
        this.audio.play('npc_talk');
        this.dialogue.active = true;
        this.dialogue.npcName = npc.name;
        this.dialogue.npcIcon = npc.icon;
        this.dialogue.npcKey = npc.key;
        this.dialogue.tier = npc.tier;
        this.dialogue.topics = npc.topics || ['help', 'lore'];
        this.dialogue.topicIndex = 0;
        this.dialogue.text = `${npc.name} turns to you...`;
        this.dialogue.source = '';

        // Mark NPC as talked to (for quest tracking)
        npc.talked = true;

        // Fetch initial greeting
        this.fetchNPCDialogue(npc.key, 'help');
    }

    async fetchNPCDialogue(npcKey, topic) {
        this.dialogue.loading = true;
        this.dialogue.text = '...';

        const p = this.systems.state.player;
        const body = {
            npc_name: npcKey,
            context: topic,
            player_state: {
                xp: p.xp || 0,
                hp: p.stats.hp,
                floor: this.dungeon.currentRoomId || 'room_0',
                skills_unlocked: Object.keys(p.skills || {}).length
            }
        };

        try {
            // Try SLATE dashboard API (Ollama-backed)
            const resp = await fetch('http://127.0.0.1:8080/api/forge/dialogue', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
                signal: AbortSignal.timeout(8000)
            });
            if (resp.ok) {
                const data = await resp.json();
                this.dialogue.text = data.dialogue || 'I have nothing to say.';
                this.dialogue.source = data.source || 'ollama';
                this.dialogue.loading = false;
                return;
            }
        } catch (_) { /* Fall through to offline fallback */ }

        // Offline fallback — load pre-baked content
        try {
            if (!this._forgeContentCache) {
                const resp = await fetch('data/forge-content.json');
                if (resp.ok) this._forgeContentCache = await resp.json();
            }
            if (this._forgeContentCache) {
                const npcData = this._forgeContentCache.npcs?.[npcKey];
                if (npcData) {
                    const lines = npcData.dialogue?.[topic];
                    if (lines && lines.length) {
                        this.dialogue.text = lines[Math.floor(Math.random() * lines.length)];
                    } else if (npcData.greetings?.length) {
                        this.dialogue.text = npcData.greetings[Math.floor(Math.random() * npcData.greetings.length)];
                    }
                    this.dialogue.source = 'fallback';
                    this.dialogue.loading = false;
                    return;
                }
            }
        } catch (_) { /* Final static fallback */ }

        // Ultimate static fallback
        const fallbacks = [
            'The ancient one regards you silently.',
            'A cryptic gesture. Perhaps you are not ready.',
            'Come closer, traveler. Or perhaps not.',
            'The forge burns eternal. As do I.'
        ];
        this.dialogue.text = fallbacks[Math.floor(Math.random() * fallbacks.length)];
        this.dialogue.source = 'static';
        this.dialogue.loading = false;
    }

    closeDialogue() {
        this.dialogue.active = false;
        this.dialogue.text = '';
        this.dialogue.npcKey = '';
        this.dialogue.loading = false;
    }

    // ── Chapter Progression ─────────────────────────────────────
    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Boss defeat → branch screen → next chapter

    onBossDefeated() {
        this.audio.play('boss_roar');
        const chapterData = this.dungeon.getChapterData();
        if (!chapterData) return;

        if (chapterData.branch) {
            // Show branching choice screen
            this.branchOptions = chapterData.branch;
            this.chapterScreen = 'branch';
        } else {
            // Final chapter — victory
            this.onVictory();
        }
    }

    advanceChapter() {
        this.chapter++;
        this.branchOptions = null;
        this.chapterScreen = null;

        if (this.chapter > 5) {
            this.onVictory();
            return;
        }

        // Generate next chapter dungeon
        this.dungeon.generate(this.chapter);
        this.systems.state.player.x = 60;

        // Show chapter intro
        this.chapterScreen = 'intro';
        this.audio.setChapter(this.chapter);
        this.audio.play('chapter_transition');
        this.lighting.setChapter(this.chapter);
    }

    // ── Inventory ──────────────────────────────────────────────
    addToInventory(type, value) {
        const inv = this.systems.state.inventory;
        const existing = inv.find(i => i.type === type);
        if (existing) {
            existing.count++;
        } else {
            inv.push({ type, name: this._itemName(type), value, count: 1 });
        }
    }

    useInventoryItem(index) {
        const inv = this.systems.state.inventory;
        if (index < 0 || index >= inv.length) return;
        const item = inv[index];
        const p = this.systems.state.player;

        if (item.type === 'potion') {
            this.audio.play('potion_use');
            const healed = Math.min(item.value, p.stats.maxHp - p.stats.hp);
            p.stats.hp += healed;
            if (this.combat.active) this.combat.log(`💚 Used potion: +${healed} HP`);
        }

        item.count--;
        if (item.count <= 0) inv.splice(index, 1);
    }

    _itemName(type) {
        const names = { potion: 'Health Potion', key: 'Dungeon Key', bomb: 'Bomb' };
        return names[type] || type;
    }

    // ── Save / Load (localStorage) ─────────────────────────────
    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Add FNV-1a checksum to save data, validate on load
    saveGame() {
        const p = this.systems.state.player;
        const save = {
            version: 3,
            timestamp: Date.now(),
            chapter: this.chapter,
            player: {
                xp: p.xp,
                hp: p.stats.hp,
                maxHp: p.stats.maxHp,
                skills: { ...p.skills },
                x: p.x,
                y: p.y
            },
            inventory: this.systems.state.inventory.map(i => ({ ...i })),
            gold: this.systems.state.gold,
            dungeon: {
                currentRoomId: this.dungeon.currentRoomId,
                roomsCleared: this.dungeon.roomsCleared,
                visitedRooms: Array.from(this.dungeon.rooms.entries())
                    .filter(([, r]) => r.visited)
                    .map(([id]) => id)
            }
        };
        // Add integrity checksum
        save.checksum = ProjectPhoenixSystems.computeChecksum(save);
        localStorage.setItem('project_phoenix_save', JSON.stringify(save));
        this.audio.play('save_game');
        console.log('Game saved (chapter ' + this.chapter + ', checksum: ' + save.checksum + ')');
    }

    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Validate checksum on load, reject tampered saves
    loadGame() {
        const raw = localStorage.getItem('project_phoenix_save');
        if (!raw) return false;
        try {
            const save = JSON.parse(raw);

            // Version gate: accept v1, v2, v3
            if (![1, 2, 3].includes(save.version)) return false;

            // Checksum validation for v3+ saves
            if (save.version >= 3 && !ProjectPhoenixSystems.validateChecksum(save)) {
                console.warn('Save checksum mismatch — possible tampering. Save rejected.');
                localStorage.removeItem('project_phoenix_save');
                return false;
            }

            // Restore player state
            this.systems.startGame();
            const p = this.systems.state.player;
            p.xp = save.player.xp;
            p.stats.hp = save.player.hp;
            p.stats.maxHp = save.player.maxHp;
            p.skills = save.player.skills;
            p.x = save.player.x;
            p.y = save.player.y;

            // Restore inventory
            this.systems.state.inventory = save.inventory || [];
            this.systems.state.gold = save.gold || 0;

            // Restore chapter + dungeon
            this.chapter = save.chapter || 1;
            this.dungeon.generate(this.chapter);
            if (this.dungeon.rooms.has(save.dungeon.currentRoomId)) {
                this.dungeon.currentRoomId = save.dungeon.currentRoomId;
            }
            for (const id of (save.dungeon.visitedRooms || [])) {
                const room = this.dungeon.rooms.get(id);
                if (room) room.visited = true;
            }

            this.screen = 'playing';
            this.chapterScreen = null;
            console.log('Game loaded (chapter ' + this.chapter + ')');
            return true;
        } catch (e) {
            console.warn('Failed to load save:', e);
            return false;
        }
    }

    hasSaveGame() {
        return !!localStorage.getItem('project_phoenix_save');
    }

    // ── State Transitions ───────────────────────────────────────
    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Enhanced death with AI epitaph, death stats capture
    onDeath() {
        this.audio.play('death');
        this.audio._stopAmbient();
        // Capture death stats before transition
        const p = this.systems.state.player;
        this.deathStats = {
            chapter: this.chapter,
            xp: p.xp || 0,
            deathCount: this.systems.getDeathCount()
        };

        // Fetch AI epitaph (async — will update when ready)
        this.deathEpitaph = 'The Forge claims another...';
        this.systems.fetchEpitaph(this.chapter, p.xp || 0, this.deathStats.deathCount)
            .then(epitaph => { this.deathEpitaph = epitaph; });

        this.screen = 'dead';
        setTimeout(() => { this.screen = 'permadeath'; }, 3000);
    }

    onVictory()    { this.audio.play('level_up'); this.audio._stopAmbient(); this.screen = 'victory'; }
    showPermadeath() { this.screen = 'permadeath'; }

    // ── Game Loop ───────────────────────────────────────────────
    loop(timestamp) {
        const dt = Math.min((timestamp - this.lastTime) / 1000, 0.1);
        this.lastTime = timestamp;

        // Update subsystems
        if (this.screen === 'playing') {
            this.systems.update(dt);
            this.dungeon.update(dt);

            // Audio feedback for combat damage flashes
            if (this.combat.active) {
                if (this.combat.damageFlash > 0.9) this.audio.play('hit_enemy');
                if (this.combat.playerDamageFlash > 0.9) this.audio.play('take_damage');
            }

            // After combat victory, check for skill unlocks + boss defeat
            if (this.combat.active && this.combat.turnPhase === 'victory') {
                this.combat.victoryTimer -= dt;
                if (this.combat.victoryTimer <= 0) {
                    // Check if defeated enemy was the chapter boss
                    const wasBoss = this.combat.currentEnemy &&
                        this.dungeon.getCurrentRoom()?.type === 'boss';
                    this.combat.finalizeCombat();
                    const newSkills = this.checkSkillUnlocks();
                    if (newSkills.length > 0) {
                        this.audio.play('skill_unlock');
                        console.log('Skills unlocked:', newSkills.map(k => SKILL_TREE[k].label));
                    }
                    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Trigger chapter progression on boss defeat
                    if (wasBoss) {
                        this.onBossDefeated();
                    }
                }
            }
        }

        // Render base (grid, player, hazards, particles, effects)
        this.renderer.render(this.systems.state);

        // Render game-world layers
        if (this.screen === 'playing') {
            const room = this.dungeon.getCurrentRoom();
            if (room) this.renderer.drawRoom(room, this.systems.state);

            this.renderer.drawHUD(this.systems.state.player, this.chapter, this.dungeon.getChapterData());

            // Dungeon map (minimap + full overlay)
            this.map.render(this.renderer.width, this.renderer.height);

            if (this.combat.active) this.renderer.drawCombatOverlay(this.combat);
            if (this.dungeon.transitioning) this.renderer.drawTransition(this.dungeon.transitionAlpha);
            if (this.inventoryOpen) this.renderer.drawInventory(this.systems.state.inventory, this.systems.state.gold);
            // NPC dialogue overlay
            if (this.dialogue.active) this.renderer.drawDialogueOverlay(this.dialogue);

            // Chapter intro / branching overlay
            // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Render chapter intro and branch choice screens
            if (this.chapterScreen === 'intro') {
                const chData = this.dungeon.getChapterData();
                if (chData) this.renderer.drawChapterIntro(this.chapter, chData);
            }
            if (this.chapterScreen === 'branch' && this.branchOptions) {
                this.renderer.drawBranchChoice(this.branchOptions);
            }

            // Touch controls overlay (mobile only)
            // Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Render virtual D-pad and action buttons on touch devices
            if (this.isTouchDevice) {
                this.drawTouchControls();
            }
        }

        // Overlay screens
        if (this.screen === 'title')      this.drawTitle();
        if (this.screen === 'permadeath') this.drawPermadeath();
        if (this.screen === 'victory')    this.drawVictory();

        requestAnimationFrame((t) => this.loop(t));
    }

    // ── Screen Overlays ─────────────────────────────────────────
    drawTitle() {
        const ctx = this.renderer.ctx;
        const w = this.renderer.width, h = this.renderer.height;
        ctx.fillStyle = 'rgba(13,27,42,0.9)';
        ctx.fillRect(0, 0, w, h);
        ctx.textAlign = 'center';

        ctx.fillStyle = '#E0FBFC'; ctx.font = '36px monospace';
        ctx.fillText('THE FORGE OF SLATE', w / 2, h / 2 - 60);

        ctx.fillStyle = '#98C1D9'; ctx.font = '16px monospace';
        ctx.fillText('An AI-driven dungeon scroller', w / 2, h / 2 - 20);

        ctx.fillStyle = '#FFD700'; ctx.font = '18px monospace';
        ctx.fillText('Press SPACE to begin', w / 2, h / 2 + 40);

        if (this.hasSaveGame()) {
            ctx.fillStyle = this.renderer.col.potion;
            ctx.fillText('Press C to continue saved game', w / 2, h / 2 + 65);
        }

        ctx.fillStyle = '#98C1D9'; ctx.font = '12px monospace';
        ctx.fillText('WASD: Move | E: Interact | A: Attack | F: Flee | I: Items | M: Map | P: Potion', w / 2, h / 2 + 80);

        ctx.textAlign = 'left';
    }

    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Enhanced permadeath screen with AI epitaph, death stats, reboot hint
    drawPermadeath() {
        const ctx = this.renderer.ctx;
        const w = this.renderer.width, h = this.renderer.height;

        // Full backdrop
        ctx.fillStyle = 'rgba(13,10,10,0.95)';
        ctx.fillRect(0, 0, w, h);

        ctx.textAlign = 'center';

        // Header
        ctx.fillStyle = '#FF4B4B'; ctx.font = 'bold 30px monospace';
        ctx.fillText('SUBJECT TERMINATED', w / 2, h / 2 - 80);

        // Death stats
        if (this.deathStats) {
            ctx.fillStyle = '#98C1D9'; ctx.font = '14px monospace';
            ctx.fillText(`Chapter ${this.deathStats.chapter} | XP: ${this.deathStats.xp} | Deaths: ${this.deathStats.deathCount}`, w / 2, h / 2 - 50);
        }

        // Separator
        ctx.strokeStyle = '#FF4B4B';
        ctx.beginPath();
        ctx.moveTo(w / 2 - 120, h / 2 - 35);
        ctx.lineTo(w / 2 + 120, h / 2 - 35);
        ctx.stroke();

        // AI Epitaph (word-wrapped)
        if (this.deathEpitaph) {
            ctx.fillStyle = '#E0FBFC'; ctx.font = 'italic 15px monospace';
            const words = this.deathEpitaph.split(' ');
            let line = '';
            let y = h / 2 - 10;
            for (const word of words) {
                const test = line + (line ? ' ' : '') + word;
                if (ctx.measureText(test).width > w - 120) {
                    ctx.fillText(line, w / 2, y);
                    line = word;
                    y += 22;
                } else {
                    line = test;
                }
            }
            if (line) ctx.fillText(line, w / 2, y);
        }

        // Permadeath notice
        ctx.fillStyle = '#FF4B4B'; ctx.font = '12px monospace';
        ctx.fillText('Save data destroyed. Permadeath enforced.', w / 2, h / 2 + 50);

        // Reboot hint (pulsing)
        const pulse = 0.5 + 0.5 * Math.sin(Date.now() / 400);
        ctx.fillStyle = `rgba(152,193,217,${pulse})`;
        ctx.font = '14px monospace';
        ctx.fillText('Press R to reboot the Forge', w / 2, h / 2 + 80);

        ctx.textAlign = 'left';
    }

    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Update victory text for Aetherwyrm final boss
    drawVictory() {
        const ctx = this.renderer.ctx;
        const w = this.renderer.width, h = this.renderer.height;
        ctx.fillStyle = 'rgba(13,27,42,0.9)';
        ctx.fillRect(0, 0, w, h);
        ctx.textAlign = 'center';

        ctx.fillStyle = '#FFD700'; ctx.font = '30px monospace';
        ctx.fillText('THE FORGE IS YOURS', w / 2, h / 2 - 40);

        ctx.fillStyle = '#E0FBFC'; ctx.font = '16px monospace';
        ctx.fillText('The Aetherwyrm has been vanquished.', w / 2, h / 2);
        ctx.fillText('The Forge of SLATE burns eternal.', w / 2, h / 2 + 24);

        const p = this.systems.state.player;
        ctx.fillStyle = this.renderer.col.gold; ctx.font = '14px monospace';
        ctx.fillText(`Final XP: ${p.xp || 0} | Skills: ${Object.keys(p.skills || {}).length} | Chapter: ${this.chapter}/5`, w / 2, h / 2 + 60);

        ctx.textAlign = 'left';
    }
}

// ── Boot ────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
    window.game = new ProjectPhoenixGame();
});

