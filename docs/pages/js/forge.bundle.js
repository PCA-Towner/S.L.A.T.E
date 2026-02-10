// forge.bundle.js — auto-generated, do not edit directly
// Built from docs/pages/dragon/js/*.js
'use strict';

// ── renderer.js ─────────────────────────────────────────────────
/**
 * Project Dragon Renderer
 * Handles Canvas 2.5D rendering with "Blueprint" aesthetic.
 */
class ProjectDragonRenderer {
    constructor(canvas, config) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d', { alpha: false });
        this.config = config || {};

        this.width = 0;
        this.height = 0;

        // Asset Colors
        this.col = {
            bg: '#0D1B2A',
            grid: '#1B3A4B',
            accent: '#98C1D9',
            node: '#E0FBFC',
            alert: '#FF4B4B'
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

    // World X -> Screen X
    applyCamera(x, state) {
        return x - state.camera.x;
    }

    render(state) {
        // Clear
        this.ctx.fillStyle = this.col.bg;
        this.ctx.fillRect(0, 0, this.width, this.height);

        // 1. Background Layers
        this.drawGrid(state.camera.x * 0.5, 0.5, this.col.grid); // Far
        this.drawGrid(state.camera.x * 1.0, 1.0, this.col.grid); // Near

        // 2. Level Geometry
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

    drawGlitchEffect() {
        const w = this.width;
        const h = this.height;

        // Random slices
        for (let i = 0; i < 5; i++) {
            const y = Math.random() * h;
            const hSlice = Math.random() * 50;

            // Colored bands
            this.ctx.fillStyle = `rgba(${Math.random() > 0.5 ? 255 : 0}, ${Math.random() * 50}, ${Math.random() * 255}, 0.2)`;
            this.ctx.fillRect(0, y, w, hSlice);

            // Lines
            this.ctx.fillStyle = `rgba(255, 0, 255, 0.5)`;
            this.ctx.fillRect(Math.random() * w, Math.random() * h, 100, 2);
        }
    }

    drawVictoryLine(state) {
        const vx = this.applyCamera(state.victoryX, state);
        const y = this.height - 100;

        this.ctx.strokeStyle = '#FFD700'; // Gold
        this.ctx.lineWidth = 4;
        this.ctx.beginPath();
        this.ctx.moveTo(vx, y);
        this.ctx.lineTo(vx, y - 200);
        this.ctx.stroke();

        // TEXT
        this.ctx.fillStyle = '#FFD700';
        this.ctx.font = '20px monospace';
        this.ctx.fillText("GOAL", vx - 20, y - 210);
    }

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
                this.ctx.fillStyle = '#FF4B4B';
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

    drawPlayer(player, state) {
        const x = this.applyCamera(player.x, state);
        const y = this.height - 100 - player.y;

        // Jitter if dead
        const jitterX = player.dead ? (Math.random() - 0.5) * 10 : 0;
        const jitterY = player.dead ? (Math.random() - 0.5) * 10 : 0;

        this.ctx.strokeStyle = player.dead ? this.col.alert : this.col.node;
        this.ctx.fillStyle = this.col.bg;
        this.ctx.lineWidth = 2;

        this.ctx.beginPath();
        this.ctx.arc(x + jitterX, y - 20 + jitterY, 20, 0, Math.PI * 2);
        this.ctx.fill();
        this.ctx.stroke();

        this.ctx.beginPath();
        this.ctx.moveTo(x - 20 + jitterX, y - 20 + jitterY);
        this.ctx.lineTo(x + 20 + jitterX, y - 20 + jitterY);
        this.ctx.moveTo(x + jitterX, y - 40 + jitterY);
        this.ctx.lineTo(x + jitterX, y + jitterY);
        this.ctx.stroke();
    }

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
            ctx.fillStyle = '#FFD700';
            ctx.fillRect(x, y, d.w, d.h);
            ctx.font = '10px monospace';
            ctx.fillText(d.side === 'left' ? '◄' : '►', x + 8, y + d.h / 2);
        }

        // Items
        for (const item of room.items) {
            if (item.collected) continue;
            const x = this.applyCamera(item.x, state);
            const y = this.height - 110;
            ctx.fillStyle = item.type === 'potion' ? '#66FF66' : '#FFD700';
            ctx.fillRect(x, y, 12, 12);
            ctx.fillStyle = '#000';
            ctx.font = '8px monospace';
            ctx.fillText(item.type === 'potion' ? '+' : '$', x + 2, y + 10);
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

            // HP bar
            const barW = 200, barH = 12;
            const barX = (w - barW) / 2;
            const ratio = Math.max(0, enemy.hp / enemy.maxHp);
            ctx.fillStyle = '#333';
            ctx.fillRect(barX, 100, barW, barH);
            ctx.fillStyle = ratio > 0.5 ? '#66FF66' : ratio > 0.25 ? '#FFD700' : '#FF4B4B';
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

        // Actions
        if (combat.turn === 'player' && combat.turnPhase === 'idle') {
            ctx.font = '16px monospace';
            ctx.textAlign = 'center';
            const actions = ['[A] Attack', '[S] Skill', '[F] Flee'];
            for (let i = 0; i < actions.length; i++) {
                ctx.fillStyle = i === combat.selectedAction ? '#FFD700' : this.col.accent;
                ctx.fillText(actions[i], w / 2 - 120 + i * 120, h - 80);
            }
        }
        ctx.textAlign = 'left';
    }

    drawTransition(alpha) {
        if (alpha <= 0) return;
        this.ctx.fillStyle = `rgba(13, 27, 42, ${alpha})`;
        this.ctx.fillRect(0, 0, this.width, this.height);
    }

    drawHUD(player) {
        if (!player) return;
        const ctx = this.ctx;
        const barW = 150, barH = 10;
        const ratio = Math.max(0, player.stats.hp / player.stats.maxHp);

        ctx.fillStyle = '#333';
        ctx.fillRect(10, 10, barW, barH);
        ctx.fillStyle = ratio > 0.5 ? '#66FF66' : ratio > 0.25 ? '#FFD700' : '#FF4B4B';
        ctx.fillRect(10, 10, barW * ratio, barH);
        ctx.strokeStyle = this.col.accent;
        ctx.strokeRect(10, 10, barW, barH);

        ctx.fillStyle = this.col.node;
        ctx.font = '12px monospace';
        ctx.fillText(`HP: ${player.stats.hp}/${player.stats.maxHp}`, 10, 36);
        if (player.xp !== undefined) ctx.fillText(`XP: ${player.xp}`, 10, 52);
    }

    drawParticles(particles, state) {
        if (!particles) return;

        for (const p of particles) {
            const x = this.applyCamera(p.x, state);
            const y = this.height - 100 - p.y;

            if (p.type === 'glitch') {
                this.ctx.fillStyle = `hsl(${Math.random() * 360}, 100%, 50%)`;
                this.ctx.fillRect(x, y, Math.random() * 15, Math.random() * 5);
            } else {
                this.ctx.fillStyle = this.col.node;
                this.ctx.globalAlpha = Math.max(0, p.life);
                this.ctx.fillRect(x, y, 3, 3);
                this.ctx.globalAlpha = 1.0;
            }
        }
    }
}


// ── systems.js ──────────────────────────────────────────────────
/**
 * Project Dragon Gameplay Systems
 * Handles logic, physics, and game state updates.
 */
class ProjectDragonSystems {
    constructor(callbacks) {
        this.callbacks = callbacks || {};
        this.state = {
            active: false,
            gameTime: 0,
            camera: { x: 0, y: 0 },
            player: {
                x: 100,
                y: 0,
                vx: 0,
                vy: 0,
                grounded: true,
                dead: false,
                stats: { hp: 100, maxHp: 100 },
                skills: {
                    survival: true,
                    chemistry_1: false,
                    engineering_1: false
                }
            },
            input: {
                keys: {},
                mouse: { x: 0, y: 0, down: false }
            },
            particles: [],
            hazards: [
                { x: 400, y: 0, w: 50, h: 50, type: 'spike' },
                { x: 800, y: 0, w: 100, h: 50, type: 'lava' },
                { x: 1200, y: 0, w: 50, h: 50, type: 'spike' },
                { x: 1500, y: 100, w: 50, h: 50, type: 'mine' }
            ],
            victoryX: 2000
        };

        this.constants = {
            gravity: 0.5,
            jumpForce: 12,
            moveSpeed: 5,
            friction: 0.85
        };

        this.setupInput();
        this.checkPermadeath();
    }

