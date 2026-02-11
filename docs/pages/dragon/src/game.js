/**
 * Project Phoenix — Game Initialization & Main Loop
 * Modified: 2026-02-10T20:30:00-05:00 | Author: Claude Opus 4.6 | Change: Add skill unlock system — auto-unlock based on XP + prereqs from SKILL_TREE
 * Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add AI NPC dialogue system — Ollama REST API + pre-baked fallback
 * Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Add 5-chapter story progression with branching choices, boss defeat tracking, chapter intro/branch screens
 * Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Add permadeath with AI epitaph, checksum save validation, death counter
 * Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Add mobile touch controls — virtual D-pad + action buttons, responsive viewport
 *
 * Connects all subsystems: renderer, systems, dungeon, combat, map.
 * Manages game screens (loading → title → playing → permadeath/victory).
 */

// ── Skill Tree (30 nodes across 5 branches — spec 028) ─────────
// Modified: 2026-02-10T19:45:00-05:00 | Author: Claude Opus 4.6 | Change: Expand to 30 nodes, add Chemistry + Engineering branches per spec 028
const SKILL_TREE = {
    // ── Root ──
    survival:          { xp: 0,   prereqs: [],                  label: 'Survivalist',      branch: 'core' },

    // ── Combat Branch ──
    combat_1:          { xp: 50,  prereqs: ['survival'],         label: 'Combatant',        branch: 'combat' },
    power_strike:      { xp: 100, prereqs: ['combat_1'],         label: 'Power Strike',     branch: 'combat' },
    critical_hit:      { xp: 150, prereqs: ['combat_1'],         label: 'Critical Hit',     branch: 'combat' },
    shield_block:      { xp: 100, prereqs: ['combat_1'],         label: 'Shield Block',     branch: 'combat' },
    multi_hit:         { xp: 200, prereqs: ['power_strike'],     label: 'Multi-Hit',        branch: 'combat' },
    berserker_rage:    { xp: 300, prereqs: ['multi_hit'],        label: 'Berserker Rage',   branch: 'combat' },
    assassinate:       { xp: 250, prereqs: ['critical_hit'],     label: 'Assassinate',      branch: 'combat' },
    fortress:          { xp: 200, prereqs: ['shield_block'],     label: 'Fortress',         branch: 'combat' },

    // ── Magic Branch ──
    magic_1:           { xp: 50,  prereqs: ['survival'],         label: 'Mage',             branch: 'magic' },
    fireball:          { xp: 100, prereqs: ['magic_1'],          label: 'Fireball',         branch: 'magic' },
    heal:              { xp: 100, prereqs: ['magic_1'],          label: 'Heal',             branch: 'magic' },
    lightning:         { xp: 150, prereqs: ['magic_1'],          label: 'Lightning',        branch: 'magic' },
    meteor:            { xp: 250, prereqs: ['fireball'],         label: 'Meteor',           branch: 'magic' },
    chain_lightning:   { xp: 250, prereqs: ['lightning'],        label: 'Chain Lightning',  branch: 'magic' },
    resurrect:         { xp: 300, prereqs: ['heal'],             label: 'Resurrect',        branch: 'magic' },

    // ── Exploration Branch ──
    exploration_1:     { xp: 50,  prereqs: ['survival'],         label: 'Explorer',         branch: 'exploration' },
    lockpick:          { xp: 75,  prereqs: ['exploration_1'],    label: 'Lockpick',         branch: 'exploration' },
    trapfind:          { xp: 75,  prereqs: ['exploration_1'],    label: 'Trap Finder',      branch: 'exploration' },
    stealth:           { xp: 100, prereqs: ['exploration_1'],    label: 'Stealth',          branch: 'exploration' },
    sprint:            { xp: 75,  prereqs: ['exploration_1'],    label: 'Sprint',           branch: 'exploration' },
    master_thief:      { xp: 200, prereqs: ['lockpick'],         label: 'Master Thief',     branch: 'exploration' },
    shadow_step:       { xp: 200, prereqs: ['stealth'],          label: 'Shadow Step',      branch: 'exploration' },

    // ── Chemistry Branch (spec 028: Apprentice → Combustion → Steam → Lightning Rod → Dragon's Bane) ──
    chemistry_1:       { xp: 50,  prereqs: ['survival'],         label: 'Apprentice Chemist', branch: 'chemistry' },
    combustion:        { xp: 100, prereqs: ['chemistry_1'],      label: 'Combustion Theory',  branch: 'chemistry' },
    potion_craft:      { xp: 100, prereqs: ['chemistry_1'],      label: 'Potion Craft',       branch: 'chemistry' },
    steam_power:       { xp: 200, prereqs: ['combustion'],       label: 'Steam Engine',       branch: 'chemistry' },
    lightning_rod:     { xp: 250, prereqs: ['steam_power'],      label: 'Lightning Rod',      branch: 'chemistry' },
    dragons_bane:      { xp: 400, prereqs: ['lightning_rod'],    label: "Dragon's Bane",      branch: 'chemistry' },

    // ── Engineering Branch (spec 028: Apprentice → Crossbow → Fire Bolts → Clockwork → Grand Mechanism) ──
    engineering_1:     { xp: 50,  prereqs: ['survival'],         label: 'Apprentice Engineer', branch: 'engineering' },
    crossbow:          { xp: 100, prereqs: ['engineering_1'],    label: 'Crossbow',            branch: 'engineering' },
    fortify:           { xp: 100, prereqs: ['engineering_1'],    label: 'Fortify',             branch: 'engineering' },
    fire_bolts:        { xp: 200, prereqs: ['crossbow'],         label: 'Fire Bolts',          branch: 'engineering' },
    clockwork:         { xp: 300, prereqs: ['fire_bolts'],       label: 'Clockwork Companion', branch: 'engineering' },
    grand_mechanism:   { xp: 400, prereqs: ['clockwork'],        label: 'Grand Mechanism',     branch: 'engineering' }
};

