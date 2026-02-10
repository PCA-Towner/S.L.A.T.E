/**
 * FORGE World — Linear dungeon generation
 * 10-15 rooms per run, 5 chapters, linear progression
 * Room types: corridor, encounter, rest, shop, treasure, boss
 */

FORGE.Room = (function() {
    'use strict';

    /**
     * @param {object} config
     * @param {string} config.type - corridor|encounter|rest|shop|treasure|boss
     * @param {number} config.chapter - 1-5
     * @param {number} config.index - Room index in dungeon
     */
    function Room(config) {
        this.type = config.type || 'corridor';
        this.chapter = config.chapter || 1;
        this.index = config.index || 0;
        this.width = config.width || 16;
        this.height = config.height || 12;
        this.completed = false;
        this.visited = false;

        // Entities in this room
        this.enemies = [];
        this.npcs = [];
        this.loot = [];

        // Tilemap (2D array of tile IDs)
        this.tilemap = [];

        // Narrative text (AI-generated or fallback)
        this.narration = '';

        this._generate();
    }

    Room.prototype._generate = function() {
        var w = this.width;
        var h = this.height;
        this.tilemap = [];

        for (var y = 0; y < h; y++) {
            var row = [];
            for (var x = 0; x < w; x++) {
                if (y === 0) {
                    row.push(2); // Wall top
                } else if (y === h - 1) {
                    row.push(2); // Wall bottom
                } else if (x === 0 || x === w - 1) {
                    row.push(3); // Wall side
                } else {
                    row.push(1); // Floor
                }
            }
            this.tilemap.push(row);
        }

        // Add features based on room type
        switch (this.type) {
            case 'encounter':
                this._addEnemies();
                break;
            case 'rest':
                this._addNPC('sage');
                break;
            case 'shop':
                this._addNPC('blacksmith');
                this._addNPC('alchemist');
                break;
            case 'treasure':
                this._addChest();
                break;
            case 'boss':
                this._addBoss();
                break;
        }

        // Door at right wall (except boss rooms)
        if (this.type !== 'boss' || this.completed) {
            this.tilemap[Math.floor(h / 2)][w - 1] = 4; // Door
        }

        // Entry door at left wall
        if (this.index > 0) {
            this.tilemap[Math.floor(h / 2)][0] = 4; // Door
        }

        // Torches on walls
        if (this.width > 6) {
            this.tilemap[0][3] = 7;
            this.tilemap[0][w - 4] = 7;
        }
    };

    Room.prototype._addEnemies = function() {
        var count = Math.min(1 + Math.floor(this.chapter / 2), 4);
        var enemyTypes = ['goblin', 'skeleton', 'golem'];
        var maxType = Math.min(this.chapter, enemyTypes.length);

        for (var i = 0; i < count; i++) {
            var typeIdx = Math.floor(Math.random() * maxType);
            this.enemies.push({
                type: enemyTypes[typeIdx],
                x: 6 + Math.floor(Math.random() * (this.width - 8)) * FORGE.TILE_SIZE,
                y: 3 + Math.floor(Math.random() * (this.height - 6)) * FORGE.TILE_SIZE,
                stats: this._getEnemyStats(enemyTypes[typeIdx]),
            });
        }
    };

    Room.prototype._getEnemyStats = function(type) {
        var scaling = 1 + (this.chapter - 1) * 0.3;
        var base = {
            goblin:   { hp: 8,  ac: 10, str: 2, dex: 3, damage: '1d4', xp: 15 },
            skeleton: { hp: 12, ac: 12, str: 3, dex: 2, damage: '1d6', xp: 25 },
            golem:    { hp: 20, ac: 14, str: 5, dex: 1, damage: '1d8', xp: 40 },
        };
        var s = base[type] || base.goblin;
        return {
            hp: Math.floor(s.hp * scaling),
            maxHp: Math.floor(s.hp * scaling),
            ac: s.ac + Math.floor((this.chapter - 1) / 2),
            str: Math.floor(s.str * scaling),
            dex: s.dex,
            damage: s.damage,
            xp: Math.floor(s.xp * scaling),
            type: type,
        };
    };

    Room.prototype._addNPC = function(role) {
        this.npcs.push({
            role: role,
            name: this._getNPCName(role),
            x: 7 * FORGE.TILE_SIZE,
            y: 5 * FORGE.TILE_SIZE,
        });
    };

    Room.prototype._getNPCName = function(role) {
        var names = {
            sage: ['Matthias', 'Celeste', 'Orwin'],
            blacksmith: ['Gunther', 'Helga', 'Tomas'],
            alchemist: ['Lucia', 'Ambrose', 'Sigrid'],
            architect: ['Vitruvius', 'Daedalus'],
        };
        var options = names[role] || ['Stranger'];
        return options[Math.floor(Math.random() * options.length)];
    };

    Room.prototype._addChest = function() {
        var cx = Math.floor(this.width / 2);
        var cy = Math.floor(this.height / 2);
        this.tilemap[cy][cx] = 5; // Chest tile
        this.loot.push({
            x: cx * FORGE.TILE_SIZE,
            y: cy * FORGE.TILE_SIZE,
            opened: false,
        });
    };

    Room.prototype._addBoss = function() {
        var bossTypes = [
            'goblin_tinker', 'skeleton_forgemaster',
            'clockwork_golem', 'drake_lieutenant', 'aetherwyrm'
        ];
        var bossType = bossTypes[Math.min(this.chapter - 1, bossTypes.length - 1)];
        var scaling = 1 + (this.chapter - 1) * 0.5;

        this.enemies.push({
            type: bossType,
            isBoss: true,
            x: (this.width - 4) * FORGE.TILE_SIZE,
            y: Math.floor(this.height / 2) * FORGE.TILE_SIZE,
            stats: {
                hp: Math.floor(40 * scaling),
                maxHp: Math.floor(40 * scaling),
                ac: 13 + this.chapter,
                str: Math.floor(5 * scaling),
                dex: 2,
                damage: '2d6',
                xp: Math.floor(100 * scaling),
                type: bossType,
                phases: 2 + Math.floor(this.chapter / 2),
                currentPhase: 1,
            },
        });
    };

    return Room;
})();


