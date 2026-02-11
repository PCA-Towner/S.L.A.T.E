/**
 * Project Phoenix - Dungeon Room System
 * Procedural rooms with platforms, hazards, enemies, items, NPC spawns, and door transitions.
 * Generated with assistance from slate-coder (Ollama local), fixed by Claude Opus 4.6.
 * Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add NPC spawn system — 5 NPC types mapped to room types and SLATE tiers
 */

// ── NPC Definitions (mapped to SLATE permission tiers) ──────────
const NPC_DEFS = {
    sage:            { name: 'The Sage',               icon: '🧙', tier: 0, rooms: ['start'],    topics: ['help', 'lore', 'warning'] },
    alchemist:       { name: 'The Alchemist',          icon: '⚗️', tier: 1, rooms: ['corridor'],  topics: ['help', 'trade', 'lore'] },
    blacksmith:      { name: 'The Blacksmith',         icon: '⚒️', tier: 2, rooms: ['chamber'],   topics: ['help', 'trade', 'lore'] },
    architect:       { name: 'The Architect',          icon: '📐', tier: 4, rooms: ['treasure'],  topics: ['help', 'lore'] },
    aetherwyrm_echo: { name: 'Echo of the Aetherwyrm', icon: '🐉', tier: 5, rooms: ['boss'],     topics: ['warning', 'taunt'] },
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
        // Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Add DungeonMap reference for minimap/fog-of-war
        this.map = null; // Set after DungeonMap is instantiated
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
