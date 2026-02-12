// Modified: 2026-02-11T19:47:00-05:00 | Author: Gemini (Antigravity) | Change: Phaser VoiceSystem — plays cached Google TTS audio synced with dialogue
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 Section 10 | Loads pre-generated .mp3 from assets/voice/
// Falls back to text-only if audio unavailable

import Phaser from 'phaser';

/**
 * Maps voice manifest IDs to audio keys for Phaser SoundManager.
 * Audio files are loaded in BootScene via preload().
 * Playback is triggered by dialogue scenes when text-crawl starts.
 */

// All voice asset keys matching voice_manifest.json IDs
export const VOICE_KEYS = [
    // Onboarding SLATE narrator
    'slate_onboard_p1_0', 'slate_onboard_p1_1', 'slate_onboard_p1_2',
    'slate_onboard_p2_0', 'slate_onboard_p2_1', 'slate_onboard_p2_2',
    'slate_onboard_p3_0', 'slate_onboard_p4_0',
    'slate_onboard_p5_0', 'slate_onboard_p5_1',
    // NPC welcomes + quest completes
    'sage_welcome', 'sage_quest_complete',
    'whisper_welcome', 'whisper_quest_complete',
    'forge_welcome', 'forge_quest_complete',
    'guardian_welcome', 'guardian_quest_complete',
    // System events
    'slate_achievement', 'slate_level_up',
] as const;

export type VoiceKey = typeof VOICE_KEYS[number];

/** Volume stored in localStorage for persistence */
const VOLUME_KEY = 'slate_voice_volume';
const VOICE_PATH = 'assets/voice/';

export class VoiceSystem {
    private scene: Phaser.Scene;
    private currentSound: Phaser.Sound.BaseSound | null = null;
    private _volume: number;
    private _enabled: boolean;

    constructor(scene: Phaser.Scene) {
        this.scene = scene;
        this._volume = this.loadVolume();
        this._enabled = true;
    }

    /** Load all voice assets in preload phase */
    static preloadVoices(scene: Phaser.Scene): void {
        for (const key of VOICE_KEYS) {
            scene.load.audio(key, `${VOICE_PATH}${key}.mp3`);
        }
        // Don't fail if files don't exist — graceful fallback
        scene.load.on('loaderror', (file: Phaser.Loader.File) => {
            if (file.key.startsWith('slate_') || file.key.startsWith('sage_') ||
                file.key.startsWith('whisper_') || file.key.startsWith('forge_') ||
                file.key.startsWith('guardian_')) {
                console.warn(`[VoiceSystem] Audio not found (text-only fallback): ${file.key}`);
            }
        });
    }

    /** Play a voice clip by its manifest ID. Returns true if audio played. */
    play(key: VoiceKey): boolean {
        if (!this._enabled) return false;

        // Stop any currently playing voice
        this.stop();

        // Check if audio exists in cache
        if (!this.scene.cache.audio.exists(key)) {
            return false; // Graceful fallback — text-only
        }

        try {
            this.currentSound = this.scene.sound.add(key, {
                volume: this._volume,
            });
            this.currentSound.play();
            return true;
        } catch {
            console.warn(`[VoiceSystem] Failed to play: ${key}`);
            return false;
        }
    }

    /** Stop current voice playback */
    stop(): void {
        if (this.currentSound) {
            this.currentSound.stop();
            this.currentSound.destroy();
            this.currentSound = null;
        }
    }

    /** Check if voice is currently playing */
    get isPlaying(): boolean {
        return this.currentSound !== null &&
            'isPlaying' in this.currentSound &&
            (this.currentSound as Phaser.Sound.WebAudioSound).isPlaying;
    }

    /** Set volume (0-1) */
    set volume(val: number) {
        this._volume = Math.max(0, Math.min(1, val));
        localStorage.setItem(VOLUME_KEY, String(this._volume));
        if (this.currentSound && 'setVolume' in this.currentSound) {
            (this.currentSound as Phaser.Sound.WebAudioSound).setVolume(this._volume);
        }
    }

    get volume(): number {
        return this._volume;
    }

    /** Enable/disable voice entirely */
    set enabled(val: boolean) {
        this._enabled = val;
        if (!val) this.stop();
    }

    get enabled(): boolean {
        return this._enabled;
    }

    /** Load persisted volume */
    private loadVolume(): number {
        try {
            const stored = localStorage.getItem(VOLUME_KEY);
            if (stored !== null) return parseFloat(stored);
        } catch { /* ignore */ }
        return 0.8; // Default volume
    }

    /** Map onboarding phase + dialogue index to voice key */
    static getOnboardingKey(phase: number, index: number): VoiceKey {
        return `slate_onboard_p${phase + 1}_${index}` as VoiceKey;
    }

    /** Map NPC speaker to welcome voice key */
    static getNPCWelcomeKey(questLineId: string): VoiceKey | null {
        const map: Record<string, VoiceKey> = {
            'ql-ai': 'sage_welcome',
            'ql-prompt': 'whisper_welcome',
            'ql-slate': 'forge_welcome',
            'ql-security': 'guardian_welcome',
        };
        return map[questLineId] || null;
    }

    /** Map NPC speaker to quest complete voice key */
    static getNPCCompleteKey(questLineId: string): VoiceKey | null {
        const map: Record<string, VoiceKey> = {
            'ql-ai': 'sage_quest_complete',
            'ql-prompt': 'whisper_quest_complete',
            'ql-slate': 'forge_quest_complete',
            'ql-security': 'guardian_quest_complete',
        };
        return map[questLineId] || null;
    }
}
