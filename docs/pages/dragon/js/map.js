/**
 * Project Phoenix — Minimap & Dungeon Map System
 * Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Create minimap with fog of war, full overlay (M key), room connections, current room highlight
 *
 * Renders a corner minimap showing explored rooms as colored squares and
 * a full-screen dungeon map overlay toggled with M. Integrates with
 * DungeonSystem from rooms.js.
 */

class DungeonMap {
    /**
     * @param {DungeonSystem} dungeonSystem - Reference to the dungeon system
     * @param {CanvasRenderingContext2D} ctx - Canvas 2D context for drawing
     */
    constructor(dungeonSystem, ctx) {
        this.dungeon = dungeonSystem;
        this.ctx = ctx;
        this.fullMapOpen = false;

        // Layout cache — recalculated when dungeon is (re)generated
        this.layout = new Map(); // roomId -> { x, y, w, h } in abstract grid coords
        this.layoutDirty = true;

        // Minimap config (corner HUD)
        this.mini = {
            x: 16,           // top-left offset
            y: 16,
            maxWidth: 200,
            maxHeight: 120,
            padding: 8,
            roomSize: 20,    // px per room node
            gap: 10          // px between connected rooms
        };

        // Full map config (overlay)
        this.full = {
            roomSize: 50,
            gap: 24,
            padding: 60
        };

        // Colors by room type
        this.typeColors = {
            start:     '#4FC3F7', // light blue
            corridor:  '#78909C', // blue-grey
            chamber:   '#AB47BC', // purple
            treasure:  '#FFD54F', // gold
            boss:      '#EF5350', // red
            exit:      '#66BB6A', // green
            _default:  '#90A4AE'
        };

        this.fogColor = 'rgba(13, 27, 42, 0.85)';
        this.bgColor  = 'rgba(13, 27, 42, 0.92)';
        this.lineColor = 'rgba(152, 193, 217, 0.5)';
        this.currentRoomGlow = '#E0FBFC';
        this.visitedBorder = '#98C1D9';
        this.unvisitedFill = '#1B2838';

        this._bindInput();
    }

    // ─── Input ──────────────────────────────────────────────

    _bindInput() {
        this._keyHandler = (e) => {
            if (e.code === 'KeyM') {
                this.fullMapOpen = !this.fullMapOpen;
            }
        };
        window.addEventListener('keydown', this._keyHandler);
    }

    destroy() {
        window.removeEventListener('keydown', this._keyHandler);
    }

    // ─── Layout Computation ─────────────────────────────────

    /**
     * Build an abstract grid layout from the dungeon room graph.
     * Rooms are laid out left-to-right along a line with branching
     * for any non-linear connections.
     */
    computeLayout() {
        this.layout.clear();
        if (!this.dungeon || !this.dungeon.rooms || this.dungeon.rooms.size === 0) return;

        const visited = new Set();
        const queue = [{ id: 0, col: 0, row: 0 }];
        let maxCol = 0;
        let maxRow = 0;

        while (queue.length > 0) {
            const { id, col, row } = queue.shift();
            if (visited.has(id)) continue;

            const room = this.dungeon.rooms.get(id);
            if (!room) continue;

            visited.add(id);
            this.layout.set(id, { col, row });
            if (col > maxCol) maxCol = col;
            if (row > maxRow) maxRow = row;

            // Enqueue connected rooms via doors
            let rightCount = 0;
            let downCount = 0;
            for (const door of room.doors) {
                if (visited.has(door.targetRoom)) continue;
                if (door.side === 'right') {
                    queue.push({ id: door.targetRoom, col: col + 1, row });
                    rightCount++;
                } else if (door.side === 'left') {
                    // already visited via parent — skip
                } else if (door.side === 'top' || door.side === 'bottom') {
                    downCount++;
                    queue.push({ id: door.targetRoom, col, row: row + downCount });
                } else {
                    // Fallback: place to the right
                    queue.push({ id: door.targetRoom, col: col + 1, row });
                }
            }
        }

        this.gridCols = maxCol + 1;
        this.gridRows = maxRow + 1;
        this.layoutDirty = false;
    }

    // ─── Color helpers ──────────────────────────────────────

    _roomColor(room) {
        return this.typeColors[room.type] || this.typeColors._default;
    }

    // ─── Drawing: Minimap (corner HUD) ──────────────────────

    drawMinimap() {
        if (!this.dungeon.dungeonGenerated) return;
        if (this.layoutDirty || this.layout.size === 0) this.computeLayout();

        const ctx = this.ctx;
        const m = this.mini;
        const rs = m.roomSize;
        const gap = m.gap;

        const totalW = this.gridCols * (rs + gap) - gap + m.padding * 2;
        const totalH = this.gridRows * (rs + gap) - gap + m.padding * 2;

        // Scale to fit within maxWidth × maxHeight
        const scaleX = Math.min(1, m.maxWidth / totalW);
        const scaleY = Math.min(1, m.maxHeight / totalH);
        const scale = Math.min(scaleX, scaleY);

        ctx.save();
        ctx.translate(m.x, m.y);
        ctx.scale(scale, scale);

        // Background panel
        ctx.fillStyle = this.bgColor;
        ctx.strokeStyle = this.visitedBorder;
        ctx.lineWidth = 1;
        this._roundRect(0, 0, totalW, totalH, 6);
        ctx.fill();
        ctx.stroke();

        // Label
        ctx.fillStyle = this.visitedBorder;
        ctx.font = '10px monospace';
        ctx.textAlign = 'left';
        ctx.fillText('MAP', m.padding, m.padding - 1);

        // Draw connections first (behind rooms)
        this._drawConnections(m.padding, m.padding + 10, rs, gap, false);

        // Draw rooms
        this._drawRooms(m.padding, m.padding + 10, rs, gap, false);

        ctx.restore();
    }

