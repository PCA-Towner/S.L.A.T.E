// Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: ProgressBridge — bidirectional Phaser ↔ localStorage sync
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 | Shares same localStorage keys as docs/pages/learn/learn-common.js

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

/**
 * Bidirectional bridge between Phaser game state and localStorage.
 * Reads/writes same keys as learn-common.js SlateProgress so HTML
 * learn pages and Phaser game share progress seamlessly.
 */
export class ProgressBridge {

    static getProgress(): ProgressData {
        try {
            return JSON.parse(localStorage.getItem(PROGRESS_KEY) || '{}');
        } catch { return {}; }
    }

    static markComplete(lessonId: string, sectionId: string): void {
        const prog = this.getProgress();
        if (!prog[lessonId]) prog[lessonId] = [];
        if (!prog[lessonId].includes(sectionId)) {
            prog[lessonId].push(sectionId);
        }
        localStorage.setItem(PROGRESS_KEY, JSON.stringify(prog));
    }

    static isComplete(lessonId: string, sectionId: string): boolean {
        const prog = this.getProgress();
        return (prog[lessonId] || []).includes(sectionId);
    }

    static getLessonPercent(lessonId: string, totalSections: number): number {
        const prog = this.getProgress();
        const completed = (prog[lessonId] || []).length;
        return totalSections > 0 ? Math.round((completed / totalSections) * 100) : 0;
    }

    // --- XP ---

    static getXP(): XPData {
        try {
            const raw = localStorage.getItem(XP_KEY);
            if (raw) return JSON.parse(raw);
        } catch { /* ignore */ }
        return { xp: 0, level: 1, achievements: [], firstLogin: new Date().toISOString() };
    }

    static saveXP(data: XPData): void {
        localStorage.setItem(XP_KEY, JSON.stringify(data));
    }

    // --- Onboarding ---

    static getOnboard(): OnboardData {
        try {
            const raw = localStorage.getItem(ONBOARD_KEY);
            if (raw) return JSON.parse(raw);
        } catch { /* ignore */ }
        return { currentPhase: 0, completed: false, identity: '', activeSystems: [] };
    }

    static saveOnboard(data: OnboardData): void {
        localStorage.setItem(ONBOARD_KEY, JSON.stringify(data));
    }
}
