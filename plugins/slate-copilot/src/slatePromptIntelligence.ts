// Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Create prompt intelligence engine — intent classification, synonym thesaurus, prompt amplification, abbreviation expansion
/**
 * SLATE Prompt Intelligence Engine
 * =================================
 * Transforms raw user prompts into optimized, spec-aligned super prompts.
 * This is the "IntelliSense for chat" — it classifies intent, expands
 * abbreviations, picks optimal terminology, and injects context so every
 * prompt sent to the LLM is maximally effective.
 *
 * Architecture:
 *   User Input → Intent Classifier → Synonym Engine → Template Matcher
 *       → Context Injector → Amplified Prompt → LLM
 *
 * Features:
 *   1. Intent classification (30+ SLATE operations)
 *   2. Synonym/thesaurus engine (casual → optimal SLATE terms)
 *   3. Abbreviation expander (common shortcuts)
 *   4. Prompt templates by intent (structured for agent execution)
 *   5. Context enrichment (auto-inject relevant system state)
 *   6. Quick-pick suggestions (most likely next actions)
 *   7. Typo tolerance (fuzzy matching for commands)
 */

import * as vscode from 'vscode';

// ─── Intent Classification ────────────────────────────────────────────────

export interface ClassifiedIntent {
	/** Primary intent category */
	intent: string;
	/** Confidence score 0-1 */
	confidence: number;
	/** Detected SLATE operations */
	operations: string[];
	/** Suggested slash command */
	suggestedCommand?: string;
	/** Matched keywords */
	matchedKeywords: string[];
	/** Was the prompt amplified? */
	amplified: boolean;
}

export interface AmplifiedPrompt {
	/** The original prompt */
	original: string;
	/** The amplified/rewritten prompt */
	amplified: string;
	/** What was changed */
	changes: string[];
	/** Classified intent */
	intent: ClassifiedIntent;
	/** Injected context */
	contextInjected: boolean;
}

// ─── Intent Patterns ──────────────────────────────────────────────────────

interface IntentPattern {
	intent: string;
	keywords: string[];
	command: string;
	priority: number;
	template: string;
}

