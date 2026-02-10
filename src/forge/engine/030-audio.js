/**
 * FORGE Audio — Procedural 8-bit sound effects and music
 * Uses Web Audio API — no external audio files needed
 * All sounds generated programmatically for CSP compliance
 */

FORGE.Audio = (function() {
    'use strict';

    function Audio() {
        this.ctx = null;
        this.masterGain = null;
        this.musicGain = null;
        this.sfxGain = null;
        this.enabled = true;
        this._musicOsc = null;
        this._musicInterval = null;
    }

    Audio.prototype.init = function() {
        try {
            var AudioCtx = window.AudioContext || window.webkitAudioContext;
            this.ctx = new AudioCtx();
            this.masterGain = this.ctx.createGain();
            this.masterGain.gain.value = 0.3;
            this.masterGain.connect(this.ctx.destination);

            this.sfxGain = this.ctx.createGain();
            this.sfxGain.gain.value = 0.5;
            this.sfxGain.connect(this.masterGain);

            this.musicGain = this.ctx.createGain();
            this.musicGain.gain.value = 0.15;
            this.musicGain.connect(this.masterGain);
        } catch (e) {
            this.enabled = false;
        }
    };

    /**
     * Resume audio context (required after user interaction).
     */
    Audio.prototype.resume = function() {
        if (this.ctx && this.ctx.state === 'suspended') {
            this.ctx.resume();
        }
    };

    /**
     * Play a sound effect.
     * @param {'hit'|'heal'|'door'|'death'|'levelup'|'coin'|'menu'|'miss'|'critical'|'spell'} type
     */
    Audio.prototype.playSfx = function(type) {
        if (!this.enabled || !this.ctx) return;
        this.resume();

        var now = this.ctx.currentTime;
        var osc = this.ctx.createOscillator();
        var gain = this.ctx.createGain();
        osc.connect(gain);
        gain.connect(this.sfxGain);

        switch (type) {
            case 'hit':
                osc.type = 'square';
                osc.frequency.setValueAtTime(200, now);
                osc.frequency.exponentialRampToValueAtTime(80, now + 0.15);
                gain.gain.setValueAtTime(0.4, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.2);
                osc.start(now);
                osc.stop(now + 0.2);
                break;

            case 'heal':
                osc.type = 'sine';
                osc.frequency.setValueAtTime(400, now);
                osc.frequency.linearRampToValueAtTime(800, now + 0.3);
                gain.gain.setValueAtTime(0.3, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.4);
                osc.start(now);
                osc.stop(now + 0.4);
                break;

            case 'door':
                osc.type = 'triangle';
                osc.frequency.setValueAtTime(150, now);
                osc.frequency.linearRampToValueAtTime(300, now + 0.1);
                osc.frequency.linearRampToValueAtTime(150, now + 0.2);
                gain.gain.setValueAtTime(0.3, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.3);
                osc.start(now);
                osc.stop(now + 0.3);
                break;

            case 'death':
                osc.type = 'sawtooth';
                osc.frequency.setValueAtTime(440, now);
                osc.frequency.exponentialRampToValueAtTime(30, now + 1.5);
                gain.gain.setValueAtTime(0.4, now);
                gain.gain.linearRampToValueAtTime(0, now + 1.5);
                osc.start(now);
                osc.stop(now + 1.5);
                break;

            case 'levelup':
                osc.type = 'square';
                osc.frequency.setValueAtTime(523, now);      // C5
                osc.frequency.setValueAtTime(659, now + 0.1); // E5
                osc.frequency.setValueAtTime(784, now + 0.2); // G5
                osc.frequency.setValueAtTime(1047, now + 0.3); // C6
                gain.gain.setValueAtTime(0.3, now);
                gain.gain.setValueAtTime(0.3, now + 0.35);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.6);
                osc.start(now);
                osc.stop(now + 0.6);
                break;

            case 'coin':
                osc.type = 'square';
                osc.frequency.setValueAtTime(988, now);
                osc.frequency.setValueAtTime(1319, now + 0.05);
                gain.gain.setValueAtTime(0.2, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
                osc.start(now);
                osc.stop(now + 0.15);
                break;

            case 'menu':
                osc.type = 'sine';
                osc.frequency.setValueAtTime(600, now);
                gain.gain.setValueAtTime(0.15, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.08);
                osc.start(now);
                osc.stop(now + 0.08);
                break;

            case 'miss':
                osc.type = 'triangle';
                osc.frequency.setValueAtTime(300, now);
                osc.frequency.exponentialRampToValueAtTime(100, now + 0.1);
                gain.gain.setValueAtTime(0.15, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
                osc.start(now);
                osc.stop(now + 0.15);
                break;

            case 'critical':
                osc.type = 'square';
                osc.frequency.setValueAtTime(150, now);
                osc.frequency.exponentialRampToValueAtTime(50, now + 0.3);
                gain.gain.setValueAtTime(0.5, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.4);
                osc.start(now);
                osc.stop(now + 0.4);
                // Second hit
                var osc2 = this.ctx.createOscillator();
                var gain2 = this.ctx.createGain();
                osc2.connect(gain2);
                gain2.connect(this.sfxGain);
                osc2.type = 'sawtooth';
                osc2.frequency.setValueAtTime(100, now + 0.05);
                osc2.frequency.exponentialRampToValueAtTime(40, now + 0.35);
                gain2.gain.setValueAtTime(0.3, now + 0.05);
                gain2.gain.exponentialRampToValueAtTime(0.001, now + 0.4);
                osc2.start(now + 0.05);
                osc2.stop(now + 0.4);
                break;

            case 'spell':
                osc.type = 'sine';
                osc.frequency.setValueAtTime(200, now);
                osc.frequency.exponentialRampToValueAtTime(1200, now + 0.2);
                osc.frequency.exponentialRampToValueAtTime(400, now + 0.5);
                gain.gain.setValueAtTime(0.3, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.5);
                osc.start(now);
                osc.stop(now + 0.5);
                break;
        }
    };

    /**
     * Start ambient music loop (procedural dungeon ambience).
     * @param {'dungeon'|'combat'|'boss'|'rest'|'menu'} track
     */
    Audio.prototype.playMusic = function(track) {
        if (!this.enabled || !this.ctx) return;
        this.stopMusic();
        this.resume();

        var self = this;
        var notes;

        switch (track) {
            case 'dungeon':
                // Eerie minor pentatonic loop
                notes = [110, 131, 147, 165, 196, 165, 147, 131]; // A minor pentatonic low
                break;
            case 'combat':
                notes = [220, 262, 294, 330, 294, 262, 220, 196];
                break;
            case 'boss':
                notes = [82, 98, 110, 98, 82, 73, 82, 98];
                break;
            case 'rest':
                notes = [262, 294, 330, 392, 330, 294, 262, 247];
                break;
            case 'menu':
                notes = [196, 220, 247, 262, 294, 262, 247, 220];
                break;
            default:
                notes = [110, 131, 147, 165, 196, 165, 147, 131];
        }

        var idx = 0;
        this._musicInterval = setInterval(function() {
            if (!self.ctx || !self.enabled) { self.stopMusic(); return; }
            var now = self.ctx.currentTime;
            var osc = self.ctx.createOscillator();
            var gain = self.ctx.createGain();
            osc.connect(gain);
            gain.connect(self.musicGain);
            osc.type = 'triangle';
            osc.frequency.setValueAtTime(notes[idx % notes.length], now);
            gain.gain.setValueAtTime(0.2, now);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 0.4);
            osc.start(now);
            osc.stop(now + 0.45);
            idx++;
        }, 500);
    };

    Audio.prototype.stopMusic = function() {
        if (this._musicInterval) {
            clearInterval(this._musicInterval);
            this._musicInterval = null;
        }
    };

    Audio.prototype.setVolume = function(level) {
        if (this.masterGain) {
            this.masterGain.gain.value = Math.max(0, Math.min(1, level));
        }
    };

    return Audio;
})();
