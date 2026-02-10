/**
 * FORGE State Machine — Game state management + permadeath saves
 * States: menu, play, combat, dialogue, cutscene, death, inventory, skilltree
 * Saves to localStorage with checksum for tamper detection
 */

FORGE.State = (function() {
    'use strict';

    var VALID_STATES = [
        'loading', 'menu', 'play', 'combat', 'dialogue',
        'cutscene', 'death', 'inventory', 'skilltree', 'gameover'
    ];

    function State() {
        this.current = 'loading';
        this.previous = null;
        this._listeners = {};
        this._transitionLock = false;
    }

    /**
     * Transition to a new state.
     * @param {string} newState - Target state
     * @param {object} [data] - Data passed to state enter handler
     * @returns {boolean} Whether transition succeeded
     */
    State.prototype.transition = function(newState, data) {
        if (this._transitionLock) return false;
        if (VALID_STATES.indexOf(newState) === -1) {
            if (FORGE.DEBUG) console.warn('Invalid state:', newState);
            return false;
        }
        if (newState === this.current) return false;

        this._transitionLock = true;
        this.previous = this.current;
        this.current = newState;

        // Fire exit listeners for old state
        this._fire('exit:' + this.previous, data);
        // Fire enter listeners for new state
        this._fire('enter:' + newState, data);
        // Fire generic transition listener
        this._fire('transition', {
            from: this.previous,
            to: newState,
            data: data
        });

        this._transitionLock = false;
        return true;
    };

    /**
     * Register a state event listener.
     * @param {string} event - 'enter:play', 'exit:combat', 'transition'
     * @param {function} callback
     */
    State.prototype.on = function(event, callback) {
        if (!this._listeners[event]) this._listeners[event] = [];
        this._listeners[event].push(callback);
    };

    State.prototype._fire = function(event, data) {
        var cbs = this._listeners[event];
        if (cbs) {
            for (var i = 0; i < cbs.length; i++) {
                cbs[i](data);
            }
        }
    };

    /**
     * Check if current state matches.
     * @param {string} state
     * @returns {boolean}
     */
    State.prototype.is = function(state) {
        return this.current === state;
    };

    /**
     * Check if player is alive (not in death/gameover state).
     */
    State.prototype.isAlive = function() {
        return this.current !== 'death' && this.current !== 'gameover';
    };

    // ─── Save/Load with Permadeath ──────────────────────────────────────

    /**
     * Save game state to localStorage.
     * @param {object} gameData - Serializable game state
     */
    State.prototype.save = function(gameData) {
        try {
            var json = JSON.stringify(gameData);
            var checksum = FORGE.hash(json);
            localStorage.setItem(FORGE.SAVE_KEY, json);
            localStorage.setItem(FORGE.CHECKSUM_KEY, checksum);
        } catch (e) {
            if (FORGE.DEBUG) console.warn('Save failed:', e);
        }
    };

    /**
     * Load game state from localStorage.
     * @returns {object|null} Game data or null if no save / tampered
     */
    State.prototype.load = function() {
        try {
            var json = localStorage.getItem(FORGE.SAVE_KEY);
            var checksum = localStorage.getItem(FORGE.CHECKSUM_KEY);
            if (!json || !checksum) return null;

            // Tamper check
            if (FORGE.hash(json) !== checksum) {
                if (FORGE.DEBUG) console.warn('Save tampered, wiping');
                this.clearSave();
                return null;
            }

            return JSON.parse(json);
        } catch (e) {
            return null;
        }
    };

    /**
     * Clear save data (permadeath).
     */
    State.prototype.clearSave = function() {
        localStorage.removeItem(FORGE.SAVE_KEY);
        localStorage.removeItem(FORGE.CHECKSUM_KEY);
    };

    /**
     * Check if a save exists.
     */
    State.prototype.hasSave = function() {
        return localStorage.getItem(FORGE.SAVE_KEY) !== null;
    };

    return State;
})();