const INTENT_PATTERNS: IntentPattern[] = [
	// ─── System Operations ────────────────────────────────────────────
	{
		intent: 'system_health',
		keywords: ['status', 'health', 'check', 'alive', 'working', 'up', 'running', 'ok', 'how are', 'whats up', 'state'],
		command: 'status',
		priority: 5,
		template: 'Run a comprehensive system health check: verify all 11 integrations, GPU status, services, and task queue. Auto-fix any issues found.',
	},
	{
		intent: 'deploy_services',
		keywords: ['deploy', 'start', 'launch', 'bring up', 'spin up', 'boot', 'activate', 'turn on', 'fire up'],
		command: 'deploy',
		priority: 7,
		template: 'Start all SLATE services immediately. Verify each service is healthy after startup. Report BEFORE→AFTER state.',
	},
	{
		intent: 'debug_diagnose',
		keywords: ['debug', 'diagnose', 'fix', 'broken', 'error', 'wrong', 'issue', 'problem', 'fail', 'crash', 'cant', 'unable', 'doesnt work', 'not working'],
		command: 'debug',
		priority: 8,
		template: 'Run deep diagnostics across all 8 layers. For EVERY issue found, fix it immediately — do not just report. Verify fixes. Report BEFORE→AFTER.',
	},
	{
		intent: 'gpu_hardware',
		keywords: ['gpu', 'cuda', 'vram', 'hardware', 'nvidia', 'graphics', 'optimize', 'blackwell', '5070', 'rtx'],
		command: 'hardware',
		priority: 6,
		template: 'Check GPU status (2x RTX 5070 Ti), optimize configuration, preload SLATE models to VRAM. Report GPU utilization and model assignments.',
	},
	{
		intent: 'benchmark_perf',
		keywords: ['benchmark', 'performance', 'speed', 'fast', 'slow', 'tok/s', 'throughput', 'latency', 'perf'],
		command: 'benchmark',
		priority: 5,
		template: 'Execute the full benchmark suite: GPU inference, concurrent streams, CPU, memory, disk. Compare against reference baselines. Report with metrics table.',
	},
	{
		intent: 'runner_ci',
		keywords: ['runner', 'ci', 'pipeline', 'workflow', 'actions', 'github actions', 'dispatch', 'build'],
		command: 'ci',
		priority: 6,
		template: 'Check GitHub Actions runner status, active/queued CI runs. If runner is idle and work is pending, dispatch appropriate workflow. Clean stale tasks.',
	},
	{
		intent: 'security_audit',
		keywords: ['security', 'audit', 'scan', 'vulnerability', 'safe', 'guard', 'pii', 'action guard', 'cve'],
		command: 'security',
		priority: 8,
		template: 'Execute full security audit: ActionGuard validation, PII scan, SDK source guard, dependency check. Auto-remediate any findings. Verify fixes.',
	},
	// ─── Code & Development ──────────────────────────────────────────
	{
		intent: 'code_implement',
		keywords: ['implement', 'code', 'write', 'create', 'build', 'add', 'make', 'develop', 'program', 'function', 'class', 'module'],
		command: 'agents',
		priority: 7,
		template: 'Delegate this coding task to the ALPHA agent. Plan the implementation, write the code, add tests, verify it works. Follow SLATE engineering rigor.',
	},
	{
		intent: 'test_validate',
		keywords: ['test', 'tests', 'coverage', 'pytest', 'validate', 'verify', 'unittest', 'assert', 'spec'],
		command: 'tests',
		priority: 6,
		template: 'Run the test suite, identify coverage gaps. For any failures, analyze root cause and delegate fixes to ALPHA. For gaps, delegate test writing to BETA.',
	},
	{
		intent: 'refactor_improve',
		keywords: ['refactor', 'improve', 'clean', 'optimize', 'simplify', 'restructure', 'reorganize', 'modernize'],
		command: 'agents',
		priority: 5,
		template: 'Analyze the target code for refactoring opportunities. Plan the refactor with clear BEFORE→AFTER. Execute incrementally, verify tests pass after each step.',
	},
	// ─── Git & GitHub ────────────────────────────────────────────────
	{
		intent: 'git_operations',
		keywords: ['git', 'commit', 'push', 'pull', 'branch', 'merge', 'diff', 'stash', 'log', 'rebase'],
		command: 'git',
		priority: 5,
		template: 'Show git repository state: current branch, uncommitted changes, recent commits. Execute requested git operations.',
	},
	{
		intent: 'pull_requests',
		keywords: ['pr', 'pull request', 'review', 'merge request', 'approve'],
		command: 'pr',
		priority: 6,
		template: 'List open pull requests with CI status. Execute requested PR operation (create, review, merge). Cross-reference with workflow tasks.',
	},
	{
		intent: 'issues_tracking',
		keywords: ['issue', 'issues', 'bug', 'feature request', 'ticket', 'tracker', 'report'],
		command: 'issues',
		priority: 5,
		template: 'List open GitHub issues with labels and assignees. Execute requested issue operation (create, comment, close, label).',
	},
	// ─── DevOps & Infrastructure ────────────────────────────────────
	{
		intent: 'kubernetes',
		keywords: ['k8s', 'kubernetes', 'kubectl', 'pod', 'deployment', 'cluster', 'namespace', 'helm', 'kustomize', 'container'],
		command: 'deploy',
		priority: 7,
		template: 'Check Kubernetes cluster status: pods, deployments, services in the slate namespace. Execute requested K8s operation (deploy, teardown, port-forward, logs).',
	},
	{
		intent: 'docker_container',
		keywords: ['docker', 'container', 'image', 'compose', 'dockerfile', 'build image'],
		command: 'deploy',
		priority: 6,
		template: 'Check Docker containers and images. Execute requested Docker operation (build, up, down, logs, stats).',
	},
	// ─── Planning & Roadmap ─────────────────────────────────────────
	{
		intent: 'roadmap_plan',
		keywords: ['roadmap', 'plan', 'planning', 'strategy', 'architecture', 'design', 'spec', 'specification'],
		command: 'roadmap',
		priority: 5,
		template: 'Assess roadmap alignment: current dev stage, spec status, task-to-roadmap mapping. Identify misalignments and create corrective actions.',
	},
	{
		intent: 'workflow_tasks',
		keywords: ['task', 'tasks', 'workflow', 'queue', 'pending', 'todo', 'backlog', 'stale', 'cleanup'],
		command: 'agents',
		priority: 6,
		template: 'Check task queue status. Clean stale tasks, discover new work, delegate to appropriate subagents. Report task counts by state.',
	},
	// ─── Collaboration ──────────────────────────────────────────────
	{
		intent: 'forge_collab',
		keywords: ['forge', 'collaborate', 'team', 'antigravity', 'teammate', 'handoff', 'log'],
		command: 'forge',
		priority: 4,
		template: 'Read the FORGE.md collaborative log. Show recent entries, active agents, pending handoffs. Sync if needed.',
	},
	{
		intent: 'prompts_system',
		keywords: ['prompt', 'super prompt', 'template', 'ollama', 'inference', 'model'],
		command: 'prompts',
		priority: 4,
		template: 'List available SLATE super prompts. Execute requested prompt via Ollama. Report results.',
	},
	// ─── Full Protocol ──────────────────────────────────────────────
	{
		intent: 'full_protocol',
		keywords: ['everything', 'full', 'all', 'complete', 'run all', 'do everything', 'protocol', 'full run'],
		command: 'run',
		priority: 9,
		template: 'Execute the complete SLATE protocol: health → GPU → services → agents → tasks → security → verify. Fix everything found. Report comprehensive BEFORE→AFTER.',
	},
	// ─── Information & Help ─────────────────────────────────────────
	{
		intent: 'help_info',
		keywords: ['help', 'what can you', 'how do i', 'show me', 'explain', 'teach', 'guide', 'tutorial', 'documentation'],
		command: 'help',
		priority: 3,
		template: 'Show available SLATE commands and capabilities. Provide guidance for the user\'s specific question.',
	},
	// ─── Analytics & Costs ──────────────────────────────────────────
	{
		intent: 'analytics_costs',
		keywords: ['cost', 'token', 'usage', 'analytics', 'spending', 'price', 'meter', 'billing'],
		command: 'status',
		priority: 4,
		template: 'Show token usage analytics, cost breakdown by provider, and system specs. Report metered usage vs budget.',
	},
];

// ─── Synonym / Thesaurus Engine ────────────────────────────────────────────
// Maps casual language to optimal SLATE terminology for maximum LLM effectiveness

const SYNONYM_MAP: Record<string, string> = {
	// Action verbs → precise SLATE terms
	'look at': 'inspect',
	'check out': 'analyze',
	'take a look': 'inspect',
	'see if': 'verify',
	'make sure': 'validate',
	'set up': 'initialize',
	'get going': 'activate',
	'sort out': 'resolve',
	'figure out': 'diagnose',
	'clean up': 'cleanup',
	'shut down': 'stop',
	'turn off': 'deactivate',
	'speed up': 'optimize',
	'slow down': 'throttle',
	'mess up': 'error',
	'break': 'regression',
	'broke': 'broken',

	// Casual → technical
	'stuff': 'components',
	'things': 'resources',
	'thingies': 'modules',
	'works': 'functions correctly',
	'doesnt work': 'is failing',
	'not working': 'is non-functional',
	'went down': 'became unavailable',
	'came back': 'recovered',
	'fell over': 'crashed',
	'hung': 'is unresponsive',
	'hangs': 'is unresponsive',
	'freezes': 'is unresponsive',
	'stuck': 'is blocked',
	'dead': 'is terminated',
	'alive': 'is responsive',

	// Abbreviations → full terms
	'deps': 'dependencies',
	'dep': 'dependency',
	'config': 'configuration',
	'configs': 'configurations',
	'env': 'environment',
	'envs': 'environments',
	'vars': 'variables',
	'repo': 'repository',
	'repos': 'repositories',
	'infra': 'infrastructure',
	'creds': 'credentials',
	'perms': 'permissions',
	'prefs': 'preferences',
	'impl': 'implementation',
	'auth': 'authentication',
	'authn': 'authentication',
	'authz': 'authorization',
	'msg': 'message',
	'msgs': 'messages',
	'fn': 'function',
	'funcs': 'functions',
	'param': 'parameter',
	'params': 'parameters',
	'arg': 'argument',
	'args': 'arguments',
	'devops': 'DevOps',
	'db': 'database',
	'api': 'API',
	'apis': 'APIs',
	'ui': 'UI',
	'ux': 'UX',
	'gpu': 'GPU',
	'gpus': 'GPUs',
	'cpu': 'CPU',
	'k8s': 'Kubernetes',
	'kube': 'Kubernetes',
	'mem': 'memory',
	'perf': 'performance',
	'doc': 'documentation',
	'docs': 'documentation',
	'info': 'information',
	'prs': 'pull requests',
	'pr': 'pull request',
	'ci/cd': 'CI/CD pipeline',
	'ci': 'CI pipeline',
	'cd': 'deployment pipeline',
	'lgtm': 'approved for merge',
	'wip': 'work-in-progress',
	'todo': 'pending task',
	'asap': 'with high priority',
	'tbh': 'honestly',
	'iirc': 'if I recall correctly',
	'fwiw': 'for context',
	'afaik': 'to my knowledge',
	'btw': 'additionally',
	'wb': 'what about',
	'oob': 'out of band',
	'oom': 'out of memory',
	'nvm': 'disregard',
};

