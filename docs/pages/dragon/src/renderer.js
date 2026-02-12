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
