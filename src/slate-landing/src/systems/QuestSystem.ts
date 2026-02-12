// Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: Quest data model for gamified learning
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 | 4 quest lines, 20 nodes, prerequisite chains

import { ProgressBridge } from './ProgressBridge';

export type QuestState = 'locked' | 'available' | 'in_progress' | 'complete';

export interface QuestNode {
    id: string;
    title: string;
    sectionId: string;     // Maps to learn-common.js section identifier
    xpReward: number;
    isQuiz: boolean;
}

export interface QuestLine {
    id: string;
    lessonId: string;      // Maps to learn-common.js lesson identifier
    title: string;
    icon: string;
    color: number;         // Phaser hex color
    nodes: QuestNode[];
    prerequisite?: string; // QuestLine id that must have node 0 completed
    completionBonus: number;
}

/** All quest lines mapped from existing HTML learn pages */
export const QUEST_LINES: QuestLine[] = [
    {
        id: 'ql-ai', lessonId: 'ai-fundamentals',
        title: 'AI Fundamentals', icon: '🧠', color: 0xD4A27A,
        completionBonus: 200,
        nodes: [
            { id: 'ai-1', title: 'What Is AI?', sectionId: 'sec-1', xpReward: 50, isQuiz: false },
            { id: 'ai-2', title: 'Language Models', sectionId: 'sec-2', xpReward: 50, isQuiz: false },
            { id: 'ai-3', title: 'AI Capabilities', sectionId: 'sec-3', xpReward: 50, isQuiz: false },
            { id: 'ai-4', title: 'Scholar Challenge', sectionId: 'sec-4', xpReward: 100, isQuiz: true },
        ],
    },
    {
        id: 'ql-prompt', lessonId: 'safe-prompting',
        title: 'Safe Prompting', icon: '💬', color: 0x6CC644,
        completionBonus: 200,
        nodes: [
            { id: 'pr-1', title: 'Crafting Prompts', sectionId: 'sec-1', xpReward: 50, isQuiz: false },
            { id: 'pr-2', title: 'Guardrails', sectionId: 'sec-2', xpReward: 50, isQuiz: false },
            { id: 'pr-3', title: 'Injection Risks', sectionId: 'sec-3', xpReward: 50, isQuiz: false },
            { id: 'pr-4', title: 'Advanced Patterns', sectionId: 'sec-4', xpReward: 50, isQuiz: false },
            { id: 'pr-5', title: 'Prompt Master Quiz', sectionId: 'sec-5', xpReward: 100, isQuiz: true },
        ],
    },
    {
        id: 'ql-slate', lessonId: 'slate-start',
        title: 'SLATE Workflows', icon: '⚙️', color: 0x4285F4,
        completionBonus: 200,
        prerequisite: 'ql-ai', // Must start AI Fundamentals first
        nodes: [
            { id: 'sl-1', title: 'Installation', sectionId: 'sec-1', xpReward: 75, isQuiz: false },
            { id: 'sl-2', title: 'First Agent', sectionId: 'sec-2', xpReward: 75, isQuiz: false },
            { id: 'sl-3', title: 'SDK Modules', sectionId: 'sec-3', xpReward: 75, isQuiz: false },
            { id: 'sl-4', title: 'Orchestration', sectionId: 'sec-4', xpReward: 75, isQuiz: false },
            { id: 'sl-5', title: 'Architect Quiz', sectionId: 'sec-5', xpReward: 150, isQuiz: true },
        ],
    },
    {
        id: 'ql-security', lessonId: 'security-ethics',
        title: 'Security & Ethics', icon: '🛡️', color: 0xE53935,
        completionBonus: 200,
        nodes: [
            { id: 'se-1', title: 'ActionGuard', sectionId: 'sec-1', xpReward: 75, isQuiz: false },
            { id: 'se-2', title: 'PII Scanning', sectionId: 'sec-2', xpReward: 75, isQuiz: false },
            { id: 'se-3', title: 'Safe Boundaries', sectionId: 'sec-3', xpReward: 75, isQuiz: false },
            { id: 'se-4', title: 'Ethics Principles', sectionId: 'sec-4', xpReward: 75, isQuiz: false },
            { id: 'se-5', title: 'Harm Prevention', sectionId: 'sec-5', xpReward: 75, isQuiz: false },
            { id: 'se-6', title: 'Guardian Quiz', sectionId: 'sec-6', xpReward: 150, isQuiz: true },
        ],
    },
];

export class QuestSystem {

    /** Get the state of a quest line */
    static getQuestLineState(ql: QuestLine): QuestState {
        const prog = ProgressBridge.getProgress();
        const completed = prog[ql.lessonId] || [];
        const totalNodes = ql.nodes.length;
        const completedCount = ql.nodes.filter(n => completed.includes(n.sectionId)).length;

        if (completedCount >= totalNodes) return 'complete';
        if (completedCount > 0) return 'in_progress';

        // Check prerequisite
        if (ql.prerequisite) {
            const preqLine = QUEST_LINES.find(q => q.id === ql.prerequisite);
            if (preqLine) {
                const preqProg = prog[preqLine.lessonId] || [];
                if (!preqProg.includes(preqLine.nodes[0].sectionId)) {
                    return 'locked';
                }
            }
        }

        return 'available';
    }

    /** Get the state of a specific quest node */
    static getNodeState(ql: QuestLine, node: QuestNode, nodeIndex: number): QuestState {
        const lineState = this.getQuestLineState(ql);
        if (lineState === 'locked') return 'locked';

        if (ProgressBridge.isComplete(ql.lessonId, node.sectionId)) return 'complete';

        // First node of available line is always available
        if (nodeIndex === 0) return 'available';

        // Subsequent nodes require previous node completion
        const prevNode = ql.nodes[nodeIndex - 1];
        if (ProgressBridge.isComplete(ql.lessonId, prevNode.sectionId)) return 'available';

        return 'locked';
    }

    /** Complete a quest node — awards XP via ProgressBridge */
    static completeNode(ql: QuestLine, node: QuestNode): number {
        if (ProgressBridge.isComplete(ql.lessonId, node.sectionId)) return 0;

        ProgressBridge.markComplete(ql.lessonId, node.sectionId);

        let totalXP = node.xpReward;

        // Check if entire quest line is now complete for bonus
        const prog = ProgressBridge.getProgress();
        const completed = prog[ql.lessonId] || [];
        if (ql.nodes.every(n => completed.includes(n.sectionId))) {
            totalXP += ql.completionBonus;
        }

        return totalXP;
    }

    /** Get overall completion stats */
    static getOverallStats(): { totalNodes: number; completedNodes: number; percent: number } {
        let totalNodes = 0;
        let completedNodes = 0;
        const prog = ProgressBridge.getProgress();

        for (const ql of QUEST_LINES) {
            totalNodes += ql.nodes.length;
            const completed = prog[ql.lessonId] || [];
            completedNodes += ql.nodes.filter(n => completed.includes(n.sectionId)).length;
        }

        return { totalNodes, completedNodes, percent: totalNodes > 0 ? Math.round((completedNodes / totalNodes) * 100) : 0 };
    }
}
