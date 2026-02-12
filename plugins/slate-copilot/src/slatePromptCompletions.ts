// Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Create SLATE IntelliSense providers — CompletionItemProvider for editor, InlineCompletionItemProvider for suggestions
/**
 * SLATE Prompt Completions & IntelliSense
 * ========================================
 * Provides IntelliSense completions across VS Code:
 *
 *   1. CompletionItemProvider — Traditional autocomplete in Python/YAML/Markdown
 *      files for SLATE modules, CLI flags, model names, agent identifiers
 *
 *   2. InlineCompletionItemProvider — Ghost text suggestions in Python files
 *      for SLATE patterns (imports, CLI commands, config entries)
 *
 *   3. Comment-triggered completions — Type "# SLATE:" or "# slate:" to get
 *      SLATE-aware code suggestions with full module documentation
 *
 * Together with slatePromptIntelligence.ts, this provides "IntelliSense
 * everywhere" — both in the code editor and the chat window.
 */

import * as vscode from 'vscode';
import { getSlateCompletions, type SlateCompletionItem } from './slatePromptIntelligence';

// ─── CompletionItemProvider (Ctrl+Space autocomplete) ─────────────────────

export class SlateCompletionProvider implements vscode.CompletionItemProvider, vscode.Disposable {
	private _disposables: vscode.Disposable[] = [];

	public activate(context: vscode.ExtensionContext): void {
		// Python files — SLATE module completions
		this._disposables.push(
			vscode.languages.registerCompletionItemProvider(
				{ language: 'python', scheme: 'file' },
				this,
				'.', '/', '-', '_'  // Trigger characters
			)
		);

		// YAML files — SLATE workflow completions
		this._disposables.push(
			vscode.languages.registerCompletionItemProvider(
				{ language: 'yaml', scheme: 'file' },
				this,
				':', '-', ' '
			)
		);

		// Markdown files — SLATE reference completions
		this._disposables.push(
			vscode.languages.registerCompletionItemProvider(
				{ language: 'markdown', scheme: 'file' },
				this,
				'/', '@', '#'
			)
		);

		// PowerShell files — SLATE CLI completions
		this._disposables.push(
			vscode.languages.registerCompletionItemProvider(
				{ language: 'powershell', scheme: 'file' },
				this,
				' ', '-', '/'
			)
		);

		console.log('[SLATE] Completion providers registered');
	}

	provideCompletionItems(
		document: vscode.TextDocument,
		position: vscode.Position,
		_token: vscode.CancellationToken,
		_context: vscode.CompletionContext
	): vscode.CompletionItem[] | undefined {
		const lineText = document.lineAt(position).text;
		const linePrefix = lineText.substring(0, position.character);

		// ─── Python: import completions ────────────────────────────────
		if (document.languageId === 'python') {
			return this._getPythonCompletions(linePrefix, position);
		}

		// ─── YAML: workflow completions ────────────────────────────────
		if (document.languageId === 'yaml') {
			return this._getYamlCompletions(linePrefix, position);
		}

		// ─── Markdown: SLATE references ────────────────────────────────
		if (document.languageId === 'markdown') {
			return this._getMarkdownCompletions(linePrefix, position);
		}

		// ─── PowerShell: CLI completions ───────────────────────────────
		if (document.languageId === 'powershell') {
			return this._getPowerShellCompletions(linePrefix, position);
		}

		return undefined;
	}