// ── Main Game Class ─────────────────────────────────────────────
class ProjectPhoenixGame {
    constructor() {
        this.canvas = document.getElementById('forge-canvas');
        if (!this.canvas) {
            console.error('Game: forge-canvas not found');
            return;
        }

        // Subsystem instantiation
        this.renderer = new ProjectPhoenixRenderer(this.canvas);
        this.audio    = new ProjectPhoenixAudio();
        this.lighting = new ProjectPhoenixLighting();
        this.systems  = new ProjectPhoenixSystems({
            onDeath:     () => this.onDeath(),
            onVictory:   () => this.onVictory(),
            onPermadeath:() => this.showPermadeath()
        });
        this.dungeon = new DungeonSystem(this.systems);
        this.combat  = new CombatSystem(this.systems);
        this.map     = new DungeonMap(this.dungeon, this.renderer.ctx);

        // Wire cross-references so subsystems can talk to each other
        this.systems.combat  = this.combat;
        this.systems.dungeon = this.dungeon;
        this.dungeon.map     = this.map;   // rooms.js calls this.map.invalidateLayout()

        this.screen        = 'loading';
        this.lastTime      = 0;
        this.inventoryOpen = false;

        // NPC dialogue state
        // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add NPC dialogue state tracking
        this.dialogue = {
            active: false,
            npcName: '',
            npcIcon: '',
            tier: 0,
            text: '',
            source: '',
            topics: [],
            topicIndex: 0,
            npcKey: '',
            loading: false
        };
        this._forgeContentCache = null;

        // Chapter progression state
        // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Add chapter tracking for 5-chapter story arc
        this.chapter = 1;
        this.chapterScreen = null; // null | 'intro' | 'branch'
        this.branchOptions = null; // { text, options[] } from CHAPTERS[n].branch

        // Permadeath state
        // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Track epitaph and death stats for permadeath screen
        this.deathEpitaph = null;
        this.deathStats = null;

        // Mobile touch controls
        // Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Virtual D-pad and action buttons for touch devices
        this.isTouchDevice = ('ontouchstart' in window) || (navigator.maxTouchPoints > 0);
        this.touchState = {
            left: false,
            right: false,
            jump: false,
            attack: false,
            interact: false,
            inventory: false,
            map: false,
            potion: false
        };
        this.activeTouches = new Map(); // trackingId → button name

        this.setupInput();
        if (this.isTouchDevice) this.setupTouchInput();
        this.init();
    }

    // ── Loading Screen ──────────────────────────────────────────
    init() {
        // Check permadeath flag
        if (localStorage.getItem('project_phoenix_dead') === 'true') {
            this.screen = 'permadeath';
            this.hideLoading();
            this.loop(0);
            return;
        }

        // Simulate loading progress
        const loadingFill = document.getElementById('loading-fill');
        let progress = 0;
        const interval = setInterval(() => {
            progress += Math.random() * 15 + 5;
            if (loadingFill) loadingFill.style.width = Math.min(progress, 100) + '%';
            if (progress >= 100) {
                clearInterval(interval);
                setTimeout(() => {
                    this.hideLoading();
                    this.screen = 'title';
                    this.loop(0);
                }, 300);
            }
        }, 100);
    }

    hideLoading() {
        const el = document.getElementById('forge-loading');
        if (el) el.style.display = 'none';
    }