// ─── Abbreviation Expander ─────────────────────────────────────────────────
// Quick shortcuts the user can type for rapid interaction

const ABBREVIATION_MAP: Record<string, string> = {
	's': 'Show system status with full health check',
	'ss': 'Show system status — health, GPU, services, runtime',
	'st': 'Show current task queue status',
	'hw': 'Check GPU hardware and optimize',
	'gp': 'Check GPU status and VRAM utilization',
	'dn': 'Deploy all services now',
	'fx': 'Run deep diagnostics and auto-fix everything',
	'b': 'Run benchmarks',
	'bm': 'Run full benchmark suite with GPU inference',
	'r': 'Run the complete SLATE protocol',
	'rn': 'Check runner status',
	'ci': 'Check CI pipeline status and dispatch if needed',
	'sc': 'Run security audit',
	'tk': 'Show task queue and cleanup stale tasks',
	'wf': 'Show workflow status',
	'ag': 'Show agents and discover pending work',
	'k': 'Check Kubernetes cluster status',
	'dk': 'Check Docker container status',
	'fg': 'Read FORGE.md collaborative log',
	'pr': 'List open pull requests with CI status',
	'is': 'List open GitHub issues',
	'gs': 'Show git status — branches, changes, commits',
	'tt': 'Run test suite',
	'rm': 'Show roadmap alignment',
	'ctx': 'Get compressed context for efficient operation',
	'up': 'Update SLATE from git and verify',
	'?': 'Show help — available commands and capabilities',
	'h': 'Show help — available commands and capabilities',
};

// ─── Word Choice Optimizer ─────────────────────────────────────────────────
// Replaces weak/vague words with precise, action-oriented alternatives

const WORD_OPTIMIZER: Record<string, string> = {
	'maybe': 'as needed',
	'probably': 'likely',
	'kinda': 'partially',
	'sorta': 'approximately',
	'gonna': 'will',
	'wanna': 'should',
	'gotta': 'must',
	'need to': 'must',
	'try to': 'execute',
	'can you': 'execute',
	'could you': 'execute',
	'would you': 'execute',
	'please': '',  // Remove filler
	'just': '',    // Remove hedge word
	'actually': '', // Remove filler
	'basically': '', // Remove filler
	'honestly': '', // Remove filler
	'literally': '', // Remove filler
	'like': '',    // Remove filler (when not used for comparison)
	'think': 'determine',
	'guess': 'determine',
	'feel like': 'assess whether',
	'look into': 'investigate',
	'deal with': 'resolve',
	'get rid of': 'remove',
	'go ahead': 'proceed to',
	'right now': 'immediately',
	'at some point': 'when appropriate',
	'a bunch of': 'multiple',
	'a lot of': 'numerous',
	'kind of': 'somewhat',
};

// ─── Core Intelligence Functions ──────────────────────────────────────────

/**
 * Classify the intent of a user prompt.
 * Returns scored matches sorted by confidence.
 */
export function classifyIntent(prompt: string): ClassifiedIntent {
	const lower = prompt.toLowerCase().trim();
	const words = lower.split(/\s+/);

	// Check for abbreviation first
	if (ABBREVIATION_MAP[lower]) {
		const expanded = ABBREVIATION_MAP[lower];
		// Re-classify the expanded form
		return classifyIntent(expanded);
	}

	// Score each intent pattern
	const scores: Array<{ pattern: IntentPattern; score: number; matches: string[] }> = [];

	for (const pattern of INTENT_PATTERNS) {
		let score = 0;
		const matches: string[] = [];

		for (const keyword of pattern.keywords) {
			if (keyword.includes(' ')) {
				// Multi-word keyword — check phrase match
				if (lower.includes(keyword)) {
					score += 3 * pattern.priority;
					matches.push(keyword);
				}
			} else {
				// Single word — check word boundary match
				if (words.includes(keyword) || lower.includes(keyword)) {
					score += 2 * pattern.priority;
					matches.push(keyword);
				}
			}
		}

		// Fuzzy matching for typos (Levenshtein distance ≤ 2)
		if (score === 0) {
			for (const keyword of pattern.keywords) {
				for (const word of words) {
					if (word.length > 3 && levenshteinDistance(word, keyword) <= 2) {
						score += 1 * pattern.priority;
						matches.push(`~${keyword}`);
					}
				}
			}
		}

		if (score > 0) {
			scores.push({ pattern, score, matches });
		}
	}

	// Sort by score descending
	scores.sort((a, b) => b.score - a.score);

	if (scores.length === 0) {
		return {
			intent: 'general',
			confidence: 0.3,
			operations: [],
			matchedKeywords: [],
			amplified: false,
		};
	}

	const best = scores[0];
	const confidence = Math.min(1.0, best.score / (best.pattern.priority * best.pattern.keywords.length));

	return {
		intent: best.pattern.intent,
		confidence,
		operations: scores.slice(0, 3).map(s => s.pattern.intent),
		suggestedCommand: best.pattern.command,
		matchedKeywords: best.matches,
		amplified: false,
	};
}

