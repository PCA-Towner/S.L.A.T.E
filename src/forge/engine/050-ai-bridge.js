/**
 * FORGE AI Bridge — REST client to SLATE AI backend with offline fallback
 * Connected mode: real-time Ollama inference via dashboard API
 * Offline mode: pre-baked content from forge-content.json
 */

FORGE.AIBridge = (function() {
    'use strict';

    function AIBridge() {
        this.baseUrl = FORGE.AI_ENDPOINT;
        this.connected = false;
        this.offlineContent = null;
        this._requestQueue = [];
        this._processing = false;
    }

    /**
     * Initialize: check connection and load offline content.
     * @returns {Promise<boolean>} Whether connected to SLATE
     */
    AIBridge.prototype.init = function() {
        var self = this;

        // Load offline content first (always available as fallback)
        var offlinePromise = this._loadOfflineContent();

        // Check SLATE connection
        var connectionPromise = this.checkConnection();

        return Promise.all([offlinePromise, connectionPromise]).then(function(results) {
            self.connected = results[1];
            FORGE.CONNECTED = self.connected;
            self._updateStatusUI();
            return self.connected;
        });
    };

    /**
     * Check if SLATE dashboard is reachable.
     */
    AIBridge.prototype.checkConnection = function() {
        var self = this;
        return fetch(this.baseUrl + '/health', {
            method: 'GET',
            signal: AbortSignal.timeout ? AbortSignal.timeout(2000) : undefined,
        })
        .then(function(res) {
            self.connected = res.ok;
            FORGE.CONNECTED = self.connected;
            self._updateStatusUI();
            return self.connected;
        })
        .catch(function() {
            self.connected = false;
            FORGE.CONNECTED = false;
            self._updateStatusUI();
            return false;
        });
    };

    /**
     * Load pre-baked content from static JSON.
     */
    AIBridge.prototype._loadOfflineContent = function() {
        var self = this;
        return fetch(FORGE.OFFLINE_CONTENT_PATH)
            .then(function(res) { return res.json(); })
            .then(function(data) {
                self.offlineContent = data;
                FORGE.OFFLINE_CONTENT = data;
            })
            .catch(function() {
                self.offlineContent = {};
                FORGE.OFFLINE_CONTENT = {};
            });
    };

    /**
     * Update the AI status indicator in the DOM.
     */
    AIBridge.prototype._updateStatusUI = function() {
        var jewel = document.getElementById('ai-jewel');
        var label = document.getElementById('ai-label');
        if (jewel) {
            jewel.className = 'ai-jewel ' + (this.connected ? 'connected' : 'offline');
        }
        if (label) {
            label.textContent = this.connected ? 'AI Connected' : 'Offline';
        }
    };

    /**
     * Make an AI request with automatic fallback.
     * @param {string} endpoint - API path (e.g. '/api/forge/dialogue')
     * @param {object} body - Request payload
     * @param {string} fallbackKey - Key into offlineContent for fallback
     * @returns {Promise<string>} Generated text
     */
    AIBridge.prototype._request = function(endpoint, body, fallbackKey) {
        var self = this;

        // If not connected, use fallback immediately
        if (!this.connected) {
            return Promise.resolve(this._getFallback(fallbackKey, body));
        }

        return fetch(this.baseUrl + endpoint, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
            signal: AbortSignal.timeout ? AbortSignal.timeout(FORGE.AI_TIMEOUT_MS) : undefined,
        })
        .then(function(res) {
            if (!res.ok) throw new Error('AI request failed');
            return res.json();
        })
        .then(function(data) {
            return data.text || self._getFallback(fallbackKey, body);
        })
        .catch(function() {
            return self._getFallback(fallbackKey, body);
        });
    };

    /**
     * Get fallback content from pre-baked data.
     */
    AIBridge.prototype._getFallback = function(key, context) {
        if (!this.offlineContent) return '...';

        var parts = key.split('/');
        var section = this.offlineContent[parts[0]];
        if (!section) return '...';

        if (parts.length > 1 && section[parts[1]]) {
            var entries = section[parts[1]];
            if (Array.isArray(entries)) {
                return entries[Math.floor(Math.random() * entries.length)] || '...';
            }
            return entries;
        }

        // If section is an array, pick random
        if (Array.isArray(section)) {
            return section[Math.floor(Math.random() * section.length)] || '...';
        }

        return '...';
    };

    // ─── Public API ─────────────────────────────────────────────────────

    /**
     * Request NPC dialogue.
     */
    AIBridge.prototype.requestDialogue = function(npcName, npcRole, context, playerStats) {
        return this._request('/api/forge/dialogue', {
            npc_name: npcName,
            npc_role: npcRole,
            context: context,
            player_stats: playerStats,
        }, 'dialogue/' + npcRole);
    };

    /**
     * Request encounter narration.
     */
    AIBridge.prototype.requestNarration = function(roomData, playerData) {
        return this._request('/api/forge/narration', {
            room: roomData,
            player: playerData,
        }, 'narration');
    };

    /**
     * Request cutscene text.
     */
    AIBridge.prototype.requestCutscene = function(event, context) {
        return this._request('/api/forge/cutscene', {
            event: event,
            context: context,
        }, 'cutscene/' + event);
    };

    /**
     * Request boss dialogue.
     */
    AIBridge.prototype.requestBossDialogue = function(bossId, phase, playerStats) {
        return this._request('/api/forge/boss', {
            boss_id: bossId,
            phase: phase,
            player_stats: playerStats,
        }, 'boss/' + bossId);
    };

    /**
     * Request loot description.
     */
    AIBridge.prototype.requestLootDescription = function(itemName, itemType, rarity) {
        return this._request('/api/forge/loot', {
            item_name: itemName,
            item_type: itemType,
            rarity: rarity,
        }, 'loot/' + rarity);
    };

    /**
     * Request death narrative.
     */
    AIBridge.prototype.requestDeathNarrative = function(cause, stats) {
        return this._request('/api/forge/narration', {
            type: 'death',
            cause: cause,
            stats: stats,
        }, 'death');
    };

    return AIBridge;
})();