    setupInput() {
        window.addEventListener('keydown', (e) => this.state.input.keys[e.code] = true);
        window.addEventListener('keyup', (e) => this.state.input.keys[e.code] = false);
        window.addEventListener('mousedown', (e) => this.state.input.mouse.down = true);
        window.addEventListener('mouseup', (e) => this.state.input.mouse.down = false);
        window.addEventListener('mousemove', (e) => {
            this.state.input.mouse.x = e.clientX;
            this.state.input.mouse.y = e.clientY;
        });
    }

    checkPermadeath() {
        const dead = localStorage.getItem('project_dragon_dead');
        if (dead === 'true') {
            console.log("Systems: PERMADEATH DETECTED. User is locked out.");
            if (this.callbacks.onPermadeath) this.callbacks.onPermadeath();
        }
    }

    startGame() {
        if (localStorage.getItem('project_dragon_dead') === 'true') {
            console.warn("Systems: Cannot start. Subject is terminated.");
            if (this.callbacks.onPermadeath) this.callbacks.onPermadeath();
            return;
        }

        this.state.active = true;
        this.state.gameTime = 0;
        this.resetPlayer();
        console.log("Systems: Game Started");
    }

    resetPlayer() {
        this.state.player.x = 100;
        this.state.player.y = 0;
        this.state.player.vx = 0;
        this.state.player.vy = 0;
        this.state.player.dead = false;
        this.state.player.stats.hp = 100;
        this.state.particles = [];
        this.state.camera.x = 0;
    }