/**
 * Amplify a user prompt — replace synonyms, expand abbreviations,
 * optimize word choices, and inject context.
 */
export function amplifyPrompt(
	prompt: string,
	systemContext?: { servicesUp?: boolean; gpuLoaded?: boolean; pendingTasks?: number }
): AmplifiedPrompt {
	const original = prompt;
	const changes: string[] = [];
	let amplified = prompt;

	// 1. Check for pure abbreviation
	const trimmed = prompt.trim().toLowerCase();
	if (ABBREVIATION_MAP[trimmed]) {
		amplified = ABBREVIATION_MAP[trimmed];
		changes.push(`Expanded abbreviation "${trimmed}" → "${amplified}"`);
	}

	// 2. Apply synonym replacements (longest phrase first to avoid partial matches)
	const sortedSynonyms = Object.entries(SYNONYM_MAP)
		.sort((a, b) => b[0].length - a[0].length);

	for (const [casual, precise] of sortedSynonyms) {
		const regex = new RegExp(`\\b${escapeRegex(casual)}\\b`, 'gi');
		if (regex.test(amplified)) {
			const before = amplified;
			amplified = amplified.replace(regex, precise);
			if (before !== amplified) {
				changes.push(`"${casual}" → "${precise}"`);
			}
		}
	}

	// 3. Apply word optimizations (remove filler, strengthen verbs)
	const sortedOptimizers = Object.entries(WORD_OPTIMIZER)
		.sort((a, b) => b[0].length - a[0].length);

	for (const [weak, strong] of sortedOptimizers) {
		const regex = new RegExp(`\\b${escapeRegex(weak)}\\b`, 'gi');
		if (regex.test(amplified)) {
			const before = amplified;
			amplified = amplified.replace(regex, strong).replace(/\s{2,}/g, ' ').trim();
			if (before !== amplified) {
				if (strong) {
					changes.push(`"${weak}" → "${strong}"`);
				} else {
					changes.push(`Removed filler: "${weak}"`);
				}
			}
		}
	}

	// 4. Classify intent
	const intent = classifyIntent(amplified);
	intent.amplified = changes.length > 0;

	// 5. Inject context hints for high-confidence intents
	let contextInjected = false;
	if (intent.confidence > 0.5 && systemContext) {
		const contextHints: string[] = [];

		if (systemContext.servicesUp === false &&
			['deploy_services', 'system_health', 'debug_diagnose'].includes(intent.intent)) {
			contextHints.push('[Context: Services are currently DOWN — prioritize startup]');
		}
		if (systemContext.gpuLoaded === false &&
			['gpu_hardware', 'benchmark_perf'].includes(intent.intent)) {
			contextHints.push('[Context: GPU models NOT preloaded — optimize first]');
		}
		if ((systemContext.pendingTasks ?? 0) > 5 &&
			['workflow_tasks', 'full_protocol'].includes(intent.intent)) {
			contextHints.push(`[Context: ${systemContext.pendingTasks} pending tasks in queue — cleanup stale first]`);
		}

		if (contextHints.length > 0) {
			amplified = `${amplified}\n\n${contextHints.join('\n')}`;
			contextInjected = true;
			changes.push(`Injected ${contextHints.length} context hint(s)`);
		}
	}

	// 6. If high-confidence intent detected, append operational directive
	if (intent.confidence > 0.6 && !amplified.includes('autonomously')) {
		const pattern = INTENT_PATTERNS.find(p => p.intent === intent.intent);
		if (pattern && amplified.length < 200) {
			// For short prompts, enhance with the template guidance
			amplified = `${amplified}\n\n[Agent directive: ${pattern.template}]`;
			changes.push('Added agent execution directive');
		}
	}

	return {
		original,
		amplified,
		changes,
		intent,
		contextInjected,
	};
}

/**
 * Get quick-pick suggestions based on partial input.
 * Returns the top matching suggestions for autocomplete.
 */
export function getSuggestions(partialInput: string, maxResults: number = 8): PromptSuggestion[] {
	const lower = partialInput.toLowerCase().trim();
	if (!lower) { return getDefaultSuggestions(); }

	const suggestions: PromptSuggestion[] = [];

	// 1. Match abbreviations
	for (const [abbr, expansion] of Object.entries(ABBREVIATION_MAP)) {
		if (abbr.startsWith(lower) || expansion.toLowerCase().includes(lower)) {
			suggestions.push({
				label: `/${abbr}`,
				description: expansion,
				insertText: expansion,
				category: 'shortcut',
				priority: 10,
			});
		}
	}

	// 2. Match slash commands
	for (const pattern of INTENT_PATTERNS) {
		if (pattern.command.startsWith(lower) || pattern.intent.includes(lower)) {
			suggestions.push({
				label: `/${pattern.command}`,
				description: pattern.template.slice(0, 80) + '...',
				insertText: pattern.template,
				category: 'command',
				priority: pattern.priority,
			});
		}
	}

	// 3. Match keywords → suggest full prompts
	for (const pattern of INTENT_PATTERNS) {
		for (const keyword of pattern.keywords) {
			if (keyword.startsWith(lower) || lower.includes(keyword)) {
				suggestions.push({
					label: keyword,
					description: `→ /${pattern.command}: ${pattern.template.slice(0, 60)}...`,
					insertText: pattern.template,
					category: 'intent',
					priority: pattern.priority - 1,
				});
				break; // One per pattern
			}
		}
	}

	// 4. Common prompt templates
	const templates = getPromptTemplates();
	for (const tmpl of templates) {
		if (tmpl.trigger.startsWith(lower) || tmpl.label.toLowerCase().includes(lower)) {
			suggestions.push({
				label: tmpl.label,
				description: tmpl.prompt.slice(0, 80) + '...',
				insertText: tmpl.prompt,
				category: 'template',
				priority: tmpl.priority,
			});
		}
	}

	// Deduplicate by label
	const seen = new Set<string>();
	const deduped = suggestions.filter(s => {
		const key = s.label;
		if (seen.has(key)) { return false; }
		seen.add(key);
		return true;
	});

	// Sort by priority descending
	deduped.sort((a, b) => b.priority - a.priority);

	return deduped.slice(0, maxResults);
}

