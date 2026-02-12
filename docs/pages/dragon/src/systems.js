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
