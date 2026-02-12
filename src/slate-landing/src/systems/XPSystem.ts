// Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: XP, leveling, and achievement engine
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 | 8 levels, 9 achievements, exponential curve

import { ProgressBridge, XPData } from './ProgressBridge';
import { QUEST_LINES, QuestSystem } from './QuestSystem';

/** XP required to reach each level (cumulative) */
const LEVEL_THRESHOLDS = [0, 0, 100, 250, 500, 850, 1300, 1900, 2600];

export interface Achievement {
    id: string;
    title: string;
    description: string;
    icon: string;
    condition: () => boolean;
}

export const ACHIEVEMENTS: Achievement[] = [
    {
        id: 'first_steps',
        title: 'First Steps',
        description: 'Complete any quest node',
        icon: '🌱',
        condition: () => QuestSystem.getOverallStats().completedNodes >= 1,
    },
    {
        id: 'ai_scholar',
        title: 'AI Scholar',
        description: 'Complete AI Fundamentals',
        icon: '🧠',
        condition: () => QuestSystem.getQuestLineState(QUEST_LINES[0]) === 'complete',
    },
    {
        id: 'prompt_master',
        title: 'Prompt Master',
        description: 'Complete Safe Prompting',
        icon: '💬',
        condition: () => QuestSystem.getQuestLineState(QUEST_LINES[1]) === 'complete',
    },
    {
        id: 'slate_architect',
        title: 'SLATE Architect',
        description: 'Complete SLATE Workflows',
        icon: '⚙️',
        condition: () => QuestSystem.getQuestLineState(QUEST_LINES[2]) === 'complete',
    },
    {
        id: 'guardian',
        title: 'Guardian',
        description: 'Complete Security & Ethics',
        icon: '🛡️',
        condition: () => QuestSystem.getQuestLineState(QUEST_LINES[3]) === 'complete',
    },
    {
        id: 'curious_mind',
        title: 'Curious Mind',
        description: 'Complete all 20 quest nodes',
        icon: '🌟',
        condition: () => QuestSystem.getOverallStats().completedNodes >= 20,
    },
    {
        id: 'quiz_champion',
        title: 'Quiz Champion',
        description: 'Pass all 4 quest line quizzes',
        icon: '🏆',
        condition: () => {
            return QUEST_LINES.every(ql => {
                const quizNode = ql.nodes.find(n => n.isQuiz);
                return quizNode ? ProgressBridge.isComplete(ql.lessonId, quizNode.sectionId) : true;
            });
        },
    },
    {
        id: 'system_online',
        title: 'System Online',
        description: 'Complete onboarding',
        icon: '⚡',
        condition: () => ProgressBridge.getOnboard().completed,
    },
    {
        id: 'completionist',
        title: 'Completionist',
        description: 'Everything done — all quests + onboarding',
        icon: '👑',
        condition: () => {
            const stats = QuestSystem.getOverallStats();
            const onboard = ProgressBridge.getOnboard();
            return stats.completedNodes >= 20 && onboard.completed;
        },
    },
];

export class XPSystem {

    /** Award XP and recalculate level */
    static awardXP(amount: number): XPData {
        const data = ProgressBridge.getXP();
        data.xp += amount;
        data.level = this.calculateLevel(data.xp);

        // Check achievements
        for (const ach of ACHIEVEMENTS) {
            if (!data.achievements.includes(ach.id) && ach.condition()) {
                data.achievements.push(ach.id);
            }
        }

        ProgressBridge.saveXP(data);
        return data;
    }

    /** Calculate level from total XP */
    static calculateLevel(xp: number): number {
        for (let i = LEVEL_THRESHOLDS.length - 1; i >= 0; i--) {
            if (xp >= LEVEL_THRESHOLDS[i]) return i;
        }
        return 1;
    }

    /** Get XP progress within current level (0-1) */
    static getLevelProgress(xp: number): number {
        const level = this.calculateLevel(xp);
        if (level >= LEVEL_THRESHOLDS.length - 1) return 1;
        const current = LEVEL_THRESHOLDS[level];
        const next = LEVEL_THRESHOLDS[level + 1];
        return (xp - current) / (next - current);
    }

    /** Get XP needed for next level */
    static getXPForNextLevel(xp: number): number {
        const level = this.calculateLevel(xp);
        if (level >= LEVEL_THRESHOLDS.length - 1) return 0;
        return LEVEL_THRESHOLDS[level + 1] - xp;
    }

    /** Check for newly unlocked achievements (returns new ones) */
    static checkAchievements(): Achievement[] {
        const data = ProgressBridge.getXP();
        const newAchievements: Achievement[] = [];

        for (const ach of ACHIEVEMENTS) {
            if (!data.achievements.includes(ach.id) && ach.condition()) {
                data.achievements.push(ach.id);
                newAchievements.push(ach);
            }
        }

        if (newAchievements.length > 0) {
            ProgressBridge.saveXP(data);
        }

        return newAchievements;
    }

    /** Get all achievements with locked/unlocked status */
    static getAllAchievements(): Array<Achievement & { unlocked: boolean }> {
        const data = ProgressBridge.getXP();
        return ACHIEVEMENTS.map(a => ({
            ...a,
            unlocked: data.achievements.includes(a.id),
        }));
    }
}
