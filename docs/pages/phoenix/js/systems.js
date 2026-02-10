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
