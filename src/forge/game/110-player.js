/**
 * FORGE Player — Character stats, inventory, skills
 * D&D-style stat block + XP/level system from SLATE learning panel
 */

FORGE.Player = (function() {
    'use strict';

    function Player(name, classType) {
        this.name = name || 'Engineer-Alchemist';
        this.classType = classType || 'balanced';

        // D&D stats
        this.stats = this._rollStats(classType);
        this.hp = this.stats.maxHp;
        this.mp = this.stats.maxMp;
        this.xp = 0;
        this.level = 1;
        this.skillPoints = 0;
        this.gold = 10;

        // Position (world coordinates)
        this.x = 2 * FORGE.TILE_SIZE;
        this.y = 6 * FORGE.TILE_SIZE;
        this.facing = 'right';
        this.spriteState = 'idle';

        // Inventory
        this.inventory = [];
        this.equipment = {
            weapon: null,
            armor: null,
            accessory: null,
        };

        // Active skills (max 4)
        this.activeSkills = [];
        this.unlockedSkills = [];

        // Stats tracking (for death screen)
        this.totalKills = 0;
        this.totalDamageDealt = 0;
        this.totalDamageTaken = 0;
        this.roomsExplored = 0;
        this.currentChapter = 1;
    }

    Player.prototype._rollStats = function(classType) {
        var bases = {
            balanced:    { str: 10, dex: 10, int: 10, wis: 10 },
            engineer:    { str: 12, dex: 8,  int: 12, wis: 8  },
            alchemist:   { str: 8,  dex: 10, int: 12, wis: 10 },
        };
        var b = bases[classType] || bases.balanced;

        return {
            str: b.str,
            dex: b.dex,
            int: b.int,
            wis: b.wis,
            defense: 10 + Math.floor((b.dex - 10) / 2),
            maxHp: 20 + Math.floor((b.str - 10) / 2) * 2,
            maxMp: 10 + Math.floor((b.int - 10) / 2) * 2,
        };
    };

    /**
     * Get stat modifier (D&D style: (stat-10)/2 floored).
     */
    Player.prototype.getMod = function(stat) {
        return Math.floor((this.stats[stat] - 10) / 2);
    };

    /**
     * Take damage. Returns false if dead (permadeath).
     */
    Player.prototype.takeDamage = function(amount) {
        var actual = Math.max(0, amount - Math.floor(this.stats.defense / 4));
        this.hp = Math.max(0, this.hp - actual);
        this.totalDamageTaken += actual;
        this.spriteState = 'hurt';
        return this.hp > 0;
    };

    Player.prototype.heal = function(amount) {
        this.hp = Math.min(this.stats.maxHp, this.hp + amount);
    };

    Player.prototype.restoreMp = function(amount) {
        this.mp = Math.min(this.stats.maxMp, this.mp + amount);
    };

    /**
     * Add XP and check for level up. Returns true if leveled up.
     */
    Player.prototype.addXP = function(amount) {
        this.xp += amount;
        var needed = FORGE.XP_PER_LEVEL(this.level);
        if (this.xp >= needed) {
            this.xp -= needed;
            this.level++;
            this.skillPoints++;
            // Level-up stat increases
            this.stats.maxHp += 3;
            this.stats.maxMp += 2;
            this.hp = this.stats.maxHp;
            this.mp = this.stats.maxMp;
            return true;
        }
        return false;
    };

    /**
     * Get XP progress as 0-1 fraction.
     */
    Player.prototype.getXPProgress = function() {
        var needed = FORGE.XP_PER_LEVEL(this.level);
        return this.xp / needed;
    };

    Player.prototype.isAlive = function() {
        return this.hp > 0;
    };

    /**
     * Add item to inventory. Returns false if full.
     */
    Player.prototype.addToInventory = function(item) {
        if (this.inventory.length >= FORGE.MAX_INVENTORY) return false;
        this.inventory.push(item);
        return true;
    };

    Player.prototype.removeFromInventory = function(index) {
        if (index >= 0 && index < this.inventory.length) {
            return this.inventory.splice(index, 1)[0];
        }
        return null;
    };

    /**
     * Equip a weapon/armor/accessory.
     */
    Player.prototype.equip = function(item) {
        if (!item || !item.slot) return false;
        // Unequip current
        if (this.equipment[item.slot]) {
            this.addToInventory(this.equipment[item.slot]);
        }
        this.equipment[item.slot] = item;
        // Apply stat bonuses
        if (item.stats) {
            for (var s in item.stats) {
                if (this.stats[s] !== undefined) {
                    this.stats[s] += item.stats[s];
                }
            }
        }
        return true;
    };

    /**
     * Get attack power (weapon base + STR mod).
     */
    Player.prototype.getAttackPower = function() {
        var weaponBase = this.equipment.weapon ? this.equipment.weapon.damage : 2;
        return weaponBase + this.getMod('str');
    };

    /**
     * Get AC (armor class).
     */
    Player.prototype.getAC = function() {
        var armorBonus = this.equipment.armor ? this.equipment.armor.ac : 0;
        return 10 + this.getMod('dex') + armorBonus;
    };

    /**
     * Serialize for save.
     */
    Player.prototype.serialize = function() {
        return {
            name: this.name,
            classType: this.classType,
            stats: this.stats,
            hp: this.hp,
            mp: this.mp,
            xp: this.xp,
            level: this.level,
            skillPoints: this.skillPoints,
            gold: this.gold,
            x: this.x,
            y: this.y,
            inventory: this.inventory,
            equipment: this.equipment,
            activeSkills: this.activeSkills,
            unlockedSkills: this.unlockedSkills,
            totalKills: this.totalKills,
            totalDamageDealt: this.totalDamageDealt,
            totalDamageTaken: this.totalDamageTaken,
            roomsExplored: this.roomsExplored,
            currentChapter: this.currentChapter,
        };
    };

    /**
     * Deserialize from save data.
     */
    Player.deserialize = function(data) {
        var p = new Player(data.name, data.classType);
        Object.assign(p.stats, data.stats);
        p.hp = data.hp;
        p.mp = data.mp;
        p.xp = data.xp;
        p.level = data.level;
        p.skillPoints = data.skillPoints || 0;
        p.gold = data.gold || 0;
        p.x = data.x;
        p.y = data.y;
        p.inventory = data.inventory || [];
        p.equipment = data.equipment || { weapon: null, armor: null, accessory: null };
        p.activeSkills = data.activeSkills || [];
        p.unlockedSkills = data.unlockedSkills || [];
        p.totalKills = data.totalKills || 0;
        p.totalDamageDealt = data.totalDamageDealt || 0;
        p.totalDamageTaken = data.totalDamageTaken || 0;
        p.roomsExplored = data.roomsExplored || 0;
        p.currentChapter = data.currentChapter || 1;
        return p;
    };

    return Player;
})();