    // ── Input ───────────────────────────────────────────────────
    setupInput() {
        window.addEventListener('keydown', (e) => {
            // Title screen
            if (this.screen === 'title') {
                if (e.code === 'Space' || e.code === 'Enter') {
                    this.startGame();
                    return;
                }
                if (e.code === 'KeyC' && this.hasSaveGame()) {
                    this.loadGame();
                    return;
                }
            }

            // Permadeath — reboot
            if (this.screen === 'permadeath' && e.code === 'KeyR') {
                this.systems.reboot();
                this.screen = 'title';
                return;
            }

            if (this.screen !== 'playing') return;

            // Chapter intro screen — press SPACE to start chapter
            // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Chapter intro/branch screen input handling
            if (this.chapterScreen === 'intro') {
                if (e.code === 'Space' || e.code === 'Enter') {
                    this.chapterScreen = null;
                }
                return;
            }

            // Chapter branch screen — pick path with number keys
            if (this.chapterScreen === 'branch') {
                if (this.branchOptions && e.code >= 'Digit1' && e.code <= 'Digit9') {
                    const idx = parseInt(e.code.replace('Digit', '')) - 1;
                    if (idx < this.branchOptions.options.length) {
                        this.advanceChapter();
                    }
                }
                return;
            }

            // NPC dialogue input — intercepts all other gameplay input
            // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add dialogue keyboard controls
            if (this.dialogue.active) {
                if (e.code === 'Escape') {
                    this.closeDialogue();
                } else if (e.code >= 'Digit1' && e.code <= 'Digit9') {
                    const topicIdx = parseInt(e.code.replace('Digit', '')) - 1;
                    if (topicIdx < this.dialogue.topics.length) {
                        this.dialogue.topicIndex = topicIdx;
                        this.fetchNPCDialogue(this.dialogue.npcKey, this.dialogue.topics[topicIdx]);
                    }
                }
                return;
            }

            // Combat input (attack / flee / use potion)
            if (this.combat.active) {
                if (e.code === 'KeyA' || e.code === 'Enter') { this.audio.play('attack_swing'); this.combat.playerAttack(); }
                else if (e.code === 'KeyF') this.combat.finalizeCombat();
                else if (e.code === 'KeyP') {
                    // Use first potion in inventory during combat
                    const potionIdx = this.systems.state.inventory.findIndex(i => i.type === 'potion');
                    if (potionIdx >= 0) this.useInventoryItem(potionIdx);
                }
                return;
            }

            // Toggle inventory overlay
            if (e.code === 'KeyI') {
                this.audio.play('menu_select');
                this.inventoryOpen = !this.inventoryOpen;
                return;
            }

            // Use inventory item by number key (1-9)
            if (this.inventoryOpen && e.code >= 'Digit1' && e.code <= 'Digit9') {
                const idx = parseInt(e.code.replace('Digit', '')) - 1;
                this.useInventoryItem(idx);
                return;
            }

            // Save/Load
            if (e.code === 'F5') { this.saveGame(); return; }
            if (e.code === 'F9') { this.loadGame(); return; }

            // Map overlay is handled by DungeonMap's own key listener (M key)

            // Interact
            if (e.code === 'KeyE') this.tryInteract();
        });
    }

    // ── Touch Input ──────────────────────────────────────────
    // Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Handle touch events for virtual D-pad and action buttons
    setupTouchInput() {
        // Ensure viewport is set for mobile
        if (!document.querySelector('meta[name="viewport"]')) {
            const meta = document.createElement('meta');
            meta.name = 'viewport';
            meta.content = 'width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no';
            document.head.appendChild(meta);
        }

        // Prevent default touch behaviors (scrolling, zooming)
        this.canvas.addEventListener('touchstart', (e) => { e.preventDefault(); this._handleTouches(e); }, { passive: false });
        this.canvas.addEventListener('touchmove', (e) => { e.preventDefault(); this._handleTouches(e); }, { passive: false });
        this.canvas.addEventListener('touchend', (e) => { e.preventDefault(); this._handleTouchEnd(e); }, { passive: false });
        this.canvas.addEventListener('touchcancel', (e) => { e.preventDefault(); this._handleTouchEnd(e); }, { passive: false });
    }

    _getTouchButtons() {
        // Virtual button layout (positions are ratios of canvas dimensions)
        const w = this.renderer.width;
        const h = this.renderer.height;
        const bSize = Math.min(60, w * 0.08); // Button size adapts to screen
        const pad = bSize * 0.4;
        const dpadX = bSize * 1.8;
        const dpadY = h - bSize * 3.2;

        return {
            left:      { x: dpadX - bSize - pad, y: dpadY, w: bSize, h: bSize, key: 'ArrowLeft' },
            right:     { x: dpadX + bSize + pad, y: dpadY, w: bSize, h: bSize, key: 'ArrowRight' },
            jump:      { x: dpadX,               y: dpadY - bSize - pad, w: bSize, h: bSize, key: 'Space' },
            attack:    { x: w - bSize * 2.5,     y: h - bSize * 2.2, w: bSize, h: bSize, key: 'KeyA' },
            interact:  { x: w - bSize * 1.2,     y: h - bSize * 3.5, w: bSize, h: bSize, key: 'KeyE' },
            inventory: { x: w - bSize * 3.8,     y: h - bSize * 3.5, w: bSize, h: bSize, key: 'KeyI' },
            potion:    { x: w - bSize * 1.2,     y: h - bSize * 2.2, w: bSize, h: bSize, key: 'KeyP' }
        };
    }

