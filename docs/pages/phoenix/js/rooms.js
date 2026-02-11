// rooms.js

/**
 * Project Dragon — Dungeon Room System
 * Modified: 2023-03-15T14:30:00Z | Author: SLATE-CODER | Change: Create procedural room generation with doors, transitions, state
 *
 * Procedurally generated dungeon rooms with walls, floors, doors,
 * hazards, enemies, and treasure. Integrates with systems.js.
 */

class DungeonRoom {
    constructor(id, type, config = {}) {
        this.id = id;
        this.type = type; // 'start' | 'corridor' | 'chamber' | 'treasure' | 'boss' | 'exit'
        this.width = config.width || 800;
        this.height = config.height || 400;
        this.cleared = false;
        this.visited = false;
        this.doors = []; // { side: 'left'|'right'|'top', targetRoom: id, x, y, width, height, locked }
        this.platforms = [];
        this.hazards = [];
        this.enemies = [];
        this.items = [];
        this.background = config.background || '#0D1B2A';
        this.name = config.name || `Room ${id}`;
    }

    generatePlatforms() {
        // Implement platform generation logic here
    }

    generateHazards(floorNumber) {
        // Implement hazard generation logic here
    }

    generateEnemies(floorNumber) {
        // Implement enemy generation logic here
    }

    generateItems(type) {
        // Implement item generation logic here based on room type
    }
}

class DungeonSystem {
    constructor(systems, rooms = new Map()) {
        this.systems = systems;
        this.rooms = rooms;
        this.currentRoomId = 0;
        this.totalRooms = 0;
        this.dungeonGenerated = false;
        this.transitionTimer = 0;
        this.transitioning = false;
        this.transitionTarget = null;
        this.transitionAlpha = 0;
        this.roomsCleared = 0;
        // Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Add DungeonMap reference for minimap integration
        this.map = null; // Set after DungeonMap is instantiated
    }

    /** Return current DungeonRoom or null */
    getCurrentRoom() {
        return this.rooms.get(this.currentRoomId) || null;
    }

    generate(floorNumber = 1) {
        // Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Implement generate with map invalidation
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

        // Invalidate minimap layout on regeneration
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
            case 'boss': return `Boss Lair (F${floor})`;
            default: return `Room ${index}`;
        }
    }

    transitionToRoom(targetRoomId) {
        if (!this.transitioning && this.rooms.has(targetRoomId)) {
            this.transitionTarget = targetRoomId;
            this.transitioning = true;
            this.transitionTimer = 0;
            this.systems.renderer.fadeOut();
        }
    }

    update(deltaTime) {
        if (this.transitioning) {
            this.transitionTimer += deltaTime;
            if (this.transitionTimer > 1000) { // Transition takes 1 second
                this.currentRoomId = this.transitionTarget;
                // Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Mark room visited on transition for fog-of-war
                const room = this.rooms.get(this.currentRoomId);
                if (room) room.visited = true;
                this.transitioning = false;
                this.systems.renderer.fadeIn();
            }
        }
    }
}

// systems.js

/**
 * Project Dragon Gameplay Systems
 * Handles logic, physics, and game state updates.
 */
class ProjectDragonSystems {
    constructor(callbacks) {
        // ... (constructor remains mostly the same)
        this.dungeon = new DungeonSystem(this);
    }

    setupInput() {
        // ... (setupInput method remains the same)

        window.addEventListener('keydown', (e) => {
            if (e.code === 'ArrowRight' && !this.state.player.dead && !this.dungeon.transitioning) {
                this.dungeon.transitionToRoom(this.dungeon.currentRoomId + 1);
            }
            // ... (other key events)
        });
    }

    update(deltaTime) {
        // ... (update method remains mostly the same)

        this.dungeon.update(deltaTime);

        if (!this.state.player.dead && !this.dungeon.transitioning) {
            // ... (player movement and other updates)
        }
    }

    render(renderer) {
        // ... (render method remains mostly the same)

        if (this.dungeon.rooms.has(this.dungeon.currentRoomId)) {
            const room = this.dungeon.rooms.get(this.dungeon.currentRoomId);
            renderer.drawRoom(room);
        }
    }
}