    die() {
        if (this.state.player.dead) return;

        console.log("Systems: CRITICAL FAILURE. Subject Terminated.");
        this.state.player.dead = true;
        this.state.active = false; // Stop update loop logic but keep rendering

        // Particles
        this.spawnParticles(this.state.player.x, this.state.player.y, 40, 'glitch');

        // PERMADEATH: Save death state
        localStorage.setItem('project_dragon_dead', 'true');

        if (this.callbacks.onDeath) this.callbacks.onDeath();
    }

    win() {
        if (this.state.player.dead) return;

        console.log("Systems: MISSION COMPLETE.");
        this.state.active = false;

        if (this.callbacks.onVictory) this.callbacks.onVictory();
    }

    reboot() {
        console.log("Systems: SYSTEM REBOOT. Clearing Permadeath state.");
        localStorage.removeItem('project_dragon_dead');
        this.resetPlayer();
    }

    update(deltaTime) {
        // Always update particles
        this.updateParticles(deltaTime);

        if (!this.state.active) return;

        this.state.gameTime += deltaTime;

        this.updatePlayer();
        this.updateCamera();

        // Hazard Collision
        this.checkHazards();

        // Victory Condition
        if (this.state.player.x >= this.state.victoryX) {
            this.win();
        }

        // Test Death Condition (Fall off world or test key)
        if (this.state.player.y < -500 || this.state.input.keys['KeyK']) {
            this.die(); // Kill key for testing
        }
    }