    _hitTestButton(tx, ty, btn) {
        // Enlarge hit area by 25% for fat-finger friendliness
        const margin = btn.w * 0.25;
        return tx >= btn.x - margin && tx <= btn.x + btn.w + margin &&
               ty >= btn.y - margin && ty <= btn.y + btn.h + margin;
    }

    _handleTouches(e) {
        const buttons = this._getTouchButtons();
        const keys = this.systems.state.input.keys;

        // Reset all touch-driven keys
        for (const name of Object.keys(buttons)) {
            this.touchState[name] = false;
        }

        // Map active touches to buttons
        this.activeTouches.clear();
        for (let i = 0; i < e.touches.length; i++) {
            const t = e.touches[i];
            const rect = this.canvas.getBoundingClientRect();
            const tx = t.clientX - rect.left;
            const ty = t.clientY - rect.top;

            for (const [name, btn] of Object.entries(buttons)) {
                if (this._hitTestButton(tx, ty, btn)) {
                    this.touchState[name] = true;
                    this.activeTouches.set(t.identifier, name);
                }
            }

            // Screen-level taps for menu screens
            if (this.screen === 'title') {
                this.startGame();
            } else if (this.screen === 'permadeath') {
                this.systems.reboot();
                this.screen = 'title';
            } else if (this.chapterScreen === 'intro') {
                this.chapterScreen = null;
            }
        }

        // Sync touch state to key state
        for (const [name, btn] of Object.entries(buttons)) {
            keys[btn.key] = this.touchState[name];
        }
    }

    _handleTouchEnd(e) {
        const buttons = this._getTouchButtons();
        const keys = this.systems.state.input.keys;

        // Remove ended touches
        for (let i = 0; i < e.changedTouches.length; i++) {
            this.activeTouches.delete(e.changedTouches[i].identifier);
        }

        // Recalculate from remaining touches
        for (const name of Object.keys(buttons)) {
            this.touchState[name] = false;
        }
        for (const name of this.activeTouches.values()) {
            this.touchState[name] = true;
        }

        // Sync
        for (const [name, btn] of Object.entries(buttons)) {
            keys[btn.key] = this.touchState[name];
        }
    }

    // ── Draw Touch Controls ─────────────────────────────────────
    // Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Virtual D-pad + action button overlay for mobile
    drawTouchControls() {
        const ctx = this.renderer.ctx;
        const buttons = this._getTouchButtons();
        const ts = this.touchState;

        ctx.save();
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';

        for (const [name, btn] of Object.entries(buttons)) {
            const pressed = ts[name];
            const r = btn.r;

            // Button disc
            ctx.beginPath();
            ctx.arc(btn.x, btn.y, r, 0, Math.PI * 2);
            ctx.fillStyle = pressed ? 'rgba(0,200,255,0.45)' : 'rgba(0,200,255,0.15)';
            ctx.fill();
            ctx.lineWidth = 2;
            ctx.strokeStyle = pressed ? 'rgba(0,200,255,0.9)' : 'rgba(0,200,255,0.4)';
            ctx.stroke();

            // Label
            const labels = {
                left: '\u25C0', right: '\u25B6', jump: '\u25B2',
                attack: 'A', interact: 'E', inventory: 'I', potion: 'P'
            };
            ctx.font = `${Math.round(r * 0.7)}px monospace`;
            ctx.fillStyle = pressed ? 'rgba(255,255,255,0.95)' : 'rgba(200,220,255,0.7)';
            ctx.fillText(labels[name] || name[0].toUpperCase(), btn.x, btn.y);
        }

        ctx.restore();
    }

    // ── Start Game ──────────────────────────────────────────────
    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Start at chapter 1 with intro screen
    startGame() {
        this.audio.init();    // Must be in user-gesture handler
        this.audio.resume();
        this.systems.startGame();
        this.chapter = 1;
        this.dungeon.generate(this.chapter);
        this.systems.state.player.xp = 0;
        this.systems.state.player.skills = { survival: true };
        this.screen = 'playing';
        this.chapterScreen = 'intro';
        this.audio.setChapter(1);
        this.audio.play('chapter_transition');
        this.lighting.setChapter(1);
    }

    // ── Skill Unlock System ─────────────────────────────────────
    /**
     * Check all skills in SKILL_TREE and unlock any whose XP threshold
     * is met and whose prerequisites are all unlocked.
     * Returns array of newly unlocked skill keys.
     */
    checkSkillUnlocks() {
        const p = this.systems.state.player;
        const skills = p.skills;
        const unlocked = [];

        for (const [key, node] of Object.entries(SKILL_TREE)) {
            if (skills[key]) continue; // Already unlocked
            if (p.xp < node.xp) continue; // Not enough XP
            // Check prerequisites
            const prereqsMet = node.prereqs.every(req => skills[req]);
            if (!prereqsMet) continue;

            skills[key] = true;
            unlocked.push(key);
        }

        return unlocked;
    }