    // ─── Drawing: Full Map Overlay ──────────────────────────

    drawFullMap(canvasWidth, canvasHeight) {
        if (!this.fullMapOpen) return;
        if (!this.dungeon.dungeonGenerated) return;
        if (this.layoutDirty || this.layout.size === 0) this.computeLayout();

        const ctx = this.ctx;
        const f = this.full;
        const rs = f.roomSize;
        const gap = f.gap;

        // Semi-transparent dark overlay
        ctx.fillStyle = this.bgColor;
        ctx.fillRect(0, 0, canvasWidth, canvasHeight);

        const totalW = this.gridCols * (rs + gap) - gap;
        const totalH = this.gridRows * (rs + gap) - gap;
        const offsetX = (canvasWidth - totalW) / 2;
        const offsetY = (canvasHeight - totalH) / 2;

        // Title
        ctx.fillStyle = this.currentRoomGlow;
        ctx.font = 'bold 20px monospace';
        ctx.textAlign = 'center';
        ctx.fillText('DUNGEON MAP', canvasWidth / 2, offsetY - 24);

        // Subtitle
        ctx.fillStyle = this.visitedBorder;
        ctx.font = '12px monospace';
        const currentRoom = this.dungeon.getCurrentRoom();
        const roomName = currentRoom ? currentRoom.name : '';
        const explored = this._countVisited();
        ctx.fillText(
            `${roomName}  ·  ${explored}/${this.dungeon.totalRooms} explored  ·  Press M to close`,
            canvasWidth / 2, offsetY - 8
        );

        // Draw connections
        this._drawConnections(offsetX, offsetY, rs, gap, true);

        // Draw rooms
        this._drawRooms(offsetX, offsetY, rs, gap, true);

        // Legend
        this._drawLegend(canvasWidth, canvasHeight);
    }

    // ─── Shared drawing helpers ─────────────────────────────

    /**
     * Draw doors/connections between rooms as lines.
     */
    _drawConnections(ox, oy, roomSize, gap, showLabels) {
        const ctx = this.ctx;
        const drawn = new Set();

        for (const [id, pos] of this.layout) {
            const room = this.dungeon.rooms.get(id);
            if (!room) continue;

            const cx = ox + pos.col * (roomSize + gap) + roomSize / 2;
            const cy = oy + pos.row * (roomSize + gap) + roomSize / 2;

            for (const door of room.doors) {
                const targetPos = this.layout.get(door.targetRoom);
                if (!targetPos) continue;

                const key = [Math.min(id, door.targetRoom), Math.max(id, door.targetRoom)].join('-');
                if (drawn.has(key)) continue;
                drawn.add(key);

                const targetRoom = this.dungeon.rooms.get(door.targetRoom);
                const bothVisited = room.visited && targetRoom && targetRoom.visited;

                const tx = ox + targetPos.col * (roomSize + gap) + roomSize / 2;
                const ty = oy + targetPos.row * (roomSize + gap) + roomSize / 2;

                ctx.strokeStyle = bothVisited ? this.lineColor : 'rgba(40, 50, 60, 0.4)';
                ctx.lineWidth = bothVisited ? 2 : 1;
                ctx.setLineDash(bothVisited ? [] : [4, 4]);
                ctx.beginPath();
                ctx.moveTo(cx, cy);
                ctx.lineTo(tx, ty);
                ctx.stroke();
                ctx.setLineDash([]);
            }
        }
    }

