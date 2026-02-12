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