    // ── Interaction: doors, NPCs, enemies, items ─────────────
    // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Add NPC interaction before enemies
    tryInteract() {
        const room = this.dungeon.getCurrentRoom();
        if (!room) return;
        const px = this.systems.state.player.x;

        // Doors — transition to connected room
        for (const door of room.doors) {
            if (Math.abs(px - door.x - door.w / 2) < 40) {
                this.audio.play('door_open');
                this.dungeon.transitionToRoom(door.targetRoom);
                const target = this.dungeon.rooms.get(door.targetRoom);
                if (target) {
                    this.systems.state.player.x = door.side === 'right' ? 60 : target.width - 60;
                }
                return;
            }
        }

        // NPCs — open dialogue (before enemies so friendly NPCs take priority)
        for (const npc of (room.npcs || [])) {
            if (Math.abs(px - npc.x) < 50) {
                this.tryTalkToNPC(npc);
                return;
            }
        }

        // Enemies — start combat
        for (const enemy of room.enemies) {
            if (enemy.alive && Math.abs(px - enemy.x) < 50) {
                this.combat.startCombat(enemy);
                return;
            }
        }

        // Items — pick up into inventory
        for (const item of room.items) {
            if (!item.collected && Math.abs(px - item.x) < 30) {
                item.collected = true;
                this.audio.play('item_pickup');
                if (item.type === 'gold') {
                    this.systems.state.gold += item.value;
                    this.systems.state.player.xp = (this.systems.state.player.xp || 0) + Math.floor(item.value / 2);
                    this.checkSkillUnlocks();
                } else {
                    this.addToInventory(item.type, item.value);
                }
            }
        }
    }

    // ── NPC Dialogue System ─────────────────────────────────────
    // Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: NPC talk + REST API fetch with offline fallback

    tryTalkToNPC(npc) {
        this.audio.play('npc_talk');
        this.dialogue.active = true;
        this.dialogue.npcName = npc.name;
        this.dialogue.npcIcon = npc.icon;
        this.dialogue.npcKey = npc.key;
        this.dialogue.tier = npc.tier;
        this.dialogue.topics = npc.topics || ['help', 'lore'];
        this.dialogue.topicIndex = 0;
        this.dialogue.text = `${npc.name} turns to you...`;
        this.dialogue.source = '';

        // Mark NPC as talked to (for quest tracking)
        npc.talked = true;

        // Fetch initial greeting
        this.fetchNPCDialogue(npc.key, 'help');
    }

    async fetchNPCDialogue(npcKey, topic) {
        this.dialogue.loading = true;
        this.dialogue.text = '...';

        const p = this.systems.state.player;
        const body = {
            npc_name: npcKey,
            context: topic,
            player_state: {
                xp: p.xp || 0,
                hp: p.stats.hp,
                floor: this.dungeon.currentRoomId || 'room_0',
                skills_unlocked: Object.keys(p.skills || {}).length
            }
        };

        try {
            // Try SLATE dashboard API (Ollama-backed)
            const resp = await fetch('http://127.0.0.1:8080/api/forge/dialogue', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
                signal: AbortSignal.timeout(8000)
            });
            if (resp.ok) {
                const data = await resp.json();
                this.dialogue.text = data.dialogue || 'I have nothing to say.';
                this.dialogue.source = data.source || 'ollama';
                this.dialogue.loading = false;
                return;
            }
        } catch (_) { /* Fall through to offline fallback */ }

        // Offline fallback — load pre-baked content
        try {
            if (!this._forgeContentCache) {
                const resp = await fetch('data/forge-content.json');
                if (resp.ok) this._forgeContentCache = await resp.json();
            }
            if (this._forgeContentCache) {
                const npcData = this._forgeContentCache.npcs?.[npcKey];
                if (npcData) {
                    const lines = npcData.dialogue?.[topic];
                    if (lines && lines.length) {
                        this.dialogue.text = lines[Math.floor(Math.random() * lines.length)];
                    } else if (npcData.greetings?.length) {
                        this.dialogue.text = npcData.greetings[Math.floor(Math.random() * npcData.greetings.length)];
                    }
                    this.dialogue.source = 'fallback';
                    this.dialogue.loading = false;
                    return;
                }
            }
        } catch (_) { /* Final static fallback */ }