    /**
     * Draw room nodes.
     */
    _drawRooms(ox, oy, roomSize, gap, showLabels) {
        const ctx = this.ctx;
        const currentId = this.dungeon.currentRoomId;

        for (const [id, pos] of this.layout) {
            const room = this.dungeon.rooms.get(id);
            if (!room) continue;

            const rx = ox + pos.col * (roomSize + gap);
            const ry = oy + pos.row * (roomSize + gap);

            if (room.visited) {
                // Visited room — colored fill
                const color = this._roomColor(room);

                // Current room glow
                if (id === currentId) {
                    ctx.shadowColor = this.currentRoomGlow;
                    ctx.shadowBlur = showLabels ? 14 : 6;
                }

                ctx.fillStyle = color;
                ctx.strokeStyle = id === currentId ? this.currentRoomGlow : this.visitedBorder;
                ctx.lineWidth = id === currentId ? 2.5 : 1;
                this._roundRect(rx, ry, roomSize, roomSize, 4);
                ctx.fill();
                ctx.stroke();

                ctx.shadowBlur = 0;

                // Cleared indicator (check mark)
                if (room.cleared) {
                    ctx.fillStyle = '#0D1B2A';
                    ctx.font = `${Math.floor(roomSize * 0.5)}px monospace`;
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'middle';
                    ctx.fillText('✓', rx + roomSize / 2, ry + roomSize / 2);
                }

                // Type icon for full map
                if (showLabels && !room.cleared) {
                    ctx.fillStyle = '#0D1B2A';
                    ctx.font = `${Math.floor(roomSize * 0.4)}px monospace`;
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'middle';
                    ctx.fillText(this._typeIcon(room.type), rx + roomSize / 2, ry + roomSize / 2);
                }

                // Room name label (full map only)
                if (showLabels) {
                    ctx.fillStyle = this.visitedBorder;
                    ctx.font = '10px monospace';
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'top';
                    ctx.fillText(room.name, rx + roomSize / 2, ry + roomSize + 4);
                }
            } else {
                // Unvisited room — fog of war (dark square with ?)
                ctx.fillStyle = this.unvisitedFill;
                ctx.strokeStyle = 'rgba(60, 70, 80, 0.5)';
                ctx.lineWidth = 1;
                this._roundRect(rx, ry, roomSize, roomSize, 4);
                ctx.fill();
                ctx.stroke();

                if (showLabels) {
                    ctx.fillStyle = 'rgba(100, 110, 120, 0.6)';
                    ctx.font = `${Math.floor(roomSize * 0.45)}px monospace`;
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'middle';
                    ctx.fillText('?', rx + roomSize / 2, ry + roomSize / 2);
                }
            }
        }

        // Reset text baseline
        ctx.textBaseline = 'alphabetic';
    }

    /**
     * Draw a legend in the bottom-right of the full map overlay.
     */
    _drawLegend(canvasWidth, canvasHeight) {
        const ctx = this.ctx;
        const entries = [
            { label: 'Start',    color: this.typeColors.start },
            { label: 'Corridor', color: this.typeColors.corridor },
            { label: 'Chamber',  color: this.typeColors.chamber },
            { label: 'Treasure', color: this.typeColors.treasure },
            { label: 'Boss',     color: this.typeColors.boss },
            { label: 'Unknown',  color: this.unvisitedFill }
        ];
        const entryH = 18;
        const boxSize = 12;
        const x = canvasWidth - 140;
        const y = canvasHeight - entries.length * entryH - 20;

        ctx.fillStyle = 'rgba(13, 27, 42, 0.7)';
        this._roundRect(x - 10, y - 6, 140, entries.length * entryH + 12, 6);
        ctx.fill();

        for (let i = 0; i < entries.length; i++) {
            const ey = y + i * entryH;
            ctx.fillStyle = entries[i].color;
            ctx.fillRect(x, ey, boxSize, boxSize);
            ctx.strokeStyle = this.visitedBorder;
            ctx.lineWidth = 0.5;
            ctx.strokeRect(x, ey, boxSize, boxSize);

            ctx.fillStyle = this.visitedBorder;
            ctx.font = '11px monospace';
            ctx.textAlign = 'left';
            ctx.fillText(entries[i].label, x + boxSize + 6, ey + boxSize - 1);
        }
    }

    // ─── Utility ────────────────────────────────────────────

    _typeIcon(type) {
        switch (type) {
            case 'start':    return '▶';
            case 'corridor': return '═';
            case 'chamber':  return '◆';
            case 'treasure': return '★';
            case 'boss':     return '☠';
            case 'exit':     return '◀';
            default:         return '·';
        }
    }

    _countVisited() {
        let count = 0;
        for (const [, room] of this.dungeon.rooms) {
            if (room.visited) count++;
        }
        return count;
    }

    /**
     * Draw a rounded rectangle path (fill/stroke separately).
     */
    _roundRect(x, y, w, h, r) {
        const ctx = this.ctx;
        ctx.beginPath();
        ctx.moveTo(x + r, y);
        ctx.lineTo(x + w - r, y);
        ctx.quadraticCurveTo(x + w, y, x + w, y + r);
        ctx.lineTo(x + w, y + h - r);
        ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
        ctx.lineTo(x + r, y + h);
        ctx.quadraticCurveTo(x, y + h, x, y + h - r);
        ctx.lineTo(x, y + r);
        ctx.quadraticCurveTo(x, y, x + r, y);
        ctx.closePath();
    }

    /**
     * Mark layout as dirty — call after dungeon regeneration.
     */
    invalidateLayout() {
        this.layoutDirty = true;
    }

    /**
     * Render both minimap and full overlay.
     * Call this from the main render loop AFTER world rendering.
     */
    render(canvasWidth, canvasHeight) {
        // Always draw corner minimap (unless full map is open)
        if (!this.fullMapOpen) {
            this.drawMinimap();
        }

        // Full map overlay on top of everything
        this.drawFullMap(canvasWidth, canvasHeight);
    }
}