    updateParticles(dt) {
        for (let i = this.state.particles.length - 1; i >= 0; i--) {
            const p = this.state.particles[i];
            p.life -= dt;
            p.x += p.vx;
            p.y += p.vy;

            // Simple Particle Physics
            p.vy -= 0.5; // Gravity
            p.x += Math.sin(p.life * 10) * 0.5; // "Wafting"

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

    checkHazards() {
        const p = this.state.player;
        const playerBox = {
            x: p.x - 20,
            y: p.y, // Pivot is bottom
            w: 40,
            h: 40
        };

        for (const h of this.state.hazards) {
            // Check overlap
            if (playerBox.x < h.x + h.w &&
                playerBox.x + playerBox.w > h.x &&
                playerBox.y < h.y + h.h &&
                playerBox.y + playerBox.h > h.y) {

                this.die();
                return;
            }
        }
    }

    updatePlayer() {
        const p = this.state.player;
        const k = this.state.input.keys;
        const c = this.constants;

        if (p.dead) return;

        // Movement
        if (k['KeyD'] || k['ArrowRight']) p.vx += 1;
        if (k['KeyA'] || k['ArrowLeft']) p.vx -= 1;

        // Jump
        if ((k['Space'] || k['ArrowUp']) && p.grounded) {
            p.vy = c.jumpForce;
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
            // Impact dust
            if (p.vy < -2) this.spawnParticles(p.x, p.y, 8, 'dust');
            p.vy = 0;
        }

        // Floor Collision (Floor is y=0)
        if (p.y <= 0) {
            p.y = 0;
            p.grounded = true;
        }
    }

    updateCamera() {
        // Camera follows player smoothly
        const targetX = this.state.player.x - 200; // Offset
        this.state.camera.x += (targetX - this.state.camera.x) * 0.1;
    }
}


// ── rooms.js ────────────────────────────────────────────────────
/**
 * Project Dragon - Dungeon Room System
 * Procedural rooms with platforms, hazards, enemies, items, and door transitions.
 * Generated with assistance from slate-coder (Ollama local), fixed by Claude Opus 4.6.
 */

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
        this.background = config.background || '#0D1B2A';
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

    generateEnemies(floor) {
        if (this.type === 'start') return;
        const count = Math.floor(Math.random() * 3);
        const types = [
            { name: 'Skeleton', maxHp: 20, ac: 12, atk: 3, dmg: 4, xp: 15 },
            { name: 'Slime',    maxHp: 15, ac: 10, atk: 2, dmg: 3, xp: 10 }
        ];
        for (let i = 0; i < count; i++) {
            const template = types[Math.floor(Math.random() * Math.min(types.length, floor))];
            this.enemies.push({
                ...template,
                x: Math.floor(Math.random() * (this.width - 100)) + 100,
                y: 0, alive: true
            });
        }
        if (this.type === 'boss') {
            this.enemies.push({
                name: 'Dragon', maxHp: 100, ac: 16, atk: 8, dmg: 10, xp: 50,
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
    }

    generate(floorNumber) {
        this.rooms.clear();
        const sequence = ['start'];
        const midTypes = ['corridor', 'chamber', 'treasure'];
        const midCount = Math.floor(Math.random() * 4) + 3;
        for (let i = 0; i < midCount; i++) {
            sequence.push(midTypes[Math.floor(Math.random() * midTypes.length)]);
        }
        sequence.push('boss');

        for (let i = 0; i < sequence.length; i++) {
            const type = sequence[i];
            const room = new DungeonRoom(i, type, {
                width: this._roomWidth(type),
                name: this._roomName(type, i, floorNumber)
            });
            room.generatePlatforms();
            room.generateHazards(floorNumber);
            room.generateEnemies(floorNumber);
            room.generateItems(type);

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
 * Project Dragon — Combat System
 * Modified: 2026-02-15T14:30:00Z | Author: SLATE-CODER | Change: Implement d20 combat mechanics, enemy classes, turn-based battles, hit/miss calculation, damage display, and death animations.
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

    /** Get player combat stats (including skill bonuses) */
    getPlayerStats() {
        const p = this.systems.state.player;
        const skills = p.skills || {};
        let atk = 3;  // Base attack modifier
        let def = 10; // Base AC
        let dmgBonus = 0;
        let critRange = 20; // Natural 20 = crit

        if (skills.power_strike) { dmgBonus += 2; }
        if (skills.critical_hit) { critRange = 19; } // Crit on 19-20
        if (skills.shield_block) { def += 2; }
        if (skills.multi_hit) { atk += 1; }
        if (skills.survival) { def += 1; }

        return { atk, def, dmgBonus, critRange, maxHp: p.stats.maxHp, hp: p.stats.hp };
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

    /** End combat (victory or flee) */
    endCombat(victory) {
        if (victory && this.currentEnemy) {
            const xpGain = this.currentEnemy.xp || 10;
            this.systems.state.player.xp = (this.systems.state.player.xp || 0) + xpGain;
            this.log(`🏆 Victory! +${xpGain} XP`);
            this.victoryTimer = 1.5;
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

        if (attackRoll === 1) {
            // Critical miss
            this.log(`🎲 Rolled 1 — CRITICAL MISS!`);
        } else if (totalAttack >= enemy.ac) {
            // Hit
            const damage = this.roll(1, 8) + stats.dmgBonus;
            enemy.hp = Math.max(0, enemy.hp - damage);
            this.log(`🎲 Rolled ${attackRoll} — HIT! ${damage} damage`);
        } else {
            // Miss
            this.log(`🎲 Rolled ${attackRoll} — MISS!`);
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

// ── game.js ─────────────────────────────────────────────────────
/**
 * Project Dragon - Game Initialization & Main Loop
 * Connects all subsystems: renderer, systems, combat, dungeon.
 */

const SKILL_TREE = {
    survival:       { xp: 0,   prereqs: [],              label: 'Survivalist' },
    combat_1:       { xp: 50,  prereqs: ['survival'],     label: 'Combatant' },
    power_strike:   { xp: 100, prereqs: ['combat_1'],     label: 'Power Strike' },
    critical_hit:   { xp: 150, prereqs: ['combat_1'],     label: 'Critical Hit' },
    shield_block:   { xp: 100, prereqs: ['combat_1'],     label: 'Shield Block' },
    multi_hit:      { xp: 200, prereqs: ['power_strike'], label: 'Multi-Hit' },
    magic_1:        { xp: 50,  prereqs: ['survival'],     label: 'Mage' },
    fireball:       { xp: 100, prereqs: ['magic_1'],      label: 'Fireball' },
    heal:           { xp: 100, prereqs: ['magic_1'],      label: 'Heal' },
    lightning:      { xp: 150, prereqs: ['magic_1'],      label: 'Lightning' },
    exploration_1:  { xp: 50,  prereqs: ['survival'],     label: 'Explorer' },
    lockpick:       { xp: 75,  prereqs: ['exploration_1'], label: 'Lockpick' },
    trapfind:       { xp: 75,  prereqs: ['exploration_1'], label: 'Trap Finder' },
    stealth:        { xp: 100, prereqs: ['exploration_1'], label: 'Stealth' },
    sprint:         { xp: 75,  prereqs: ['exploration_1'], label: 'Sprint' }
};

class ProjectDragonGame {
    constructor() {
        this.canvas = document.getElementById('forge-canvas');
        if (!this.canvas) {
            console.error('Game: forge-canvas not found');
            return;
        }

        this.renderer = new ProjectDragonRenderer(this.canvas);
        this.systems = new ProjectDragonSystems({
            onDeath: () => this.onDeath(),
            onVictory: () => this.onVictory(),
            onPermadeath: () => this.showPermadeath()
        });
        this.dungeon = new DungeonSystem(this.systems);
        this.combat = new CombatSystem(this.systems);
        this.systems.combat = this.combat;
        this.systems.dungeon = this.dungeon;

        this.screen = 'loading';
        this.lastTime = 0;

        this.setupInput();
        this.init();
    }

    init() {
        if (localStorage.getItem('project_dragon_dead') === 'true') {
            this.screen = 'permadeath';
            this.hideLoading();
            this.loop(0);
            return;
        }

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

    setupInput() {
        window.addEventListener('keydown', (e) => {
            if (this.screen === 'title' && (e.code === 'Space' || e.code === 'Enter')) {
                this.startGame();
                return;
            }
            if (this.screen === 'permadeath' && e.code === 'KeyR') {
                this.systems.reboot();
                this.screen = 'title';
                return;
            }
            if (this.screen !== 'playing') return;

            if (this.combat.active) {
                if (e.code === 'KeyA' || e.code === 'Enter') this.combat.playerAttack();
                else if (e.code === 'KeyF') this.combat.finalizeCombat();
                return;
            }

            if (e.code === 'KeyE') this.tryInteract();
        });
    }

    startGame() {
        this.systems.startGame();
        this.dungeon.generate(1);
        this.systems.state.player.xp = 0;
        this.systems.state.player.skills = { survival: true };
        this.screen = 'playing';
    }

    tryInteract() {
        const room = this.dungeon.getCurrentRoom();
        if (!room) return;
        const px = this.systems.state.player.x;

        for (const door of room.doors) {
            if (Math.abs(px - door.x - door.w / 2) < 40) {
                this.dungeon.transitionToRoom(door.targetRoom);
                const target = this.dungeon.rooms.get(door.targetRoom);
                if (target) {
                    this.systems.state.player.x = door.side === 'right' ? 60 : target.width - 60;
                }
                return;
            }
        }

        for (const enemy of room.enemies) {
            if (enemy.alive && Math.abs(px - enemy.x) < 50) {
                this.combat.startCombat(enemy);
                return;
            }
        }

        for (const item of room.items) {
            if (!item.collected && Math.abs(px - item.x) < 30) {
                item.collected = true;
                if (item.type === 'potion') {
                    const p = this.systems.state.player;
                    p.stats.hp = Math.min(p.stats.maxHp, p.stats.hp + item.value);
                } else if (item.type === 'gold') {
                    this.systems.state.player.xp = (this.systems.state.player.xp || 0) + item.value;
                }
            }
        }
    }

    onDeath() {
        this.screen = 'dead';
        setTimeout(() => { this.screen = 'permadeath'; }, 3000);
    }

    onVictory() { this.screen = 'victory'; }
    showPermadeath() { this.screen = 'permadeath'; }

    loop(timestamp) {
        const dt = Math.min((timestamp - this.lastTime) / 1000, 0.1);
        this.lastTime = timestamp;

        if (this.screen === 'playing') {
            this.systems.update(dt);
            this.dungeon.update(dt);
        }

        this.renderer.render(this.systems.state);

        if (this.screen === 'playing') {
            const room = this.dungeon.getCurrentRoom();
            if (room) this.renderer.drawRoom(room, this.systems.state);
            this.renderer.drawHUD(this.systems.state.player);
            if (this.combat.active) this.renderer.drawCombatOverlay(this.combat);
            if (this.dungeon.transitioning) this.renderer.drawTransition(this.dungeon.transitionAlpha);
        }

        if (this.screen === 'title') this.drawTitle();
        if (this.screen === 'permadeath') this.drawPermadeath();
        if (this.screen === 'victory') this.drawVictory();

        requestAnimationFrame((t) => this.loop(t));
    }

    drawTitle() {
        const ctx = this.renderer.ctx;
        const w = this.renderer.width, h = this.renderer.height;
        ctx.fillStyle = 'rgba(13,27,42,0.9)';
        ctx.fillRect(0, 0, w, h);
        ctx.textAlign = 'center';
        ctx.fillStyle = '#E0FBFC'; ctx.font = '36px monospace';
        ctx.fillText('THE FORGE OF SLATE', w/2, h/2 - 60);
        ctx.fillStyle = '#98C1D9'; ctx.font = '16px monospace';
        ctx.fillText('An AI-driven dungeon scroller', w/2, h/2 - 20);
        ctx.fillStyle = '#FFD700'; ctx.font = '18px monospace';
        ctx.fillText('Press SPACE to begin', w/2, h/2 + 40);
        ctx.fillStyle = '#98C1D9'; ctx.font = '12px monospace';
        ctx.fillText('WASD/Arrows: Move | E: Interact | A: Attack | F: Flee', w/2, h/2 + 80);
        ctx.textAlign = 'left';
    }

    drawPermadeath() {
        const ctx = this.renderer.ctx;
        const w = this.renderer.width, h = this.renderer.height;
        ctx.textAlign = 'center';
        ctx.fillStyle = '#FF4B4B'; ctx.font = '30px monospace';
        ctx.fillText('SUBJECT TERMINATED', w/2, h/2 - 20);
        ctx.fillStyle = '#98C1D9'; ctx.font = '14px monospace';
        ctx.fillText('Permadeath enforced. Press R to reboot.', w/2, h/2 + 20);
        ctx.textAlign = 'left';
    }

    drawVictory() {
        const ctx = this.renderer.ctx;
        const w = this.renderer.width, h = this.renderer.height;
        ctx.fillStyle = 'rgba(13,27,42,0.9)';
        ctx.fillRect(0, 0, w, h);
        ctx.textAlign = 'center';
        ctx.fillStyle = '#FFD700'; ctx.font = '30px monospace';
        ctx.fillText('MISSION COMPLETE', w/2, h/2 - 20);
        ctx.fillStyle = '#E0FBFC'; ctx.font = '16px monospace';
        ctx.fillText('The Dragon has been slain.', w/2, h/2 + 20);
        ctx.textAlign = 'left';
    }
}

// Boot
window.addEventListener('DOMContentLoaded', () => {
    window.game = new ProjectDragonGame();
});