/**
 * Default suggestions when chat input is empty.
 */
function getDefaultSuggestions(): PromptSuggestion[] {
	return [
		{ label: 'Status Check', description: 'Full system health + auto-fix', insertText: 'Run a comprehensive system health check and auto-fix any issues', category: 'quick', priority: 10 },
		{ label: 'Fix Everything', description: 'Deep diagnose + auto-repair', insertText: 'Run deep diagnostics on every system layer, fix all issues found, verify repairs', category: 'quick', priority: 9 },
		{ label: 'Execute Work', description: 'Discover tasks + delegate + execute', insertText: 'Discover all pending work, delegate to subagents, execute immediately', category: 'quick', priority: 8 },
		{ label: 'Deploy Services', description: 'Start all services', insertText: 'Start all SLATE services immediately and verify they are healthy', category: 'quick', priority: 7 },
		{ label: 'GPU Optimize', description: 'Optimize GPU + preload models', insertText: 'Optimize GPU configuration, preload SLATE models to VRAM, verify dual-GPU setup', category: 'quick', priority: 6 },
		{ label: 'Full Protocol', description: 'Complete SLATE protocol run', insertText: 'Execute the complete SLATE protocol: health → GPU → services → agents → tasks → security', category: 'quick', priority: 5 },
	];
}

// ─── Prompt Templates ─────────────────────────────────────────────────────

export interface PromptSuggestion {
	label: string;
	description: string;
	insertText: string;
	category: 'shortcut' | 'command' | 'intent' | 'template' | 'quick';
	priority: number;
}

interface PromptTemplate {
	trigger: string;
	label: string;
	prompt: string;
	priority: number;
}

function getPromptTemplates(): PromptTemplate[] {
	return [
		{ trigger: 'fix', label: 'Fix & Repair', prompt: 'Run deep diagnostics, identify all issues, fix them autonomously, verify each fix', priority: 9 },
		{ trigger: 'ship', label: 'Ship It', prompt: 'Verify all tests pass, run security audit, check CI status, prepare for merge', priority: 8 },
		{ trigger: 'morning', label: 'Morning Boot', prompt: 'Good morning — run full protocol: start services, check health, optimize GPU, discover tasks, show what needs doing today', priority: 8 },
		{ trigger: 'end', label: 'End of Day', prompt: 'End of day — cleanup stale tasks, enforce completion rules, sync FORGE.md, show summary of work done', priority: 7 },
		{ trigger: 'sprint', label: 'Sprint Planning', prompt: 'Analyze roadmap, check dev stage, process unprocessed specs, create implementation tasks, prioritize by impact', priority: 7 },
		{ trigger: 'review', label: 'Code Review', prompt: 'Run code quality checks, test coverage analysis, security scan, lint check — report findings with severity', priority: 7 },
		{ trigger: 'rollback', label: 'Rollback', prompt: 'Show recent commits, git diff, identify what changed, prepare rollback if needed', priority: 6 },
		{ trigger: 'nuke', label: 'Clean Slate', prompt: 'Stop all services, cleanup all stale tasks, clean Docker containers, reset to pristine state', priority: 6 },
		{ trigger: 'what', label: "What's Going On", prompt: 'Show me everything: system status, active tasks, running services, GPU state, CI runs, recent FORGE entries — full picture', priority: 8 },
		{ trigger: 'next', label: 'Next Task', prompt: 'Check roadmap, find the highest-priority unblocked task, analyze it, start implementation', priority: 8 },
	];
}

// ─── Completion Items for Editor IntelliSense ─────────────────────────────

export interface SlateCompletionItem {
	label: string;
	detail: string;
	documentation: string;
	insertText: string;
	kind: 'command' | 'protocol' | 'model' | 'agent' | 'keyword';
}

/**
 * Get SLATE-specific completion items for use in code editors.
 * Used by slatePromptCompletions.ts for Python/YAML/Markdown IntelliSense.
 */