        // Ultimate static fallback
        const fallbacks = [
            'The ancient one regards you silently.',
            'A cryptic gesture. Perhaps you are not ready.',
            'Come closer, traveler. Or perhaps not.',
            'The forge burns eternal. As do I.'
        ];
        this.dialogue.text = fallbacks[Math.floor(Math.random() * fallbacks.length)];
        this.dialogue.source = 'static';
        this.dialogue.loading = false;
    }

    closeDialogue() {
        this.dialogue.active = false;
        this.dialogue.text = '';
        this.dialogue.npcKey = '';
        this.dialogue.loading = false;
    }

    // ── Chapter Progression ─────────────────────────────────────
    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Boss defeat → branch screen → next chapter

    onBossDefeated() {
        this.audio.play('boss_roar');
        const chapterData = this.dungeon.getChapterData();
        if (!chapterData) return;

        if (chapterData.branch) {
            // Show branching choice screen
            this.branchOptions = chapterData.branch;
            this.chapterScreen = 'branch';
        } else {
            // Final chapter — victory
            this.onVictory();
        }
    }

    advanceChapter() {
        this.chapter++;
        this.branchOptions = null;
        this.chapterScreen = null;

        if (this.chapter > 5) {
            this.onVictory();
            return;
        }

        // Generate next chapter dungeon
        this.dungeon.generate(this.chapter);
        this.systems.state.player.x = 60;

        // Show chapter intro
        this.chapterScreen = 'intro';
        this.audio.setChapter(this.chapter);
        this.audio.play('chapter_transition');
        this.lighting.setChapter(this.chapter);
    }

    // ── Inventory ──────────────────────────────────────────────
    addToInventory(type, value) {
        const inv = this.systems.state.inventory;
        const existing = inv.find(i => i.type === type);
        if (existing) {
            existing.count++;
        } else {
            inv.push({ type, name: this._itemName(type), value, count: 1 });
        }
    }

    useInventoryItem(index) {
        const inv = this.systems.state.inventory;
        if (index < 0 || index >= inv.length) return;
        const item = inv[index];
        const p = this.systems.state.player;

        if (item.type === 'potion') {
            this.audio.play('potion_use');
            const healed = Math.min(item.value, p.stats.maxHp - p.stats.hp);
            p.stats.hp += healed;
            if (this.combat.active) this.combat.log(`💚 Used potion: +${healed} HP`);
        }

        item.count--;
        if (item.count <= 0) inv.splice(index, 1);
    }

    _itemName(type) {
        const names = { potion: 'Health Potion', key: 'Dungeon Key', bomb: 'Bomb' };
        return names[type] || type;
    }

    // ── Save / Load (localStorage) ─────────────────────────────
    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Add FNV-1a checksum to save data, validate on load
    saveGame() {
        const p = this.systems.state.player;
        const save = {
            version: 3,
            timestamp: Date.now(),
            chapter: this.chapter,
            player: {
                xp: p.xp,
                hp: p.stats.hp,
                maxHp: p.stats.maxHp,
                skills: { ...p.skills },
                x: p.x,
                y: p.y
            },
            inventory: this.systems.state.inventory.map(i => ({ ...i })),
            gold: this.systems.state.gold,
            dungeon: {
                currentRoomId: this.dungeon.currentRoomId,
                roomsCleared: this.dungeon.roomsCleared,
                visitedRooms: Array.from(this.dungeon.rooms.entries())
                    .filter(([, r]) => r.visited)
                    .map(([id]) => id)
            }
        };
        // Add integrity checksum
        save.checksum = ProjectPhoenixSystems.computeChecksum(save);
        localStorage.setItem('project_phoenix_save', JSON.stringify(save));
        this.audio.play('save_game');
        console.log('Game saved (chapter ' + this.chapter + ', checksum: ' + save.checksum + ')');
    }

    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Validate checksum on load, reject tampered saves
    loadGame() {
        const raw = localStorage.getItem('project_phoenix_save');
        if (!raw) return false;
        try {
            const save = JSON.parse(raw);

            // Version gate: accept v1, v2, v3
            if (![1, 2, 3].includes(save.version)) return false;

            // Checksum validation for v3+ saves
            if (save.version >= 3 && !ProjectPhoenixSystems.validateChecksum(save)) {
                console.warn('Save checksum mismatch — possible tampering. Save rejected.');
                localStorage.removeItem('project_phoenix_save');
                return false;
            }

            // Restore player state
            this.systems.startGame();
            const p = this.systems.state.player;
            p.xp = save.player.xp;
            p.stats.hp = save.player.hp;
            p.stats.maxHp = save.player.maxHp;
            p.skills = save.player.skills;
            p.x = save.player.x;
            p.y = save.player.y;

            // Restore inventory
            this.systems.state.inventory = save.inventory || [];
            this.systems.state.gold = save.gold || 0;

            // Restore chapter + dungeon
            this.chapter = save.chapter || 1;
            this.dungeon.generate(this.chapter);
            if (this.dungeon.rooms.has(save.dungeon.currentRoomId)) {
                this.dungeon.currentRoomId = save.dungeon.currentRoomId;
            }
            for (const id of (save.dungeon.visitedRooms || [])) {
                const room = this.dungeon.rooms.get(id);
                if (room) room.visited = true;
            }

            this.screen = 'playing';
            this.chapterScreen = null;
            console.log('Game loaded (chapter ' + this.chapter + ')');
            return true;
        } catch (e) {
            console.warn('Failed to load save:', e);
            return false;
        }
    }

    hasSaveGame() {
        return !!localStorage.getItem('project_phoenix_save');
    }

    // ── State Transitions ───────────────────────────────────────
    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Enhanced death with AI epitaph, death stats capture
    onDeath() {
        this.audio.play('death');
        this.audio._stopAmbient();
        // Capture death stats before transition
        const p = this.systems.state.player;
        this.deathStats = {
            chapter: this.chapter,
            xp: p.xp || 0,
            deathCount: this.systems.getDeathCount()
        };

        // Fetch AI epitaph (async — will update when ready)
        this.deathEpitaph = 'The Forge claims another...';
        this.systems.fetchEpitaph(this.chapter, p.xp || 0, this.deathStats.deathCount)
            .then(epitaph => { this.deathEpitaph = epitaph; });

        this.screen = 'dead';
        setTimeout(() => { this.screen = 'permadeath'; }, 3000);
    }

    onVictory()    { this.audio.play('level_up'); this.audio._stopAmbient(); this.screen = 'victory'; }
    showPermadeath() { this.screen = 'permadeath'; }

    // ── Game Loop ───────────────────────────────────────────────
    loop(timestamp) {
        const dt = Math.min((timestamp - this.lastTime) / 1000, 0.1);
        this.lastTime = timestamp;

        // Update subsystems
        if (this.screen === 'playing') {
            this.systems.update(dt);
            this.dungeon.update(dt);

            // Audio feedback for combat damage flashes
            if (this.combat.active) {
                if (this.combat.damageFlash > 0.9) this.audio.play('hit_enemy');
                if (this.combat.playerDamageFlash > 0.9) this.audio.play('take_damage');
            }

            // After combat victory, check for skill unlocks + boss defeat
            if (this.combat.active && this.combat.turnPhase === 'victory') {
                this.combat.victoryTimer -= dt;
                if (this.combat.victoryTimer <= 0) {
                    // Check if defeated enemy was the chapter boss
                    const wasBoss = this.combat.currentEnemy &&
                        this.dungeon.getCurrentRoom()?.type === 'boss';
                    this.combat.finalizeCombat();
                    const newSkills = this.checkSkillUnlocks();
                    if (newSkills.length > 0) {
                        this.audio.play('skill_unlock');
                        console.log('Skills unlocked:', newSkills.map(k => SKILL_TREE[k].label));
                    }
                    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Trigger chapter progression on boss defeat
                    if (wasBoss) {
                        this.onBossDefeated();
                    }
                }
            }
        }

        // Render base (grid, player, hazards, particles, effects)
        this.renderer.render(this.systems.state);

        // Render game-world layers
        if (this.screen === 'playing') {
            const room = this.dungeon.getCurrentRoom();
            if (room) this.renderer.drawRoom(room, this.systems.state);

            this.renderer.drawHUD(this.systems.state.player, this.chapter, this.dungeon.getChapterData());

            // Dungeon map (minimap + full overlay)
            this.map.render(this.renderer.width, this.renderer.height);

            if (this.combat.active) this.renderer.drawCombatOverlay(this.combat);
            if (this.dungeon.transitioning) this.renderer.drawTransition(this.dungeon.transitionAlpha);
            if (this.inventoryOpen) this.renderer.drawInventory(this.systems.state.inventory, this.systems.state.gold);
            // NPC dialogue overlay
            if (this.dialogue.active) this.renderer.drawDialogueOverlay(this.dialogue);

            // Chapter intro / branching overlay
            // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Render chapter intro and branch choice screens
            if (this.chapterScreen === 'intro') {
                const chData = this.dungeon.getChapterData();
                if (chData) this.renderer.drawChapterIntro(this.chapter, chData);
            }
            if (this.chapterScreen === 'branch' && this.branchOptions) {
                this.renderer.drawBranchChoice(this.branchOptions);
            }

            // Touch controls overlay (mobile only)
            // Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Render virtual D-pad and action buttons on touch devices
            if (this.isTouchDevice) {
                this.drawTouchControls();
            }
        }

        // Overlay screens
        if (this.screen === 'title')      this.drawTitle();
        if (this.screen === 'permadeath') this.drawPermadeath();
        if (this.screen === 'victory')    this.drawVictory();

        requestAnimationFrame((t) => this.loop(t));
    }

    // ── Screen Overlays ─────────────────────────────────────────
    drawTitle() {
        const ctx = this.renderer.ctx;
        const w = this.renderer.width, h = this.renderer.height;
        ctx.fillStyle = 'rgba(13,27,42,0.9)';
        ctx.fillRect(0, 0, w, h);
        ctx.textAlign = 'center';

        ctx.fillStyle = '#E0FBFC'; ctx.font = '36px monospace';
        ctx.fillText('THE FORGE OF SLATE', w / 2, h / 2 - 60);

        ctx.fillStyle = '#98C1D9'; ctx.font = '16px monospace';
        ctx.fillText('An AI-driven dungeon scroller', w / 2, h / 2 - 20);

        ctx.fillStyle = '#FFD700'; ctx.font = '18px monospace';
        ctx.fillText('Press SPACE to begin', w / 2, h / 2 + 40);

        if (this.hasSaveGame()) {
            ctx.fillStyle = this.renderer.col.potion;
            ctx.fillText('Press C to continue saved game', w / 2, h / 2 + 65);
        }

        ctx.fillStyle = '#98C1D9'; ctx.font = '12px monospace';
        ctx.fillText('WASD: Move | E: Interact | A: Attack | F: Flee | I: Items | M: Map | P: Potion', w / 2, h / 2 + 80);

        ctx.textAlign = 'left';
    }

    // Modified: 2026-02-12T06:30:00Z | Author: COPILOT | Change: Enhanced permadeath screen with AI epitaph, death stats, reboot hint
    drawPermadeath() {
        const ctx = this.renderer.ctx;
        const w = this.renderer.width, h = this.renderer.height;

        // Full backdrop
        ctx.fillStyle = 'rgba(13,10,10,0.95)';
        ctx.fillRect(0, 0, w, h);

        ctx.textAlign = 'center';

        // Header
        ctx.fillStyle = '#FF4B4B'; ctx.font = 'bold 30px monospace';
        ctx.fillText('SUBJECT TERMINATED', w / 2, h / 2 - 80);

        // Death stats
        if (this.deathStats) {
            ctx.fillStyle = '#98C1D9'; ctx.font = '14px monospace';
            ctx.fillText(`Chapter ${this.deathStats.chapter} | XP: ${this.deathStats.xp} | Deaths: ${this.deathStats.deathCount}`, w / 2, h / 2 - 50);
        }

        // Separator
        ctx.strokeStyle = '#FF4B4B';
        ctx.beginPath();
        ctx.moveTo(w / 2 - 120, h / 2 - 35);
        ctx.lineTo(w / 2 + 120, h / 2 - 35);
        ctx.stroke();

        // AI Epitaph (word-wrapped)
        if (this.deathEpitaph) {
            ctx.fillStyle = '#E0FBFC'; ctx.font = 'italic 15px monospace';
            const words = this.deathEpitaph.split(' ');
            let line = '';
            let y = h / 2 - 10;
            for (const word of words) {
                const test = line + (line ? ' ' : '') + word;
                if (ctx.measureText(test).width > w - 120) {
                    ctx.fillText(line, w / 2, y);
                    line = word;
                    y += 22;
                } else {
                    line = test;
                }
            }
            if (line) ctx.fillText(line, w / 2, y);
        }

        // Permadeath notice
        ctx.fillStyle = '#FF4B4B'; ctx.font = '12px monospace';
        ctx.fillText('Save data destroyed. Permadeath enforced.', w / 2, h / 2 + 50);

        // Reboot hint (pulsing)
        const pulse = 0.5 + 0.5 * Math.sin(Date.now() / 400);
        ctx.fillStyle = `rgba(152,193,217,${pulse})`;
        ctx.font = '14px monospace';
        ctx.fillText('Press R to reboot the Forge', w / 2, h / 2 + 80);

        ctx.textAlign = 'left';
    }

    // Modified: 2026-02-12T00:20:00Z | Author: COPILOT | Change: Update victory text for Aetherwyrm final boss
    drawVictory() {
        const ctx = this.renderer.ctx;
        const w = this.renderer.width, h = this.renderer.height;
        ctx.fillStyle = 'rgba(13,27,42,0.9)';
        ctx.fillRect(0, 0, w, h);
        ctx.textAlign = 'center';

        ctx.fillStyle = '#FFD700'; ctx.font = '30px monospace';
        ctx.fillText('THE FORGE IS YOURS', w / 2, h / 2 - 40);

        ctx.fillStyle = '#E0FBFC'; ctx.font = '16px monospace';
        ctx.fillText('The Aetherwyrm has been vanquished.', w / 2, h / 2);
        ctx.fillText('The Forge of SLATE burns eternal.', w / 2, h / 2 + 24);

        const p = this.systems.state.player;
        ctx.fillStyle = this.renderer.col.gold; ctx.font = '14px monospace';
        ctx.fillText(`Final XP: ${p.xp || 0} | Skills: ${Object.keys(p.skills || {}).length} | Chapter: ${this.chapter}/5`, w / 2, h / 2 + 60);

        ctx.textAlign = 'left';
    }
}

// ── Boot ────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
    window.game = new ProjectPhoenixGame();
});
