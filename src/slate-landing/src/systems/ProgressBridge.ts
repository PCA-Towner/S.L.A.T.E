// Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: ProgressBridge — bidirectional Phaser ↔ localStorage sync
// Modified: 2026-02-12T01:03:00-05:00 | Author: Gemini (Antigravity) | Change: Session-only storage — no persistence across reloads; demo/showcase mode
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 | In-memory storage for demo site — progress resets on reload
// For the live product, swap to localStorage-backed implementation.

const PROGRESS_KEY = 'slate_learn_progress';
const XP_KEY = 'slate_learn_xp';
const ONBOARD_KEY = 'slate_onboard_state';

export interface ProgressData {
    [lessonId: string]: string[]; // lessonId → completed sectionIds
}

export interface XPData {
    xp: number;
    level: number;
    achievements: string[];
    firstLogin: string;
}

export interface OnboardData {
    currentPhase: number;
    completed: boolean;
    identity: string; // 'developer' | 'explorer' | 'builder'
    activeSystems: string[];
}

// ─── In-memory session state (resets on reload) ─────────────────────────
// This is intentional — the landing page / GitHub Pages demo should not
// persist progress. Each visitor starts fresh.
let _progress: ProgressData = {};
let _xpData: XPData = { xp: 0, level: 1, achievements: [], firstLogin: new Date().toISOString() };
let _onboardData: OnboardData = { currentPhase: 0, completed: false, identity: '', activeSystems: [] };

/**
 * In-memory progress bridge — session only, no persistence.
 * Progress resets on page reload for demo/showcase mode.
 * For production, replace with localStorage-backed version.
 */
export class ProgressBridge {

    static getProgress(): ProgressData {
        return _progress;
    }

    static markComplete(lessonId: string, sectionId: string): void {
        if (!_progress[lessonId]) _progress[lessonId] = [];
        if (!_progress[lessonId].includes(sectionId)) {
            _progress[lessonId].push(sectionId);
        }
    }

    static isComplete(lessonId: string, sectionId: string): boolean {
        return (_progress[lessonId] || []).includes(sectionId);
    }

    static getLessonPercent(lessonId: string, totalSections: number): number {
        const completed = (_progress[lessonId] || []).length;
        return totalSections > 0 ? Math.round((completed / totalSections) * 100) : 0;
    }

    // --- XP ---

    static getXP(): XPData {
        return _xpData;
    }

    static saveXP(data: XPData): void {
        _xpData = data;
    }

    // --- Onboarding ---

    static getOnboard(): OnboardData {
        return _onboardData;
    }

    static saveOnboard(data: OnboardData): void {
        _onboardData = data;
    }

    // --- Reset (for testing) ---
    static reset(): void {
        _progress = {};
        _xpData = { xp: 0, level: 1, achievements: [], firstLogin: new Date().toISOString() };
        _onboardData = { currentPhase: 0, completed: false, identity: '', activeSystems: [] };
    }
}
