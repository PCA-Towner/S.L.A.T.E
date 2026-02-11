// ── ProjectPhoenixAudio ─────────────────────────────────────────────
// Modified: 2026-02-12T07:30:00Z | Author: COPILOT | Change: Procedural Web Audio API sound system — zero dependencies
// Architecture: slate-coder provided skeleton, COPILOT refined oscillator lifecycle + synthesis

class ProjectPhoenixAudio {

    constructor() {
        this.ctx = null;
        this.master = null;
        this.chapter = 1;
        this.volume = 0.3;
        this.muted = false;
        this.ambientNode = null;
        this.ambientGain = null;
        this.initialized = false;
    }

    // Must call from user gesture (click/touch) to satisfy autoplay policy
    init() {
        if (this.initialized) return;
        try {
            this.ctx = new (window.AudioContext || window.webkitAudioContext)();
            this.master = this.ctx.createGain();
            this.master.gain.value = this.volume;
            this.master.connect(this.ctx.destination);
            this.initialized = true;
        } catch (e) {
            console.warn('Audio unavailable:', e.message);
        }
    }

    // Resume suspended context (mobile requires user gesture)
    resume() {
        if (this.ctx && this.ctx.state === 'suspended') {
            this.ctx.resume();
        }
    }

    // ── Sound Definitions ────────────────────────────────────────
    // Each sound creates short-lived oscillator nodes (Web Audio best practice)

    play(name) {
        if (!this.initialized || this.muted) return;
        this.resume();
        const fn = this._sounds[name];
        if (fn) fn.call(this);
    }

    get _sounds() {
        return {
            footstep:           () => this._tone('square',   120, 0.04, 0.08),
            jump:               () => this._sweep('square',  200, 500, 0.12, 0.15),
            attack_swing:       () => this._sweep('sawtooth', 300, 150, 0.10, 0.12),
            hit_enemy:          () => { this._tone('triangle', 180, 0.10, 0.06); this._noise(0.08, 0.10); },
            take_damage:        () => { this._tone('sawtooth', 100, 0.12, 0.08); this._noise(0.12, 0.15); },
            door_open:          () => this._sweep('sine',     150, 400, 0.15, 0.25),
            item_pickup:        () => { this._tone('sine', 600, 0.08, 0.06); this._tone('sine', 900, 0.08, 0.06, 0.07); },
            potion_drink:       () => this._sweep('sine',     300, 600, 0.10, 0.3),
            level_up:           () => { this._tone('sine', 400, 0.10, 0.08); this._tone('sine', 600, 0.10, 0.08, 0.1); this._tone('sine', 800, 0.12, 0.08, 0.2); },
            boss_roar:          () => { this._sweep('sawtooth', 80, 40, 0.20, 0.5); this._noise(0.15, 0.5); },
            death:              () => { this._sweep('sawtooth', 300, 50, 0.15, 0.6); this._noise(0.10, 0.4); },
            menu_select:        () => this._tone('sine',     500, 0.06, 0.05),
            chapter_transition: () => { this._sweep('sine', 200, 800, 0.10, 0.4); this._tone('triangle', 400, 0.08, 0.06, 0.3); },
            npc_talk:           () => this._tone('sine',     450 + Math.random() * 200, 0.04, 0.04),
            skill_unlock:       () => { this._tone('sine', 500, 0.08, 0.06); this._tone('sine', 750, 0.08, 0.06, 0.08); this._tone('sine', 1000, 0.10, 0.06, 0.16); },
            potion_use:         () => this._sweep('triangle', 400, 800, 0.08, 0.2),
            save_game:          () => { this._tone('sine', 600, 0.05, 0.04); this._tone('sine', 800, 0.05, 0.04, 0.06); },
        };
    }

    // ── Synthesis Primitives ─────────────────────────────────────

    _tone(wave, freq, vol, dur, delay = 0) {
        const t = this.ctx.currentTime + delay;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = wave;
        osc.frequency.setValueAtTime(freq, t);
        gain.gain.setValueAtTime(0, t);
        gain.gain.linearRampToValueAtTime(vol, t + 0.005);
        gain.gain.linearRampToValueAtTime(0, t + dur);
        osc.connect(gain);
        gain.connect(this.master);
        osc.start(t);
        osc.stop(t + dur + 0.01);
    }

