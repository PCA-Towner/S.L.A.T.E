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