	private _getPythonCompletions(linePrefix: string, position: vscode.Position): vscode.CompletionItem[] {
		const items: vscode.CompletionItem[] = [];

		// "from slate." or "import slate."
		if (/(?:from|import)\s+slate\.?\w*$/.test(linePrefix)) {
			const prefix = linePrefix.match(/slate\.?(\w*)$/)?.[1] ?? '';
			const slateItems = getSlateCompletions(prefix);
			for (const item of slateItems) {
				if (item.kind === 'command') {
					const ci = new vscode.CompletionItem(item.label, vscode.CompletionItemKind.Module);
					ci.detail = `slate.${item.label} — ${item.detail}`;
					ci.documentation = new vscode.MarkdownString(`**${item.detail}**\n\n${item.documentation}`);
					ci.insertText = item.insertText;
					ci.sortText = '0' + item.label;  // Sort SLATE modules first
					items.push(ci);
				}
			}
		}

		// "# SLATE:" comment trigger — suggest common patterns
		if (/^\s*#\s*(?:SLATE|slate)[:\s]/.test(linePrefix)) {
			items.push(...this._getCommentCompletions());
		}

		// SLATE model names in strings
		if (/['"]slate-\w*$/.test(linePrefix)) {
			const models: Array<{ name: string; desc: string }> = [
				{ name: 'slate-coder', desc: '12B code generation (mistral-nemo, GPU 0, ~100 tok/s)' },
				{ name: 'slate-fast', desc: '3B classification/summary (llama3.2, GPU 1, ~308 tok/s)' },
				{ name: 'slate-planner', desc: '7B planning/analysis (mistral, GPU 0, ~154 tok/s)' },
			];
			for (const model of models) {
				const ci = new vscode.CompletionItem(model.name, vscode.CompletionItemKind.Value);
				ci.detail = model.desc;
				ci.documentation = new vscode.MarkdownString(`**${model.name}**\n\n${model.desc}`);
				items.push(ci);
			}
		}

		// CLI flags after slate/*.py
		if (/slate\/\w+\.py\s+--?\w*$/.test(linePrefix)) {
			const prefix = linePrefix.match(/--?(\w*)$/)?.[1] ?? '';
			const slateItems = getSlateCompletions(prefix ? `--${prefix}` : '--');
			for (const item of slateItems) {
				if (item.kind === 'protocol') {
					const ci = new vscode.CompletionItem(item.label, vscode.CompletionItemKind.Property);
					ci.detail = item.detail;
					items.push(ci);
				}
			}
		}

		// Agent names in strings
		if (/['"](?:ALPHA|BETA|GAMMA|DELTA|COPILOT|ANTIGRAVITY|CLAUDE)\w*$/.test(linePrefix.toUpperCase())) {
			const agents = [
				{ name: 'ALPHA', desc: 'Coding agent — implement, build, fix' },
				{ name: 'BETA', desc: 'Testing agent — test, validate, verify' },
				{ name: 'GAMMA', desc: 'Planning agent — analyze, plan, research' },
				{ name: 'DELTA', desc: 'Integration agent — MCP, SDK, bridge' },
				{ name: 'COPILOT', desc: 'Full orchestration agent' },
				{ name: 'COPILOT_CHAT', desc: 'Interactive chat participant' },
				{ name: 'ANTIGRAVITY', desc: 'Primary developer (Google AI Ultra)' },
				{ name: 'CLAUDECODE', desc: 'Inference + collaboration (Claude Opus 4.6)' },
			];
			for (const agent of agents) {
				const ci = new vscode.CompletionItem(agent.name, vscode.CompletionItemKind.EnumMember);
				ci.detail = agent.desc;
				items.push(ci);
			}
		}

		return items;
	}

	private _getYamlCompletions(linePrefix: string, _position: vscode.Position): vscode.CompletionItem[] {
		const items: vscode.CompletionItem[] = [];

		// Workflow YAML — runs-on labels
		if (/runs-on:\s*\[?\s*[\w,-]*$/.test(linePrefix)) {
			const labels = ['self-hosted', 'Windows', 'X64', 'slate', 'gpu', 'cuda', 'gpu-2', 'blackwell'];
			for (const label of labels) {
				const ci = new vscode.CompletionItem(label, vscode.CompletionItemKind.Value);
				ci.detail = 'SLATE runner label';
				items.push(ci);
			}
		}

		// Workflow names
		if (/workflow[s_]?.*:\s*['"]?\w*$/.test(linePrefix)) {
			const workflows = [
				'ci.yml', 'cd.yml', 'slate.yml', 'pr.yml', 'nightly.yml',
				'agentic.yml', 'docker.yml', 'k8s.yml', 'codeql.yml',
				'docs.yml', 'fork-validation.yml', 'contributor-pr.yml', 'release.yml',
			];
			for (const wf of workflows) {
				const ci = new vscode.CompletionItem(wf, vscode.CompletionItemKind.File);
				ci.detail = 'SLATE workflow';
				items.push(ci);
			}
		}

		// K8s namespace
		if (/namespace:\s*\w*$/.test(linePrefix)) {
			const ci = new vscode.CompletionItem('slate', vscode.CompletionItemKind.Value);
			ci.detail = 'SLATE Kubernetes namespace';
			items.push(ci);
		}

		// K8s port numbers
		if (/port:\s*\d*$/.test(linePrefix)) {
			const ports = [
				{ port: '8080', desc: 'Dashboard' },
				{ port: '8081', desc: 'Agent Router' },
				{ port: '8082', desc: 'Autonomous Loop' },
				{ port: '8083', desc: 'Copilot Bridge' },
				{ port: '8084', desc: 'Workflow Manager' },
				{ port: '8085', desc: 'Instruction Controller' },
				{ port: '9090', desc: 'Prometheus Metrics' },
				{ port: '11434', desc: 'Ollama LLM' },
				{ port: '8000', desc: 'ChromaDB' },
			];
			for (const p of ports) {
				const ci = new vscode.CompletionItem(p.port, vscode.CompletionItemKind.Value);
				ci.detail = `SLATE: ${p.desc}`;
				items.push(ci);
			}
		}

		return items;
	}

	private _getMarkdownCompletions(linePrefix: string, _position: vscode.Position): vscode.CompletionItem[] {
		const items: vscode.CompletionItem[] = [];

		// @slate references
		if (/@slate\s*\/?\w*$/.test(linePrefix)) {
			const commands = [
				'status', 'run', 'debug', 'deploy', 'agents', 'security',
				'benchmark', 'hardware', 'runner', 'ci', 'roadmap', 'forge',
				'prompts', 'pr', 'issues', 'git', 'tests', 'scan', 'specs',
				'context', 'stage', 'guidance', 'learn', 'help',
			];
			for (const cmd of commands) {
				const ci = new vscode.CompletionItem(`/${cmd}`, vscode.CompletionItemKind.Method);
				ci.detail = `@slate /${cmd}`;
				ci.insertText = `/${cmd}`;
				items.push(ci);
			}
		}

		// # Modified: timestamp
		if (/^#\s*Modified:\s*$/.test(linePrefix)) {
			const ci = new vscode.CompletionItem(
				new Date().toISOString().replace(/\.\d+Z/, 'Z'),
				vscode.CompletionItemKind.Snippet
			);
			ci.detail = 'Current ISO timestamp';
			ci.insertText = new vscode.SnippetString(
				`${new Date().toISOString().replace(/\.\d+Z/, 'Z')} | Author: COPILOT | Change: \${1:description}`
			);
			items.push(ci);
		}

		return items;
	}

	private _getPowerShellCompletions(linePrefix: string, _position: vscode.Position): vscode.CompletionItem[] {
		const items: vscode.CompletionItem[] = [];

		// SLATE Python scripts
		if (/slate\/\w*$/.test(linePrefix) || /slate\\\w*$/.test(linePrefix)) {
			const scripts = [
				'slate_status.py', 'slate_runtime.py', 'slate_hardware_optimizer.py',
				'slate_gpu_manager.py', 'slate_runner_manager.py', 'slate_orchestrator.py',
				'slate_workflow_manager.py', 'slate_benchmark.py', 'slate_k8s_deploy.py',
				'slate_chromadb.py', 'adaptive_instructions.py', 'slate_alignment.py',
				'slate_analytics.py', 'slate_model_trainer.py', 'ml_orchestrator.py',
				'unified_ai_backend.py', 'action_guard.py', 'deep_magic_integrator.py',
				'slate_unified_autonomous.py', 'copilot_slate_runner.py',
				'integrated_autonomous_loop.py', 'copilot_dispatch.py',
			];
			const prefix = linePrefix.match(/(?:slate[/\\])(\w*)$/)?.[1]?.toLowerCase() ?? '';
			for (const script of scripts) {
				if (script.toLowerCase().includes(prefix)) {
					const ci = new vscode.CompletionItem(script, vscode.CompletionItemKind.File);
					ci.detail = 'SLATE module';
					items.push(ci);
				}
			}
		}

		return items;
	}

	private _getCommentCompletions(): vscode.CompletionItem[] {
		const items: vscode.CompletionItem[] = [];
		const snippets = [
			{
				label: 'SLATE: Modified timestamp',
				insertText: `Modified: ${new Date().toISOString().replace(/\.\d+Z/, 'Z')} | Author: COPILOT | Change: \${1:description}`,
				detail: 'Code edit timestamp',
			},
			{
				label: 'SLATE: Import unified backend',
				insertText: 'from slate.unified_ai_backend import UnifiedAIBackend',
				detail: 'AI inference import',
			},
			{
				label: 'SLATE: Import token counter',
				insertText: 'from slate.token_counter import TokenCounter',
				detail: 'Token metering import',
			},
			{
				label: 'SLATE: Import action guard',
				insertText: 'from slate.action_guard import ActionGuard',
				detail: 'Security guard import',
			},
			{
				label: 'SLATE: Encoding guard',
				insertText: "open(filepath, 'r', encoding='utf-8')",
				detail: 'Windows-safe file open',
			},
			{
				label: 'SLATE: Network binding',
				insertText: "host='127.0.0.1'  # SLATE: LOCAL ONLY — never 0.0.0.0",
				detail: 'Safe network binding',
			},
			{
				label: 'SLATE: Subprocess with timeout',
				insertText: "subprocess.run(cmd, capture_output=True, text=True, timeout=${1:30})",
				detail: 'Safe subprocess call',
			},
			{
				label: 'SLATE: Dict safe access',
				insertText: "data.get('${1:key}', ${2:default})",
				detail: 'Safe dict access on external data',
			},
		];

		for (const snippet of snippets) {
			const ci = new vscode.CompletionItem(snippet.label, vscode.CompletionItemKind.Snippet);
			ci.insertText = new vscode.SnippetString(snippet.insertText);
			ci.detail = snippet.detail;
			ci.documentation = new vscode.MarkdownString(`SLATE pattern: ${snippet.detail}`);
			items.push(ci);
		}

		return items;
	}

	dispose(): void {
		this._disposables.forEach(d => d.dispose());
	}
}

// ─── InlineCompletionItemProvider (Ghost text suggestions) ─────────────────

export class SlateInlineCompletionProvider implements vscode.InlineCompletionItemProvider, vscode.Disposable {
	private _disposables: vscode.Disposable[] = [];

	public activate(context: vscode.ExtensionContext): void {
		this._disposables.push(
			vscode.languages.registerInlineCompletionItemProvider(
				[
					{ language: 'python', scheme: 'file' },
					{ language: 'yaml', scheme: 'file' },
					{ language: 'powershell', scheme: 'file' },
				],
				this
			)
		);

		console.log('[SLATE] Inline completion provider registered');
	}

	provideInlineCompletionItems(
		document: vscode.TextDocument,
		position: vscode.Position,
		context: vscode.InlineCompletionContext,
		_token: vscode.CancellationToken
	): vscode.InlineCompletionItem[] | undefined {
		// Only trigger on explicit invocation or after specific patterns
		if (context.triggerKind === vscode.InlineCompletionTriggerKind.Automatic) {
			return this._getAutomaticCompletions(document, position);
		}

		return this._getExplicitCompletions(document, position);
	}

	private _getAutomaticCompletions(
		document: vscode.TextDocument,
		position: vscode.Position
	): vscode.InlineCompletionItem[] | undefined {
		const lineText = document.lineAt(position).text;
		const linePrefix = lineText.substring(0, position.character);

		// ─── Python auto-completions ──────────────────────────────────
		if (document.languageId === 'python') {
			// Complete "# Modified: " with timestamp
			if (/^(\s*)# Modified:\s*$/.test(linePrefix)) {
				const indent = linePrefix.match(/^(\s*)/)?.[1] ?? '';
				return [new vscode.InlineCompletionItem(
					`${new Date().toISOString().replace(/\.\d+Z/, 'Z')} | Author: COPILOT | Change: `,
					new vscode.Range(position, position)
				)];
			}

			// Complete "from slate import" patterns
			if (/^from slate\.$/.test(linePrefix.trim())) {
				return [
					new vscode.InlineCompletionItem(
						'unified_ai_backend import UnifiedAIBackend',
						new vscode.Range(position, position)
					),
				];
			}

			// Complete "encoding=" pattern
			if (/open\([^)]*$/.test(linePrefix) && !linePrefix.includes('encoding')) {
				// Check if the line seems to already have the full open() call
				if (linePrefix.endsWith(', ')) {
					return [new vscode.InlineCompletionItem(
						"encoding='utf-8')",
						new vscode.Range(position, position)
					)];
				}
			}

			// Complete "host=" pattern
			if (/host\s*=\s*['"]?$/.test(linePrefix)) {
				return [new vscode.InlineCompletionItem(
					"'127.0.0.1'  # SLATE: LOCAL ONLY",
					new vscode.Range(position, position)
				)];
			}

			// Complete timeout parameter suggestion
			if (/subprocess\.run\([^)]*$/.test(linePrefix) && !linePrefix.includes('timeout')) {
				if (linePrefix.endsWith(', ')) {
					return [new vscode.InlineCompletionItem(
						'timeout=30)',
						new vscode.Range(position, position)
					)];
				}
			}
		}

		// ─── YAML auto-completions ────────────────────────────────────
		if (document.languageId === 'yaml') {
			// Complete runs-on
			if (/^\s*runs-on:\s*$/.test(linePrefix)) {
				return [new vscode.InlineCompletionItem(
					'[self-hosted, slate]',
					new vscode.Range(position, position)
				)];
			}

			// Complete shell
			if (/^\s*shell:\s*$/.test(linePrefix)) {
				return [new vscode.InlineCompletionItem(
					'powershell',
					new vscode.Range(position, position)
				)];
			}

			// Complete namespace
			if (/^\s*namespace:\s*$/.test(linePrefix)) {
				return [new vscode.InlineCompletionItem(
					'slate',
					new vscode.Range(position, position)
				)];
			}
		}

		return undefined;
	}

	private _getExplicitCompletions(
		document: vscode.TextDocument,
		position: vscode.Position
	): vscode.InlineCompletionItem[] | undefined {
		const lineText = document.lineAt(position).text;
		const linePrefix = lineText.substring(0, position.character);

		// On explicit trigger (Ctrl+Shift+Space or similar), provide fuller suggestions
		if (document.languageId === 'python') {
			// If in a SLATE file context, suggest common patterns
			const filePath = document.uri.fsPath;
			if (filePath.includes('slate') || filePath.includes('tests')) {
				const prefix = linePrefix.trimStart();

				// Empty line after import section
				if (prefix === '' && position.line > 0) {
					const prevLine = document.lineAt(position.line - 1).text;
					if (/^(from|import)\s/.test(prevLine.trim())) {
						return [new vscode.InlineCompletionItem(
							"# Modified: " + new Date().toISOString().replace(/\.\d+Z/, 'Z') + " | Author: COPILOT | Change: ",
							new vscode.Range(position, position)
						)];
					}
				}
			}
		}

		return undefined;
	}

	dispose(): void {
		this._disposables.forEach(d => d.dispose());
	}
}

// ─── Chat Prompt QuickPick Command ────────────────────────────────────────

/**
 * Register a command that shows a QuickPick with prompt suggestions.
 * Users can invoke this from the command palette or keyboard shortcut
 * to get SLATE-optimized prompts injected into the chat.
 */
export function registerPromptQuickPick(context: vscode.ExtensionContext): void {
	context.subscriptions.push(
		vscode.commands.registerCommand('slate.promptSuggestions', async () => {
			const templates = [
				{ label: '$(zap) Status Check', description: 'Full system health + auto-fix', detail: 'Run comprehensive system health check and auto-fix any issues', prompt: '@slate Run a comprehensive system health check: verify all 11 integrations, GPU status, services, and task queue. Auto-fix any issues found.' },
				{ label: '$(tools) Fix Everything', description: 'Deep diagnose + auto-repair all layers', detail: 'Run deep diagnostics on every system layer', prompt: '@slate Run deep diagnostics on every system layer, fix all issues found, verify repairs. Report BEFORE→AFTER.' },
				{ label: '$(rocket) Deploy Services', description: 'Start all services immediately', detail: 'Bring all SLATE services online', prompt: '@slate /deploy Start all SLATE services immediately. Verify each service is healthy.' },
				{ label: '$(flame) GPU Optimize', description: 'Optimize dual-GPU + preload models', detail: 'Full GPU optimization', prompt: '@slate /hardware Optimize GPUs, preload SLATE models to VRAM, configure dual-GPU load balancing.' },
				{ label: '$(play) Execute Work', description: 'Discover tasks + delegate + execute', detail: 'Full work pipeline', prompt: '@slate /agents Discover all pending work, classify each task, delegate to appropriate subagents, execute immediately.' },
				{ label: '$(shield) Security Audit', description: 'Full security scan + auto-remediate', detail: 'Security audit with auto-fix', prompt: '@slate /security Execute full security audit: ActionGuard, PII scanner, SDK guard, dependency check. Auto-remediate findings.' },
				{ label: '$(beaker) Benchmarks', description: 'Run performance benchmarks', detail: 'Full benchmark suite', prompt: '@slate /benchmark Execute full benchmark suite: GPU inference, concurrent streams, CPU, memory, disk. Compare against baselines.' },
				{ label: '$(git-branch) Git Status', description: 'Repository state overview', detail: 'Git status summary', prompt: '@slate /git Show git state: current branch, uncommitted changes, recent commits, CI status.' },
				{ label: '$(issues) Open Issues', description: 'List GitHub issues', detail: 'Issue tracker', prompt: '@slate /issues List all open GitHub issues with labels, assignees, and age.' },
				{ label: '$(git-pull-request) Pull Requests', description: 'List PRs with CI status', detail: 'PR manager', prompt: '@slate /pr List all open pull requests with CI status, review state, and age.' },
				{ label: '$(symbol-ruler) Full Protocol', description: 'Complete SLATE protocol run', detail: 'All 8 layers checked and optimized', prompt: '@slate /run Execute the complete SLATE protocol: health → GPU → services → agents → tasks → security → verify. Fix everything found.' },
				{ label: '$(notebook) Morning Boot', description: 'Start-of-day protocol', detail: 'Morning initialization', prompt: '@slate Good morning — run full protocol: start services, check health, optimize GPU, discover tasks, show what needs doing today.' },
				{ label: '$(clock) End of Day', description: 'Wrap-up protocol', detail: 'End-of-day cleanup', prompt: '@slate End of day — cleanup stale tasks, enforce completion rules, sync FORGE.md, show summary of work done.' },
				{ label: '$(compass) Roadmap', description: 'Roadmap alignment check', detail: 'Dev stage + spec alignment', prompt: '@slate /roadmap Assess roadmap alignment: current dev stage, spec status, task-to-roadmap mapping. Identify and fix misalignments.' },
				{ label: '$(megaphone) Forge Log', description: 'Team collaboration log', detail: 'FORGE.md updates', prompt: '@slate /forge Read the FORGE.md collaborative log — show recent entries, active agents, pending handoffs.' },
				{ label: '$(wand) Next Task', description: 'Start highest-priority task', detail: 'Find and execute next task', prompt: '@slate Check roadmap, find the highest-priority unblocked task, analyze it, start implementation immediately.' },
				{ label: '$(server) Kubernetes', description: 'K8s cluster status', detail: 'Kubernetes overview', prompt: '@slate Check Kubernetes cluster status: pods, deployments, services in the slate namespace. Report health.' },
			];

			const selected = await vscode.window.showQuickPick(templates, {
				title: 'SLATE Prompt Intelligence — Super Prompts',
				placeHolder: 'Select a super prompt to send to @slate...',
				matchOnDescription: true,
				matchOnDetail: true,
			});

			if (selected) {
				// Insert into chat by invoking the chat
				await vscode.commands.executeCommand('workbench.action.chat.open', {
					query: selected.prompt,
				});
			}
		})
	);

	// Register keyboard shortcut command
	context.subscriptions.push(
		vscode.commands.registerCommand('slate.quickPrompt', async () => {
			// Show input box for quick prompt with amplification preview
			const input = await vscode.window.showInputBox({
				title: 'SLATE Quick Prompt',
				placeHolder: 'Type a quick prompt (abbreviations OK: s=status, fx=fix, b=benchmark)...',
				prompt: 'Shortcuts: s, ss, hw, gp, dn, fx, b, r, rn, ci, sc, tk, ag, k, pr, gs, tt, ?, h',
			});

			if (input) {
				// Import amplifier inline to avoid circular deps
				const { amplifyPrompt } = await import('./slatePromptIntelligence');
				const result = amplifyPrompt(input);
				const prompt = result.changes.length > 0 ? result.amplified : input;
				await vscode.commands.executeCommand('workbench.action.chat.open', {
					query: `@slate ${prompt}`,
				});
			}
		})
	);

	console.log('[SLATE] Prompt QuickPick commands registered');
}