export function getSlateCompletions(prefix: string): SlateCompletionItem[] {
	const items: SlateCompletionItem[] = [];
	const lower = prefix.toLowerCase();

	// SLATE Python modules
	const modules = [
		{ name: 'slate_status', detail: 'System health checker', doc: 'Check system health: GPU, Python, Ollama, services' },
		{ name: 'slate_runtime', detail: 'Integration checker', doc: 'Verify all 11 integrations' },
		{ name: 'slate_hardware_optimizer', detail: 'GPU optimizer', doc: 'Detect GPUs, optimize, install PyTorch' },
		{ name: 'slate_gpu_manager', detail: 'Dual-GPU manager', doc: 'Load balance across 2x RTX 5070 Ti' },
		{ name: 'slate_runner_manager', detail: 'CI runner manager', doc: 'Self-hosted GitHub Actions runner' },
		{ name: 'slate_orchestrator', detail: 'Service orchestrator', doc: 'Start/stop/status all services' },
		{ name: 'slate_workflow_manager', detail: 'Task manager', doc: 'Task lifecycle, PR workflows, cleanup' },
		{ name: 'slate_benchmark', detail: 'Benchmarks', doc: 'CPU, GPU, memory, disk benchmarks' },
		{ name: 'unified_ai_backend', detail: 'AI inference', doc: 'Central routing for all AI inference' },
		{ name: 'token_counter', detail: 'Token metering', doc: 'Meter all LLM token usage' },
		{ name: 'action_guard', detail: 'Security guard', doc: 'Validate all shell commands' },
		{ name: 'deep_magic_integrator', detail: 'DMI', doc: 'Arcane code classification and protection' },
		{ name: 'adaptive_instructions', detail: 'K8s instructions', doc: 'K8s-driven adaptive instruction layer' },
		{ name: 'slate_k8s_deploy', detail: 'K8s deployer', doc: 'Kubernetes deployment manager' },
		{ name: 'slate_chromadb', detail: 'Vector store', doc: 'ChromaDB semantic search integration' },
		{ name: 'copilot_dispatch', detail: 'Copilot dispatch', doc: 'Delegate tasks to local Ollama subagents' },
	];

	for (const mod of modules) {
		if (mod.name.includes(lower) || mod.detail.toLowerCase().includes(lower)) {
			items.push({
				label: mod.name,
				detail: mod.detail,
				documentation: mod.doc,
				insertText: mod.name,
				kind: 'command',
			});
		}
	}

	// SLATE models
	const models = [
		{ name: 'slate-coder', detail: '12B code generation', doc: 'mistral-nemo base, GPU 0, ~100 tok/s' },
		{ name: 'slate-fast', detail: '3B classification', doc: 'llama3.2 base, GPU 1, ~308 tok/s' },
		{ name: 'slate-planner', detail: '7B planning', doc: 'mistral base, GPU 0, ~154 tok/s' },
	];

	for (const model of models) {
		if (model.name.includes(lower) || model.detail.toLowerCase().includes(lower)) {
			items.push({
				label: model.name,
				detail: model.detail,
				documentation: model.doc,
				insertText: model.name,
				kind: 'model',
			});
		}
	}

	// Agent names
	const agents = ['ALPHA', 'BETA', 'GAMMA', 'DELTA', 'COPILOT', 'COPILOT_CHAT', 'ANTIGRAVITY', 'CLAUDECODE'];
	for (const agent of agents) {
		if (agent.toLowerCase().includes(lower)) {
			items.push({
				label: agent,
				detail: 'SLATE Agent',
				documentation: `Agent: ${agent}`,
				insertText: agent,
				kind: 'agent',
			});
		}
	}

	// Protocol commands
	const protocols = [
		'--status', '--quick', '--json', '--check-all', '--optimize', '--detect',
		'--cleanup', '--enforce', '--deploy', '--teardown', '--health', '--logs',
		'--port-forward', '--preload-models', '--scan', '--index', '--search',
		'--benchmark', '--build-all', '--test', '--sync', '--evaluate',
	];
	for (const flag of protocols) {
		if (flag.includes(lower)) {
			items.push({
				label: flag,
				detail: 'CLI flag',
				documentation: `SLATE CLI flag: ${flag}`,
				insertText: flag,
				kind: 'protocol',
			});
		}
	}

	return items;
}

// ─── Utility Functions ────────────────────────────────────────────────────

