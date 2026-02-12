// Modified: 2026-02-11T19:25:00-05:00 | Author: Gemini (Antigravity) | Change: Quest data model for gamified learning
// Modified: 2026-02-12T01:03:00-05:00 | Author: Gemini (Antigravity) | Change: Rich lesson content — descriptions, objectives, duration, difficulty
// NOTE: All AIs modifying this file must add a dated comment.
// Spec 029 | 4 quest lines, 20 nodes, prerequisite chains, full lesson detail

import { ProgressBridge } from './ProgressBridge';

export type QuestState = 'locked' | 'available' | 'in_progress' | 'complete';
export type Difficulty = 'beginner' | 'intermediate' | 'advanced';

export interface QuestNode {
    id: string;
    title: string;
    sectionId: string;     // Maps to learn-common.js section identifier
    xpReward: number;
    isQuiz: boolean;
    /** Lesson description shown in the detail panel */
    description: string;
    /** Learning objectives — bullet points */
    objectives: string[];
    /** Estimated reading/completion time in minutes */
    durationMinutes: number;
    /** Difficulty level */
    difficulty: Difficulty;
    /** Optional teaser — shown when lesson is locked */
    teaser?: string;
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
    /** Quest line description */
    description: string;
}

/** All quest lines with full lesson content */
export const QUEST_LINES: QuestLine[] = [
    {
        id: 'ql-ai', lessonId: 'ai-fundamentals',
        title: 'AI Fundamentals', icon: '🧠', color: 0xD4A27A,
        completionBonus: 200,
        description: 'Master the foundations of artificial intelligence — from neural networks to large language models. Understand how AI agents think, reason, and generate.',
        nodes: [
            {
                id: 'ai-1', title: 'What Is AI?', sectionId: 'sec-1', xpReward: 50, isQuiz: false,
                difficulty: 'beginner', durationMinutes: 8,
                description: 'Explore the history and core concepts of artificial intelligence. Learn the difference between narrow AI, general AI, and superintelligence. Understand how modern AI systems learn from data through training.',
                objectives: [
                    'Define artificial intelligence and its subfields',
                    'Distinguish between narrow AI and AGI',
                    'Understand supervised, unsupervised, and reinforcement learning',
                    'Identify real-world AI applications in daily life',
                ],
                teaser: 'Begin your journey into the world of AI...',
            },
            {
                id: 'ai-2', title: 'Language Models', sectionId: 'sec-2', xpReward: 50, isQuiz: false,
                difficulty: 'beginner', durationMinutes: 12,
                description: 'Dive deep into Large Language Models (LLMs) — the technology powering modern AI assistants. Learn how transformers work, what tokens are, and why context windows matter for AI coding agents.',
                objectives: [
                    'Explain the transformer architecture at a high level',
                    'Understand tokenization and context windows',
                    'Compare GPT, Claude, Gemini, and open-source models',
                    'Recognize how LLMs generate text probabilistically',
                ],
            },
            {
                id: 'ai-3', title: 'AI Capabilities', sectionId: 'sec-3', xpReward: 50, isQuiz: false,
                difficulty: 'intermediate', durationMinutes: 10,
                description: 'Map the landscape of what AI can and cannot do today. Learn about code generation, multi-modal reasoning, tool use, and the emerging capabilities that SLATE leverages for autonomous coding.',
                objectives: [
                    'Identify AI strengths: code generation, analysis, summarization',
                    'Understand AI limitations: hallucination, context loss, reasoning gaps',
                    'Learn about multi-modal AI (text, image, code, audio)',
                    'See how tool-use enables AI agents to interact with real systems',
                ],
            },
            {
                id: 'ai-4', title: 'Scholar Challenge', sectionId: 'sec-4', xpReward: 100, isQuiz: true,
                difficulty: 'intermediate', durationMinutes: 5,
                description: 'Test your AI fundamentals knowledge with a comprehensive quiz. Score 80% or higher to earn the Scholar badge and unlock the next quest line.',
                objectives: [
                    'Demonstrate understanding of AI concepts',
                    'Apply knowledge to real-world scenarios',
                    'Earn the 🎓 Scholar badge',
                ],
            },
        ],
    },
    {
        id: 'ql-prompt', lessonId: 'safe-prompting',
        title: 'Safe Prompting', icon: '💬', color: 0x6CC644,
        completionBonus: 200,
        description: 'Learn to communicate effectively and safely with AI agents. Master prompt engineering, understand injection risks, and build guardrails that keep AI interactions productive and secure.',
        nodes: [
            {
                id: 'pr-1', title: 'Crafting Prompts', sectionId: 'sec-1', xpReward: 50, isQuiz: false,
                difficulty: 'beginner', durationMinutes: 10,
                description: 'The art of prompt engineering — learn to write clear, structured prompts that produce reliable AI outputs. Master the anatomy of a good prompt: context, instruction, constraints, and output format.',
                objectives: [
                    'Write structured prompts with clear instructions',
                    'Use system prompts to set AI behavior',
                    'Apply output formatting (JSON, Markdown, code blocks)',
                    'Understand temperature and top-p parameters',
                ],
            },
            {
                id: 'pr-2', title: 'Guardrails', sectionId: 'sec-2', xpReward: 50, isQuiz: false,
                difficulty: 'intermediate', durationMinutes: 12,
                description: 'Build safety systems around AI interactions. Learn how SLATE\'s ActionGuard validates AI-proposed actions, prevents destructive operations, and maintains audit trails for every autonomous decision.',
                objectives: [
                    'Understand the principle of least privilege for AI agents',
                    'Configure action validation rules',
                    'Implement output filtering and content safety',
                    'Design audit logging for AI decisions',
                ],
            },
            {
                id: 'pr-3', title: 'Injection Risks', sectionId: 'sec-3', xpReward: 50, isQuiz: false,
                difficulty: 'intermediate', durationMinutes: 15,
                description: 'Understand prompt injection attacks — how adversarial inputs can manipulate AI behavior. Learn defense strategies including input sanitization, instruction hierarchy, and canary tokens.',
                objectives: [
                    'Identify direct and indirect prompt injection attacks',
                    'Implement input validation and sanitization',
                    'Use instruction hierarchy to resist manipulation',
                    'Detect exfiltration attempts in AI outputs',
                ],
            },
            {
                id: 'pr-4', title: 'Advanced Patterns', sectionId: 'sec-4', xpReward: 50, isQuiz: false,
                difficulty: 'advanced', durationMinutes: 15,
                description: 'Master advanced prompt patterns: chain-of-thought reasoning, few-shot learning, retrieval-augmented generation (RAG), and multi-agent orchestration patterns used in SLATE\'s production pipeline.',
                objectives: [
                    'Apply chain-of-thought and tree-of-thought prompting',
                    'Design few-shot examples for consistent output',
                    'Understand RAG: retrieval + generation pipeline',
                    'Orchestrate multi-step agent workflows',
                ],
            },
            {
                id: 'pr-5', title: 'Prompt Master Quiz', sectionId: 'sec-5', xpReward: 100, isQuiz: true,
                difficulty: 'advanced', durationMinutes: 8,
                description: 'Demonstrate mastery of prompt engineering and safety. Analyze real-world prompting scenarios, identify vulnerabilities, and design solutions. Earn the Prompt Master badge.',
                objectives: [
                    'Analyze and improve real prompts',
                    'Identify and fix safety vulnerabilities',
                    'Design a multi-step agent workflow',
                    'Earn the 💬 Prompt Master badge',
                ],
            },
        ],
    },
    {
        id: 'ql-slate', lessonId: 'slate-start',
        title: 'SLATE Workflows', icon: '⚙️', color: 0x4285F4,
        completionBonus: 200,
        prerequisite: 'ql-ai', // Must start AI Fundamentals first
        description: 'Build and operate SLATE\'s autonomous coding pipeline. From installation to orchestrating multiple AI agents across GPUs — learn the production system architecture hands-on.',
        nodes: [
            {
                id: 'sl-1', title: 'Installation', sectionId: 'sec-1', xpReward: 75, isQuiz: false,
                difficulty: 'beginner', durationMinutes: 10,
                description: 'Get SLATE running on your machine. Configure Docker containers, set up environment variables, connect your GitHub tokens, and verify the orchestrator is operational with a health check.',
                objectives: [
                    'Clone and configure the SLATE repository',
                    'Set up Docker containers for all services',
                    'Configure .env with API keys and tokens',
                    'Run slate_system_check to verify installation',
                ],
            },
            {
                id: 'sl-2', title: 'First Agent', sectionId: 'sec-2', xpReward: 75, isQuiz: false,
                difficulty: 'intermediate', durationMinutes: 15,
                description: 'Deploy your first AI coding agent. Connect Claude Code, Copilot, or Antigravity to the SLATE orchestrator. Submit a task, watch it route to the right agent, and review the AI-generated output.',
                objectives: [
                    'Connect at least one AI agent (Claude Code, Copilot, etc.)',
                    'Submit a coding task through the SLATE MCP server',
                    'Watch the task router classify and assign the task',
                    'Review and approve the AI-generated code changes',
                ],
            },
            {
                id: 'sl-3', title: 'SDK Modules', sectionId: 'sec-3', xpReward: 75, isQuiz: false,
                difficulty: 'intermediate', durationMinutes: 15,
                description: 'Explore SLATE\'s SDK modules: the task router, hardware optimizer, benchmark suite, ChromaDB vector store, and GraphRAG knowledge graph. Understand how each module contributes to autonomous operation.',
                objectives: [
                    'Navigate the SLATE module architecture',
                    'Run hardware benchmarks and read the profile',
                    'Query the ChromaDB vector store for code context',
                    'Understand GraphRAG codebase analysis',
                ],
            },
            {
                id: 'sl-4', title: 'Orchestration', sectionId: 'sec-4', xpReward: 75, isQuiz: false,
                difficulty: 'advanced', durationMinutes: 20,
                description: 'Master multi-agent orchestration — running Antigravity, Claude Code, and Copilot simultaneously. Learn GPU load balancing, task priority queuing, and how SLATE resolves merge conflicts between agents.',
                objectives: [
                    'Configure dual-GPU load balancing',
                    'Run multiple agents concurrently on separate tasks',
                    'Set up task priority and dependency chains',
                    'Handle merge conflicts between AI-generated PRs',
                ],
            },
            {
                id: 'sl-5', title: 'Architect Quiz', sectionId: 'sec-5', xpReward: 150, isQuiz: true,
                difficulty: 'advanced', durationMinutes: 10,
                description: 'Prove your SLATE expertise. Design a complete workflow from task creation to deployment, troubleshoot common issues, and demonstrate orchestration knowledge. Earn the Architect badge.',
                objectives: [
                    'Design an end-to-end autonomous workflow',
                    'Troubleshoot agent connection issues',
                    'Optimize GPU utilization for concurrent agents',
                    'Earn the ⚙️ Architect badge',
                ],
            },
        ],
    },
    {
        id: 'ql-security', lessonId: 'security-ethics',
        title: 'Security & Ethics', icon: '🛡️', color: 0xE53935,
        completionBonus: 200,
        description: 'The most important quest line — learn how SLATE ensures AI safety, prevents harm, scans for PII, enforces ethical boundaries, and maintains human oversight of autonomous systems.',
        nodes: [
            {
                id: 'se-1', title: 'ActionGuard', sectionId: 'sec-1', xpReward: 75, isQuiz: false,
                difficulty: 'intermediate', durationMinutes: 12,
                description: 'Deep dive into SLATE\'s action validation engine. Learn how ActionGuard intercepts every AI-proposed filesystem change, network request, and system command — applying rules before execution.',
                objectives: [
                    'Understand the ActionGuard validation pipeline',
                    'Configure allow/deny rules for file operations',
                    'Review the audit log format and storage',
                    'Test ActionGuard with simulated dangerous operations',
                ],
            },
            {
                id: 'se-2', title: 'PII Scanning', sectionId: 'sec-2', xpReward: 75, isQuiz: false,
                difficulty: 'intermediate', durationMinutes: 10,
                description: 'Protect sensitive data from AI exposure. Learn how SLATE\'s PII scanner detects API keys, passwords, personal identifiers, and financial data in AI inputs and outputs — blocking leakage before it happens.',
                objectives: [
                    'Configure PII detection patterns (regex, ML-based)',
                    'Test scanning with synthetic PII data',
                    'Set up automatic redaction for AI contexts',
                    'Understand false positive handling and allowlists',
                ],
            },
            {
                id: 'se-3', title: 'Safe Boundaries', sectionId: 'sec-3', xpReward: 75, isQuiz: false,
                difficulty: 'advanced', durationMinutes: 15,
                description: 'Define what AI agents can and cannot do. Learn SLATE\'s permission model: filesystem sandboxing, network allowlists, resource limits, and the kill-switch that halts all autonomous operations instantly.',
                objectives: [
                    'Configure filesystem sandboxes for each agent',
                    'Set up network request allowlists',
                    'Define CPU/RAM/GPU resource limits',
                    'Test the emergency kill-switch mechanism',
                ],
            },
            {
                id: 'se-4', title: 'Ethics Principles', sectionId: 'sec-4', xpReward: 75, isQuiz: false,
                difficulty: 'beginner', durationMinutes: 10,
                description: 'Explore the ethical framework behind SLATE\'s design. Understand why human oversight is non-negotiable, how transparency builds trust, and the principles that guide responsible AI agent development.',
                objectives: [
                    'Understand SLATE\'s core ethical principles',
                    'Learn why human-in-the-loop is mandatory for critical operations',
                    'Discuss AI transparency and explainability requirements',
                    'Review case studies of AI ethics in production systems',
                ],
            },
            {
                id: 'se-5', title: 'Harm Prevention', sectionId: 'sec-5', xpReward: 75, isQuiz: false,
                difficulty: 'advanced', durationMinutes: 15,
                description: 'Advanced threat modeling for AI systems. Learn to anticipate how autonomous coding agents could cause harm — from supply chain attacks to subtle logic bugs — and design defense layers.',
                objectives: [
                    'Perform threat modeling for AI code generation',
                    'Identify supply chain attack vectors in AI outputs',
                    'Design multi-layer defense strategies',
                    'Implement automated security scanning of AI-generated code',
                ],
            },
            {
                id: 'se-6', title: 'Guardian Quiz', sectionId: 'sec-6', xpReward: 150, isQuiz: true,
                difficulty: 'advanced', durationMinutes: 10,
                description: 'The ultimate security challenge. Analyze attack scenarios, design defensive strategies, and demonstrate your understanding of AI safety. Earn the Guardian badge — the hardest badge to achieve.',
                objectives: [
                    'Analyze and defend against simulated attacks',
                    'Design a complete security policy for an AI agent',
                    'Demonstrate understanding of ethical AI principles',
                    'Earn the 🛡️ Guardian badge',
                ],
            },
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