    _sweep(wave, freqStart, freqEnd, vol, dur, delay = 0) {
        const t = this.ctx.currentTime + delay;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = wave;
        osc.frequency.setValueAtTime(freqStart, t);
        osc.frequency.linearRampToValueAtTime(freqEnd, t + dur);
        gain.gain.setValueAtTime(0, t);
        gain.gain.linearRampToValueAtTime(vol, t + 0.005);
        gain.gain.linearRampToValueAtTime(0, t + dur);
        osc.connect(gain);
        gain.connect(this.master);
        osc.start(t);
        osc.stop(t + dur + 0.01);
    }

    _noise(vol, dur, delay = 0) {
        const t = this.ctx.currentTime + delay;
        const bufSize = this.ctx.sampleRate * dur;
        const buf = this.ctx.createBuffer(1, bufSize, this.ctx.sampleRate);
        const data = buf.getChannelData(0);
        for (let i = 0; i < bufSize; i++) {
            data[i] = (Math.random() * 2 - 1) * 0.5;
        }
        const src = this.ctx.createBufferSource();
        const gain = this.ctx.createGain();
        src.buffer = buf;
        gain.gain.setValueAtTime(0, t);
        gain.gain.linearRampToValueAtTime(vol, t + 0.005);
        gain.gain.linearRampToValueAtTime(0, t + dur);
        src.connect(gain);
        gain.connect(this.master);
        src.start(t);
    }

    // ── Ambient Background ───────────────────────────────────────
    // Low drone that shifts per chapter — gives each area a distinct sonic feel

    setChapter(num) {
        this.chapter = num;
        if (!this.initialized) return;
        this._startAmbient();
    }

    _startAmbient() {
        this._stopAmbient();

        // Chapter-specific drone frequencies (Hz)
        const drones = {
            1: [55, 82],     // The Crucible — deep, grounding
            2: [65, 98],     // Chemical Depths — slightly unsettling
            3: [73, 110],    // Clockwork Halls — mechanical hum
            4: [82, 123],    // Dragon's Forge — rising tension
            5: [49, 73],     // Aetherwyrm's Lair — ominous low
        };
        const [f1, f2] = drones[this.chapter] || drones[1];

        this.ambientGain = this.ctx.createGain();
        this.ambientGain.gain.value = 0;
        this.ambientGain.connect(this.master);

        // Two detuned oscillators for rich drone
        const osc1 = this.ctx.createOscillator();
        const osc2 = this.ctx.createOscillator();
        osc1.type = 'sine';
        osc2.type = 'sine';
        osc1.frequency.value = f1;
        osc2.frequency.value = f2;

        // Low-pass filter for warmth
        const filter = this.ctx.createBiquadFilter();
        filter.type = 'lowpass';
        filter.frequency.value = 200;

        osc1.connect(filter);
        osc2.connect(filter);
        filter.connect(this.ambientGain);

        osc1.start();
        osc2.start();

        // Fade in over 2 seconds
        this.ambientGain.gain.linearRampToValueAtTime(0.04, this.ctx.currentTime + 2);

        this.ambientNode = { osc1, osc2, filter };
    }

    _stopAmbient() {
        if (this.ambientNode) {
            try {
                this.ambientNode.osc1.stop();
                this.ambientNode.osc2.stop();
            } catch (e) { /* already stopped */ }
            this.ambientNode = null;
        }
        if (this.ambientGain) {
            this.ambientGain.disconnect();
            this.ambientGain = null;
        }
    }

    // ── Volume Control ───────────────────────────────────────────

    setVolume(v) {
        this.volume = Math.max(0, Math.min(1, v));
        if (this.master) {
            this.master.gain.setValueAtTime(this.volume, this.ctx.currentTime);
        }
    }

    toggleMute() {
        this.muted = !this.muted;
        if (this.master) {
            this.master.gain.setValueAtTime(this.muted ? 0 : this.volume, this.ctx.currentTime);
        }
        return this.muted;
    }
}
