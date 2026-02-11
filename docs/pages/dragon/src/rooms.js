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
