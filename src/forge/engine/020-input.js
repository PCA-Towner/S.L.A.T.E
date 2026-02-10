/**
 * FORGE Input — Keyboard, Touch, and Mouse input handling
 * Supports WASD, arrow keys, and mobile touch D-pad
 */

FORGE.Input = (function() {
    'use strict';

    function Input() {
        this.keys = {};
        this.justPressed = {};
        this._prevKeys = {};
        this._touchState = {};

        this._bindKeyboard();
        this._bindTouch();
    }

    Input.prototype._bindKeyboard = function() {
        var self = this;

        document.addEventListener('keydown', function(e) {
            self.keys[e.code] = true;
            // Prevent scroll on arrow keys and space
            if (['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Space'].indexOf(e.code) !== -1) {
                e.preventDefault();
            }
        });

        document.addEventListener('keyup', function(e) {
            self.keys[e.code] = false;
        });
    };

    Input.prototype._bindTouch = function() {
        var self = this;
        var controls = document.getElementById('forge-touch-controls');
        if (!controls) return;

        // Show touch controls on touch devices
        if ('ontouchstart' in window || navigator.maxTouchPoints > 0) {
            controls.style.display = 'flex';
        }

        var buttons = controls.querySelectorAll('.touch-btn');
        for (var i = 0; i < buttons.length; i++) {
            (function(btn) {
                var key = btn.getAttribute('data-key');

                btn.addEventListener('touchstart', function(e) {
                    e.preventDefault();
                    self._touchState[key] = true;
                }, { passive: false });

                btn.addEventListener('touchend', function(e) {
                    e.preventDefault();
                    self._touchState[key] = false;
                }, { passive: false });

                btn.addEventListener('touchcancel', function() {
                    self._touchState[key] = false;
                });
            })(buttons[i]);
        }
    };

    /**
     * Get current input state. Call once per frame.
     * @returns {{ left: boolean, right: boolean, up: boolean, down: boolean, action: boolean, cancel: boolean, inventory: boolean, skilltree: boolean }}
     */
    Input.prototype.getState = function() {
        return {
            left:   !!(this.keys['ArrowLeft']  || this.keys['KeyA'] || this._touchState['left']),
            right:  !!(this.keys['ArrowRight'] || this.keys['KeyD'] || this._touchState['right']),
            up:     !!(this.keys['ArrowUp']    || this.keys['KeyW'] || this._touchState['up']),
            down:   !!(this.keys['ArrowDown']  || this.keys['KeyS'] || this._touchState['down']),
            action: !!(this.keys['Space']      || this.keys['Enter'] || this.keys['KeyZ'] || this._touchState['action']),
            cancel: !!(this.keys['Escape']     || this.keys['KeyX'] || this._touchState['cancel']),
            inventory: !!(this.keys['KeyI']),
            skilltree: !!(this.keys['KeyT']),
        };
    };

    /**
     * Check if a key was just pressed this frame (rising edge).
     */
    Input.prototype.wasJustPressed = function(key) {
        return !!this.justPressed[key];
    };

    /**
     * Update frame state. Call at start of each frame BEFORE getState().
     */
    Input.prototype.update = function() {
        // Compute just-pressed for all tracked keys
        var allKeys = ['left', 'right', 'up', 'down', 'action', 'cancel', 'inventory', 'skilltree'];
        var current = this.getState();

        for (var i = 0; i < allKeys.length; i++) {
            var k = allKeys[i];
            this.justPressed[k] = current[k] && !this._prevKeys[k];
        }

        this._prevKeys = current;
    };

    return Input;
})();