function escapeRegex(str: string): string {
	return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function levenshteinDistance(a: string, b: string): number {
	const matrix: number[][] = [];
	for (let i = 0; i <= a.length; i++) {
		matrix[i] = [i];
	}
	for (let j = 0; j <= b.length; j++) {
		matrix[0][j] = j;
	}
	for (let i = 1; i <= a.length; i++) {
		for (let j = 1; j <= b.length; j++) {
			const cost = a[i - 1] === b[j - 1] ? 0 : 1;
			matrix[i][j] = Math.min(
				matrix[i - 1][j] + 1,
				matrix[i][j - 1] + 1,
				matrix[i - 1][j - 1] + cost
			);
		}
	}
	return matrix[a.length][b.length];
}

/**
 * Format the amplification result as a concise summary for the user.
 */
export function formatAmplificationSummary(result: AmplifiedPrompt): string {
	if (result.changes.length === 0) {
		return '';
	}
	const parts = [
		`**Prompt Intelligence** ⚡ (${result.intent.intent}, ${(result.intent.confidence * 100).toFixed(0)}% confidence)`,
	];
	if (result.changes.length <= 3) {
		parts.push(result.changes.map(c => `  • ${c}`).join('\n'));
	} else {
		parts.push(`  • ${result.changes.length} optimizations applied`);
	}
	return parts.join('\n');
}

// ─── Auto-Pilot System ───────────────────────────────────────────────────
// Modified: 2026-02-11T22:30:00Z | Author: COPILOT | Change: Add auto-pilot — single char/short input triggers AI-generated stability super prompts

/**
 * Determines if the input is ultra-short (1-3 chars) and should trigger auto-pilot.
 * Auto-pilot generates a stability-focused super prompt that is maximally productive
 * for system health — the user types one character, the system does something useful.
 */
export function isAutoPilotTrigger(input: string): boolean {
	const trimmed = input.trim();
	// Ultra-short input that is NOT a known abbreviation gets auto-piloted
	// Known abbreviations still go through the normal amplify path
	if (trimmed.length <= 2 && !ABBREVIATION_MAP[trimmed.toLowerCase()]) {
		return true;
	}
	// Single-word inputs under 4 chars that aren't mapped
	if (trimmed.length <= 3 && !trimmed.includes(' ') && !ABBREVIATION_MAP[trimmed.toLowerCase()]) {
		return true;
	}
	return false;
}

/**
 * Auto-pilot prompt categories weighted by system stability impact.
 * Higher weight = more likely to be selected.
 * Each category contains multiple prompt variants for diversity.
 */
interface AutoPilotMission {
	category: string;
	weight: number;
	prompt: string;
	label: string;
	icon: string;
}

const AUTO_PILOT_MISSIONS: AutoPilotMission[] = [
	// ─── Health & Stability (highest weight — always productive) ──────
	{
		category: 'stability',
		weight: 20,
		icon: '🛡️',
		label: 'System Stability Scan',
		prompt: 'Execute a comprehensive system stability assessment: 1) Check all 11 integrations via slate_runtimeCheck, 2) Verify GPU status and VRAM allocation via slate_hardwareInfo, 3) Check task queue for stale/stuck tasks via slate_workflow, 4) Verify K8s pods are healthy via slate_kubernetes, 5) For EVERY issue found — fix it immediately. Report a stability score (% healthy) and what was fixed.',
	},
	{
		category: 'stability',
		weight: 18,
		icon: '🔧',
		label: 'Auto-Repair Sweep',
		prompt: 'Run a self-healing diagnostic sweep across the entire SLATE stack: 1) Check system status for any warnings or errors, 2) Verify all services are running, 3) Check for stale tasks older than 4 hours and clean them, 4) Verify GPU models are loaded and responsive, 5) Check CI pipeline for stuck or failed runs. Auto-fix everything found. Report BEFORE→AFTER for each repair.',
	},
	{
		category: 'stability',
		weight: 16,
		icon: '🏥',
		label: 'Deep Health Check',
		prompt: 'Perform a deep health assessment: 1) Run slate_systemStatus for full health, 2) Run slate_runtimeCheck to verify all 11 integrations, 3) Check workflow status for task queue health, 4) Verify GPU dual-GPU load balancing is optimal, 5) Check adaptive instruction state. Produce a health card with pass/fail for each subsystem.',
	},
	// ─── Task Execution (high weight — moves work forward) ──────────
	{
		category: 'execution',
		weight: 15,
		icon: '⚡',
		label: 'Execute Pending Work',
		prompt: 'Discover and execute pending work: 1) Check workflow status for pending tasks, 2) Check CI pipeline for queued runs, 3) Look for stale tasks and clean them, 4) If tasks exist, execute the highest-priority one immediately, 5) Verify the result. Report what was accomplished.',
	},
	{
		category: 'execution',
		weight: 14,
		icon: '🔄',
		label: 'Workflow Maintenance',
		prompt: 'Execute workflow maintenance: 1) Check task queue status, 2) Cleanup stale tasks older than 4 hours, 3) Enforce completion rules on overdue tasks, 4) Discover new work from project boards, 5) Report task counts by state (pending/active/completed/stale).',
	},
	// ─── Security (high weight — critical for stability) ────────────
	{
		category: 'security',
		weight: 14,
		icon: '🔒',
		label: 'Security Posture Check',
		prompt: 'Assess security posture: 1) Run security audit via ActionGuard validation, 2) Check for PII in recent changes, 3) Verify SDK source guard is blocking untrusted packages, 4) Check for any 0.0.0.0 bindings in the codebase, 5) Verify all network bindings use 127.0.0.1. Report security score and any findings.',
	},
	// ─── Infrastructure (medium weight — keeps things running) ──────
	{
		category: 'infrastructure',
		weight: 12,
		icon: '☸️',
		label: 'Infrastructure Check',
		prompt: 'Verify infrastructure health: 1) Check Kubernetes cluster status — all pods, deployments, services, 2) Verify Docker containers are running, 3) Check Ollama model availability and response times, 4) Verify ChromaDB vector store is healthy, 5) Check service monitor for any down services. Auto-restart anything that is down.',
	},
	{
		category: 'infrastructure',
		weight: 11,
		icon: '🖥️',
		label: 'GPU Optimization',
		prompt: 'Optimize GPU utilization: 1) Check both RTX 5070 Ti GPUs for VRAM usage, 2) Verify SLATE models are loaded (slate-coder on GPU 0, slate-fast on GPU 1, slate-planner on GPU 0), 3) Check for VRAM fragmentation, 4) Run a quick inference test on each model, 5) Report tok/s performance vs baselines (~100 tok/s coder, ~308 tok/s fast, ~154 tok/s planner).',
	},
	// ─── CI/CD (medium weight — keeps pipeline healthy) ─────────────
	{
		category: 'cicd',
		weight: 10,
		icon: '🚀',
		label: 'CI/CD Pipeline Check',
		prompt: 'Check CI/CD pipeline health: 1) Verify self-hosted runner is online and idle, 2) Check for in-progress or queued workflow runs, 3) Look at recent run conclusions (pass/fail), 4) If runner is idle and work is pending, dispatch the ci.yml workflow, 5) Report pipeline status summary.',
	},
	// ─── Alignment (lower weight — strategic) ──────────────────────
	{
		category: 'alignment',
		weight: 8,
		icon: '🎯',
		label: 'Alignment Assessment',
		prompt: 'Assess system alignment: 1) Check current dev stage, 2) Verify roadmap alignment — are tasks aligned with the active stage?, 3) Check spec processing status, 4) Verify FORGE.md for pending teammate handoffs, 5) Check learning progress. Report alignment score and recommend next actions.',
	},
	{
		category: 'alignment',
		weight: 7,
		icon: '📊',
		label: 'Analytics Review',
		prompt: 'Review system analytics: 1) Check token usage across all providers, 2) Report cost breakdown (Ollama=$0.00, cloud providers tracked), 3) Check benchmark baselines for any regressions, 4) Verify the token ledger is being written correctly, 5) Report any cost anomalies or unusually high usage.',
	},
];

/**
 * Generate an auto-pilot super prompt for ultra-short input.
 * Uses weighted random selection biased toward stability operations.
 * The `charHint` can influence selection — e.g. 'g' biases toward GPU, 'c' toward CI.
 */
export function generateAutoPilotPrompt(charHint: string): AutoPilotMission {
	const lower = charHint.toLowerCase().trim();

	// Character-biased selection: if the letter hints at a domain, bias toward it
	const charBiases: Record<string, string[]> = {
		'g': ['infrastructure'],   // g → GPU
		'c': ['cicd'],             // c → CI/CD
		'x': ['security'],        // x → security (X-ray)
		'e': ['execution'],       // e → execute
		't': ['execution'],       // t → tasks
		'a': ['alignment'],       // a → alignment
		'd': ['stability'],       // d → diagnostics
		'f': ['stability'],       // f → fix
		'i': ['infrastructure'],  // i → infrastructure
		'p': ['execution'],       // p → pending
		'w': ['execution'],       // w → work
		'q': ['stability'],       // q → quality
		'z': ['stability'],       // z → zero errors
		'v': ['infrastructure'],  // v → verify
		'n': ['stability'],       // n → now/next
		'o': ['infrastructure'],  // o → optimize
		'l': ['alignment'],       // l → learn
		'm': ['stability'],       // m → maintain
		'j': ['stability'],       // j → just go
		'u': ['stability'],       // u → update
		'y': ['stability'],       // y → yes/go
	};

	// Build weighted pool
	let pool = [...AUTO_PILOT_MISSIONS];

	// If char has a bias, triple the weight of matching categories
	const biasCategories = charBiases[lower[0]] ?? [];
	if (biasCategories.length > 0) {
		pool = pool.map(m => ({
			...m,
			weight: biasCategories.includes(m.category) ? m.weight * 3 : m.weight,
		}));
	}

	// Weighted random selection
	const totalWeight = pool.reduce((sum, m) => sum + m.weight, 0);
	let rand = Math.random() * totalWeight;
	for (const mission of pool) {
		rand -= mission.weight;
		if (rand <= 0) {
			return mission;
		}
	}

	// Fallback: first mission (stability scan)
	return pool[0];
}

/**
 * Format the auto-pilot activation banner shown to the user.
 */
export function formatAutoPilotBanner(mission: AutoPilotMission, originalInput: string): string {
	return [
		`${mission.icon} **Auto-Pilot Activated** — "${originalInput}" → **${mission.label}**`,
		`> *SLATE detected ultra-short input and launched a stability mission.*`,
		`> *Category: ${mission.category} | System will auto-execute and report results.*`,
		'',
		'---',
		'',
	].join('\n');
}

/**
 * Autocorrect engine — fixes common typos and misspellings of SLATE terms.
 * Returns the corrected string and a list of corrections made.
 */
export function autocorrect(input: string): { corrected: string; corrections: string[] } {
	const corrections: string[] = [];
	let corrected = input;

	// Common SLATE typos → corrections
	const typoMap: Record<string, string> = {
		'stauts': 'status',
		'satus': 'status',
		'statsu': 'status',
		'staus': 'status',
		'staes': 'status',
		'stts': 'status',
		'sttaus': 'status',
		'helath': 'health',
		'heatlh': 'health',
		'healh': 'health',
		'helth': 'health',
		'emchmark': 'benchmark',
		'becnhmark': 'benchmark',
		'bnechmark': 'benchmark',
		'benchamrk': 'benchmark',
		'bencmark': 'benchmark',
		'benchmrk': 'benchmark',
		'deply': 'deploy',
		'delpoy': 'deploy',
		'depoly': 'deploy',
		'deploye': 'deploy',
		'dpeloy': 'deploy',
		'debgu': 'debug',
		'deubg': 'debug',
		'dbug': 'debug',
		'dubeg': 'debug',
		'securty': 'security',
		'secruity': 'security',
		'secuirty': 'security',
		'securiy': 'security',
		'servics': 'services',
		'serivces': 'services',
		'servcies': 'services',
		'servces': 'services',
		'sevices': 'services',
		'worklfow': 'workflow',
		'wrokflow': 'workflow',
		'worflow': 'workflow',
		'wokflow': 'workflow',
		'workfow': 'workflow',
		'kuberntes': 'kubernetes',
		'kuberneets': 'kubernetes',
		'kuberentes': 'kubernetes',
		'kuberntees': 'kubernetes',
		'kubenetes': 'kubernetes',
		'kubneretes': 'kubernetes',
		'dokcer': 'docker',
		'dcoker': 'docker',
		'doker': 'docker',
		'dockre': 'docker',
		'hardwrae': 'hardware',
		'hardare': 'hardware',
		'hardwar': 'hardware',
		'hadware': 'hardware',
		'runenr': 'runner',
		'rnuner': 'runner',
		'runer': 'runner',
		'rnner': 'runner',
		'agetns': 'agents',
		'agnet': 'agent',
		'agnets': 'agents',
		'agentes': 'agents',
		'orchstrator': 'orchestrator',
		'orchsetrator': 'orchestrator',
		'orhcestrator': 'orchestrator',
		'orchestartor': 'orchestrator',
		'optmize': 'optimize',
		'optimze': 'optimize',
		'optimeize': 'optimize',
		'optimzie': 'optimize',
		'anlayze': 'analyze',
		'anaylze': 'analyze',
		'analzye': 'analyze',
		'anlyze': 'analyze',
		'diagnsoe': 'diagnose',
		'diagnoes': 'diagnose',
		'diagnse': 'diagnose',
		'diagnoze': 'diagnose',
		// Common SLATE-specific misspellings
		'olama': 'ollama',
		'ollam': 'ollama',
		'olamma': 'ollama',
		'chomadb': 'chromadb',
		'chromdb': 'chromadb',
		'chrmadb': 'chromadb',
		'chroamdb': 'chromadb',
		'slaet': 'slate',
		'slat': 'slate',
		'slae': 'slate',
		'salte': 'slate',
	};

	// Apply typo corrections (case-insensitive word boundary matching)
	const sortedTypos = Object.entries(typoMap).sort((a, b) => b[0].length - a[0].length);
	for (const [typo, fix] of sortedTypos) {
		const regex = new RegExp(`\\b${escapeRegex(typo)}\\b`, 'gi');
		if (regex.test(corrected)) {
			const before = corrected;
			corrected = corrected.replace(regex, fix);
			if (before !== corrected) {
				corrections.push(`Autocorrect: "${typo}" → "${fix}"`);
			}
		}
	}

	// Fuzzy matching for words that are close to SLATE terms but not exact typos
	const slateTerms = [
		'status', 'health', 'benchmark', 'deploy', 'debug', 'security',
		'services', 'workflow', 'kubernetes', 'docker', 'hardware', 'runner',
		'agents', 'orchestrator', 'optimize', 'analyze', 'diagnose', 'ollama',
		'chromadb', 'slate', 'gpu', 'vram', 'inference', 'autonomous',
	];

	const words = corrected.split(/\s+/);
	const fixedWords = words.map(word => {
		const lowerWord = word.toLowerCase();
		// Skip short words, numbers, and already-correct terms
		if (lowerWord.length < 4 || /^\d+$/.test(lowerWord) || slateTerms.includes(lowerWord)) {
			return word;
		}
		// Check Levenshtein distance to known terms
		for (const term of slateTerms) {
			const dist = levenshteinDistance(lowerWord, term);
			// Allow correction if distance is 1-2 and the word is similar length
			if (dist > 0 && dist <= 2 && Math.abs(lowerWord.length - term.length) <= 2) {
				corrections.push(`Fuzzy fix: "${word}" → "${term}"`);
				return term;
			}
		}
		return word;
	});

	corrected = fixedWords.join(' ');

	return { corrected, corrections };
}