// ─── World (Dungeon) ─────────────────────────────────────────────────────────

FORGE.World = (function() {
    'use strict';

    function World(seed) {
        this.seed = seed || Date.now();
        this.rooms = [];
        this.currentRoomIndex = 0;
    }

    /**
     * Generate a full dungeon for a chapter.
     * @param {number} chapter - 1-5
     */
    World.prototype.generateChapter = function(chapter) {
        this.rooms = [];
        this.currentRoomIndex = 0;

        var roomCount = FORGE.ROOMS_PER_CHAPTER[chapter - 1] || 3;

        // Room type pattern per chapter
        var patterns = {
            1: ['corridor', 'encounter', 'boss'],
            2: ['encounter', 'rest', 'boss'],
            3: ['encounter', 'shop', 'boss'],
            4: ['encounter', 'treasure', 'boss'],
            5: ['encounter', 'encounter', 'boss'],
        };

        var pattern = patterns[chapter] || patterns[1];

        for (var i = 0; i < roomCount; i++) {
            var type = pattern[Math.min(i, pattern.length - 1)];
            this.rooms.push(new FORGE.Room({
                type: type,
                chapter: chapter,
                index: i,
                width: type === 'boss' ? 20 : 16,
                height: type === 'boss' ? 14 : 12,
            }));
        }
    };

    World.prototype.getCurrentRoom = function() {
        return this.rooms[this.currentRoomIndex] || null;
    };

    World.prototype.advanceRoom = function() {
        if (this.currentRoomIndex < this.rooms.length - 1) {
            this.currentRoomIndex++;
            return this.getCurrentRoom();
        }
        return null; // End of chapter
    };

    World.prototype.getRoomCount = function() {
        return this.rooms.length;
    };

    World.prototype.isChapterComplete = function() {
        var lastRoom = this.rooms[this.rooms.length - 1];
        return lastRoom && lastRoom.completed;
    };

    return World;
})();
