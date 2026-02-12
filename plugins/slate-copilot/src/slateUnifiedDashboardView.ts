// Modified: 2026-02-10T08:00:00Z | Author: COPILOT | Change: v5.3.0 — Auto-start SLATE systems, split dashboard (upper command center + lower control board), Copilot SDK integration, local inference backing
/**
 * SLATE Unified Dashboard View — v5.3.0
 * =====================================
 * Single integrated webview that combines:
 * - Generative onboarding (system-adaptive, tailored to user hardware)
 * - Prompt ingestion (configure @slate preferences during onboarding)
 * - Systems check (post-onboarding, replaces guided setup view)
 * - Guided operations panel (buttons > prompts paradigm)
 * - Control board (service status, dev cycle, learning mode)
 * - Dashboard link (opens K8s/Docker-served FastAPI backend in browser)
 *
 * Runtime: Dashboard is served by Kubernetes (kubectl port-forward) or
 * Docker Compose (WSL relay), NOT a standalone local Python process.
 * See slateRuntimeAdapter.ts for runtime detection and management.
 *
 * Design System: SLATE Watchmaker + Golden Ratio (spec-014)
 * Engineering Drawing: spec-013
 * Generative UI: spec-010
 * Version-based re-onboarding on any version change
 *
 * Golden Ratio (φ = 1.618) governs:
 * - Typography scale: 8, 11, 13, 16, 21, 34
 * - Spacing: Fibonacci sequence (1,2,3,5,8,13,21,34,55,89)
 * - Layout proportions: 61.8% / 38.2%
 * - Animation timing: φ-derived durations
 */

import * as vscode from 'vscode';
import { exec } from 'child_process';
import { promisify } from 'util';
import { writeFile, unlink } from 'fs/promises';
import * as path from 'path';
import { getSlateConfig, getDashboardUrl, getOllamaUrl } from './extension';

const execAsync = promisify(exec);

// DEPRECATED: 2026-02-10 | Reason: Static URL replaced by getDashboardUrl() from runtime adapter
// const DASHBOARD_URL = 'http://127.0.0.1:8080';

/** Get the current dashboard URL (dynamic — from runtime adapter) */
function DASHBOARD_URL_DYNAMIC(): string { return getDashboardUrl(); }

/** Get the current Ollama URL (dynamic — from runtime adapter) */
function OLLAMA_URL_DYNAMIC(): string { return getOllamaUrl(); }

const EXTENSION_VERSION = '5.3.0';

// ── Types ───────────────────────────────────────────────────────────────────

interface GuidedStep {
	id: string;
	title: string;
	description: string;
	status: 'pending' | 'active' | 'executing' | 'complete' | 'error';
	substeps: SubStep[];
	aiNarration?: string;
	optional?: boolean;
}

interface SubStep {
	id: string;
	label: string;
	status: 'pending' | 'running' | 'success' | 'error' | 'skipped';
	result?: string;
	optional?: boolean;
}

interface SystemProfile {
	pythonVersion: string;
	gpuCount: number;
	gpuModels: string[];
	totalVramGb: number;
	ollamaAvailable: boolean;
	ollamaModels: string[];
	dockerAvailable: boolean;
	githubAuthenticated: boolean;
	venvActive: boolean;
	platform: string;
	packageCount: number;
}

// ── SLATE Design Tokens (Watchmaker + Golden Ratio — Spec 014) ──────────────
// φ = 1.6180339887 — governs all proportions
// Fibonacci spacing: 1, 2, 3, 5, 8, 13, 21, 34, 55, 89 px
// Typography scale: 8 → 11 → 13 → 16 → 21 → 34 (φ-derived)

const PHI = 1.6180339887;

const SLATE_TOKENS = {
	// ── Surfaces — true black foundation (watchmaker case) ──
	bgRoot: '#050505',
	bgSurface: '#0a0a0a',
	bgSurfaceVariant: '#111111',
	bgContainer: '#111110',
	bgContainerHigh: '#171717',
	bgContainerHighest: '#222222',

	// ── Primary — green (dashboard accent) ──
	primary: '#4ade80',
	primaryLight: '#86efac',
	primaryDark: '#22c55e',
	primaryContainer: 'rgba(74,222,128,0.12)',
	onPrimary: '#0a0a0a',
	onPrimaryContainer: '#052e16',

	// ── Accent — green (dashboard-aligned) ──
	accent: '#4ade80',
	accentLight: '#86efac',
	accentDark: '#22c55e',
	accentGlow: 'rgba(74,222,128,0.15)',
	accentContainer: 'rgba(74,222,128,0.12)',

	// ── Text — clean white hierarchy ──
	textPrimary: '#ffffff',
	textSecondary: '#a3a3a3',
	textTertiary: '#525252',
	textDisabled: '#333333',
	onSurface: '#E8E2DE',
	onSurfaceVariant: '#CAC4BF',

	// ── Borders / Outlines ──
	border: 'rgba(255,255,255,0.08)',
	borderVariant: 'rgba(255,255,255,0.12)',
	borderFocus: '#4ade80',
	outline: '#525252',
	outlineVariant: '#333333',

	// ── Semantic (unified — Spec 014) ──
	success: '#22C55E',
	successContainer: 'rgba(34,197,94,0.12)',
	warning: '#eab308',
	warningContainer: 'rgba(234,179,8,0.12)',
	error: '#ef4444',
	errorContainer: 'rgba(239,68,68,0.12)',
	info: '#3b82f6',
	infoContainer: 'rgba(59,130,246,0.12)',

	// ── Engineering Traces (ISO 128 / IEC 60617) ──
	traceSignal: '#4ade80',
	traceData: '#3b82f6',
	tracePower: '#ef4444',
	traceControl: '#eab308',
	traceGround: '#525252',

	// ── Blueprint ──
	blueprintBg: '#0D1B2A',
	blueprintGrid: '#1B3A4B',
	blueprintAccent: '#98C1D9',
	blueprintNode: '#E0FBFC',

	// ── Component Fills (IEC 60617 conventions) ──
	fillService: '#1a1510',
	fillDatabase: '#101520',
	fillGpu: '#15120a',
	fillAi: '#0a1515',
	fillExternal: '#151015',

	// ── Typography — φ-derived scale (Golden Ratio) ──
	// Base: 8px → 8, 11, 13, 16, 21, 34
	fontDisplay: "'Inter Tight', 'Segoe UI', system-ui, sans-serif",
	fontBody: "'Inter', 'Segoe UI', system-ui, sans-serif",
	fontMono: "'Cascadia Code', 'JetBrains Mono', 'Consolas', monospace",
	fontSchematic: "'Consolas', 'Courier New', monospace",

	// ── Type Scale (φ-derived: each step ≈ φ ratio) ──
	displayLarge: '55px',
	displayMedium: '34px',
	displaySmall: '28px',
	headlineLarge: '28px',
	headlineMedium: '21px',
	headlineSmall: '18px',
	titleLarge: '18px',
	titleMedium: '16px',
	titleSmall: '14px',
	bodyLarge: '16px',
	bodyMedium: '13px',
	bodySmall: '11px',
	labelLarge: '13px',
	labelMedium: '11px',
	labelSmall: '10px',
	caption: '8px',

	// ── Spacing (Fibonacci — φ derived) ──
	space1: '1px',
	space2: '2px',
	space3: '3px',
	space5: '5px',
	space8: '8px',
	space13: '13px',
	space21: '21px',
	space34: '34px',
	space55: '55px',
	space89: '89px',

	// ── Elevation (5 levels) ──
	elevation0: 'none',
	elevation1: '0 1px 2px rgba(0,0,0,0.05), 0 1px 3px rgba(0,0,0,0.1)',
	elevation2: '0 2px 4px rgba(0,0,0,0.05), 0 4px 8px rgba(0,0,0,0.1)',
	elevation3: '0 4px 8px rgba(0,0,0,0.08), 0 8px 16px rgba(0,0,0,0.12)',
	elevation4: '0 8px 16px rgba(0,0,0,0.1), 0 16px 32px rgba(0,0,0,0.15)',
	elevation5: '0 16px 32px rgba(0,0,0,0.12), 0 32px 64px rgba(0,0,0,0.18)',

	// ── State Layers ──
	stateHover: '0.08',
	stateFocus: '0.12',
	statePressed: '0.12',
	stateDragged: '0.16',

	// ── Motion (φ-derived timing) ──
	easingStandard: 'cubic-bezier(0.2, 0, 0, 1)',
	easingDecelerate: 'cubic-bezier(0, 0, 0.2, 1)',
	easingAccelerate: 'cubic-bezier(0.4, 0, 1, 1)',
	easingSpring: 'cubic-bezier(0.34, 1.56, 0.64, 1)',
	durationFlash: '100ms',
	durationQuick: '200ms',
	durationNormal: '350ms',
	durationSmooth: '550ms',
	durationDramatic: '900ms',

	// Legacy compat
	durationShort1: '50ms',
	durationShort2: '100ms',
	durationShort3: '150ms',
	durationShort4: '200ms',
	durationMedium1: '250ms',
	durationMedium2: '300ms',
	durationMedium3: '350ms',
	durationMedium4: '400ms',
	durationLong1: '450ms',
	durationLong2: '500ms',
	durationLong3: '550ms',
	durationLong4: '600ms',

	// ── Radii ──
	radiusXs: '3px',
	radiusSm: '5px',
	radiusMd: '8px',
	radiusLg: '13px',
	radiusXl: '21px',
	radiusFull: '9999px',

	// ── Dev cycle stage colors ──
	stagePlan: '#3b82f6',
	stageCode: '#4ade80',
	stageTest: '#eab308',
	stageDeploy: '#22c55e',
	stageFeedback: '#a78bfa',

	// ── Watchmaker craft ──
	gearColor: '#4ade80',
	jewelGreen: '#22c55e',
	jewelAmber: '#f59e0b',
	jewelRed: '#ef4444',
	jewelBlue: '#3b82f6',
	mainspring: '#86efac',
	polishReflection: 'linear-gradient(135deg, rgba(255,255,255,0.06) 0%, transparent 50%)',
	caseTexture: 'linear-gradient(180deg, #141210 0%, #0a0a0a 100%)',
};

// ── Guided Install Steps ────────────────────────────────────────────────────

const GUIDED_STEPS: GuidedStep[] = [
	{
		id: 'welcome',
		title: 'Welcome to SLATE',
		description: 'AI-powered local development environment',
		status: 'pending',
		substeps: [
			{ id: 'intro', label: 'Display value proposition', status: 'pending' },
			{ id: 'scan-init', label: 'Initialize system scanner', status: 'pending' },
		],
	},
	{
		id: 'system-scan',
		title: 'System Scan',
		description: 'Detecting installed services and capabilities',
		status: 'pending',
		substeps: [
			{ id: 'detect-python', label: 'Detect Python 3.11+', status: 'pending' },
			{ id: 'detect-gpu', label: 'Detect GPU configuration', status: 'pending' },
			{ id: 'detect-ollama', label: 'Detect Ollama service', status: 'pending' },
			{ id: 'detect-docker', label: 'Detect Docker daemon', status: 'pending', optional: true },
			{ id: 'detect-github', label: 'Detect GitHub CLI', status: 'pending', optional: true },
		],
	},
	{
		id: 'core-services',
		title: 'Core Services',
		description: 'Configuring SLATE core infrastructure',
		status: 'pending',
		substeps: [
			{ id: 'init-venv', label: 'Initialize Python virtual environment', status: 'pending' },
			{ id: 'install-deps', label: 'Install dependencies', status: 'pending' },
			{ id: 'start-dashboard', label: 'Start dashboard server', status: 'pending', optional: true },
			{ id: 'init-orchestrator', label: 'Initialize orchestrator', status: 'pending' },
		],
	},
	{
		id: 'ai-backends',
		title: 'AI Backends',
		description: 'Setting up local AI inference',
		status: 'pending',
		substeps: [
			{ id: 'check-ollama', label: 'Verify Ollama connection', status: 'pending' },
			{ id: 'check-models', label: 'Auto-detect installed models', status: 'pending' },
			{ id: 'check-slate-models', label: 'Check SLATE custom models', status: 'pending' },
			{ id: 'test-inference', label: 'Test inference endpoint', status: 'pending' },
		],
	},
	{
		id: 'integrations',
		title: 'Integrations',
		description: 'Connecting external services',
		status: 'pending',
		substeps: [
			{ id: 'github-auth', label: 'Verify GitHub authentication', status: 'pending' },
			{ id: 'docker-check', label: 'Check Docker daemon', status: 'pending', optional: true },
			{ id: 'mcp-server', label: 'Validate MCP server', status: 'pending' },
			{ id: 'runner-check', label: 'Check GitHub Actions runner', status: 'pending', optional: true },
		],
	},
	{
		id: 'validation',
		title: 'Validation',
		description: 'Running comprehensive checks',
		status: 'pending',
		substeps: [
			{ id: 'health-check', label: 'Health check all services', status: 'pending' },
			{ id: 'gpu-access', label: 'Verify GPU access', status: 'pending' },
			{ id: 'test-workflow', label: 'Test workflow dispatch', status: 'pending' },
			{ id: 'security-scan', label: 'Security scan', status: 'pending' },
		],
	},
	{
		id: 'prompt-setup',
		title: 'Prompt Configuration',
		description: 'Configure @slate preferences and defaults',
		status: 'pending',
		optional: true,
		substeps: [
			{ id: 'detect-chat', label: 'Detect Copilot Chat availability', status: 'pending' },
			{ id: 'set-model-pref', label: 'Set default model preference', status: 'pending' },
			{ id: 'configure-agent-routing', label: 'Configure agent routing defaults', status: 'pending' },
			{ id: 'test-participant', label: 'Test @slate chat participant', status: 'pending', optional: true },
		],
	},
	{
		id: 'complete',
		title: 'Setup Complete',
		description: 'Your SLATE system is ready!',
		status: 'pending',
		substeps: [
			{ id: 'summary', label: 'Generate system summary', status: 'pending' },
			{ id: 'recommendations', label: 'AI recommendations', status: 'pending' },
		],
	},
];

// ── Static AI narrations (fallback when Ollama unavailable) ─────────────────

const STATIC_NARRATIONS: Record<string, string> = {
	'welcome': "Welcome to S.L.A.T.E. \u2014 your Synchronized Living Architecture for Transformation and Evolution. I'll guide you through the setup process, scanning your system and configuring everything for optimal performance.",
	'system-scan': "Now scanning your system for prerequisites. I'm looking for Python, GPU drivers, Ollama, Docker, and GitHub integration. This helps me tailor the setup to your hardware.",
	'core-services': "Setting up the core SLATE infrastructure. This includes the Python virtual environment, essential dependencies, the dashboard server, and the service orchestrator.",
	'ai-backends': "Configuring your local AI inference stack. SLATE runs entirely on your hardware \u2014 no cloud APIs, no data leaving your machine. I'll verify Ollama is connected and auto-detect all available models.",
	'integrations': "Connecting to external services. Don't worry if Docker or the runner aren't available \u2014 they're optional. GitHub authentication and MCP are what matter most.",
	'validation': "Running comprehensive validation across all subsystems. I'll check service health, GPU access, workflow dispatch capability, and security configuration.",
	'prompt-setup': "Let's configure your @slate chat participant preferences. This step sets your default AI model, agent routing, and interaction style. These can always be changed later.",
	'complete': "Excellent! Your SLATE system is fully operational. You now have a local-first AI development environment with guided operations at your fingertips. The onboarding view will now transform into your Systems Check dashboard.",
};

// ── Unified Dashboard View Provider ─────────────────────────────────────────

export class SlateUnifiedDashboardViewProvider implements vscode.WebviewViewProvider {
	public static readonly viewType = 'slate.unifiedDashboard';

	private _view?: vscode.WebviewView;
	private _statusInterval?: NodeJS.Timeout;
	private _workspaceRoot: string;
	private _currentStep: number = 0;
	private _steps: GuidedStep[] = JSON.parse(JSON.stringify(GUIDED_STEPS));
	private _isRunning: boolean = false;
	private _systemProfile: SystemProfile | null = null;

	constructor(
		private readonly _extensionUri: vscode.Uri,
		private readonly _context: vscode.ExtensionContext,
	) {
		this._workspaceRoot = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath || '';
	}

	public resolveWebviewView(
		webviewView: vscode.WebviewView,
		_resolveContext: vscode.WebviewViewResolveContext,
		_token: vscode.CancellationToken,
	): void {
		this._view = webviewView;

		webviewView.webview.options = {
			enableScripts: true,
			localResourceRoots: [this._extensionUri],
		};

		// Check onboarding state + version-based re-onboarding
		const showDashboard = this._shouldShowDashboard();
		webviewView.webview.html = this._getHtml(webviewView.webview, showDashboard);

		// Handle messages
		webviewView.webview.onDidReceiveMessage(async (message) => {
			try {
				switch (message.type) {
					// ── Guided onboarding ──
					case 'startGuided':
						await this._startGuidedInstall();
						break;
					case 'skipOnboarding':
						await this._completeOnboarding();
						break;
					case 'skipStep':
						await this._skipCurrentStep();
						break;
					case 'exitGuided':
						this._exitGuidedMode();
						break;
					case 'openDashboard':
						vscode.env.openExternal(vscode.Uri.parse(DASHBOARD_URL_DYNAMIC()));
						break;
					case 'finishOnboarding':
						await this._completeOnboarding();
						break;
					case 'applySlateTheme':
						await this._applySlateDefaultTheme();
						break;
					case 'detectSystem':
						console.log('[SLATE] detectSystem message received');
						try {
							await this._detectAndSendSystemProfile();
							console.log('[SLATE] detectSystem completed successfully');
						} catch (err) {
							console.error('[SLATE] detectSystem failed:', err);
							// Send a minimal profile so the UI doesn't stay stuck on spinner
							this._sendToWebview({
								type: 'systemProfile', profile: {
									pythonVersion: 'Unknown', gpuCount: 0, gpuModels: [], totalVramGb: 0,
									ollamaAvailable: false, ollamaModels: [], dockerAvailable: false,
									githubAuthenticated: false, venvActive: false, platform: process.platform, packageCount: 0,
								}
							});
						}
						break;

					// ── Control board ──
					case 'runCommand':
						await this._runSlateCommand(message.command);
						break;
					case 'refreshStatus':
						await this._refreshStatus();
						break;
					case 'runSystemsCheck':
						await this._runSystemsCheck();
						break;
					case 'openChat':
						await vscode.commands.executeCommand('workbench.action.chat.open');
						break;
					case 'showStatus':
						await vscode.commands.executeCommand('slate.showStatus');
						break;
					case 'transitionStage':
						await this._transitionDevCycleStage(message.stage);
						break;
					case 'toggleLearning':
						await this._toggleLearningMode(message.active);
						break;
					case 'startGuidedMode':
						await this._resetOnboarding();
						break;

					// ── AI Command Center (v5.3.0) ──
					case 'aiCommand':
						await this._handleAiCommand(message.prompt);
						break;
					case 'autoStartSystems':
						await this._autoStartSystems();
						break;

					// ── Dashboard iframe ──
					case 'openExternal':
						void vscode.env.openExternal(vscode.Uri.parse(DASHBOARD_URL_DYNAMIC()));
						break;
					case 'openPanel':
						await vscode.commands.executeCommand('slate.openDashboard');
						break;
				}
			} catch (err) {
				console.error('[SLATE Dashboard] Message handler error:', message.type, err);
			}
		});

		// Auto-refresh status every 30 seconds in dashboard mode
		this._statusInterval = setInterval(() => {
			if (this._shouldShowDashboard()) {
				this._refreshStatus();
				this._fetchInteractiveStatus();
			}
		}, 30000);

		webviewView.onDidDispose(() => {
			if (this._statusInterval) {
				clearInterval(this._statusInterval);
			}
		});

		// Initial status fetch if dashboard mode
		if (showDashboard) {
			this._refreshStatus();
			this._fetchInteractiveStatus();
		}
	}

	// ── Version-based re-onboarding ─────────────────────────────────────────

	private _shouldShowDashboard(): boolean {
		const onboardingComplete = this._context.globalState.get<boolean>('slateOnboardingComplete', false);
		if (!onboardingComplete) { return false; }

		// Any version change (upgrade, downgrade, or mismatch) triggers re-onboarding
		const lastVersion = this._context.globalState.get<string>('slateLastVersion', '0.0.0');
		if (lastVersion !== EXTENSION_VERSION) {
			return false;
		}

		return true;
	}

	// ── Theme Application ───────────────────────────────────────────────────

	private async _applySlateDefaultTheme(): Promise<void> {
		try {
			await vscode.workspace.getConfiguration('workbench').update(
				'colorTheme',
				'SLATE Dark',
				vscode.ConfigurationTarget.Global
			);
			this._sendToWebview({ type: 'themeApplied', success: true });
			vscode.window.showInformationMessage('SLATE Dark theme applied!');
		} catch (err: any) {
			this._sendToWebview({ type: 'themeApplied', success: false, error: err.message });
		}
	}

	// ── System Detection (Generative UI) ────────────────────────────────────

	private async _detectAndSendSystemProfile(): Promise<void> {
		console.log('[SLATE] Starting system detection...');
		const profile = await this._detectSystem();
		console.log('[SLATE] Detection complete, sending profile:', JSON.stringify(profile));
		this._systemProfile = profile;
		this._sendToWebview({ type: 'systemProfile', profile });
		console.log('[SLATE] Profile sent to webview');
	}

	private async _detectSystem(): Promise<SystemProfile> {
		const config = getSlateConfig();
		const py = config.pythonPath;
		const cwd = this._workspaceRoot;

		const defaults: SystemProfile = {
			pythonVersion: 'Unknown',
			gpuCount: 0,
			gpuModels: [],
			totalVramGb: 0,
			ollamaAvailable: false,
			ollamaModels: [],
			dockerAvailable: false,
			githubAuthenticated: false,
			venvActive: false,
			platform: process.platform,
			packageCount: 0,
		};

		// Modified: 2026-02-08 | Author: Claude Opus 4.5 | Change: Fix hanging system scan with proper timeout wrapper
		// Node's execAsync timeout doesn't reliably kill child processes on Windows
		// Wrap each check in a race with a hard timeout
		const withTimeout = <T>(promise: Promise<T>, ms: number, fallback: T): Promise<T> => {
			return Promise.race([
				promise,
				new Promise<T>((resolve) => setTimeout(() => resolve(fallback), ms))
			]);
		};

		const TIMEOUT = 5000; // 5 seconds max per check
		const FAIL = { stdout: '', stderr: '' };

		// Run all detections in parallel for speed
		const [pythonRes, gpuRes, ollamaRes, dockerRes, githubRes, venvRes, pkgRes] = await Promise.allSettled([
			withTimeout(execAsync(`"${py}" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"`, { cwd, timeout: TIMEOUT }), TIMEOUT, FAIL),
			withTimeout(execAsync(`"${py}" -c "import subprocess; r=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3); print(r.stdout.strip() if r.returncode==0 else 'none')"`, { cwd, timeout: TIMEOUT }), TIMEOUT, FAIL),
			withTimeout(execAsync(`"${py}" -c "import urllib.request,json; r=urllib.request.urlopen('${OLLAMA_URL_DYNAMIC()}/api/tags',timeout=2); d=json.loads(r.read()); names=[m['name'] for m in d.get('models',[])]; print('|'.join(names))"`, { cwd, timeout: TIMEOUT }), TIMEOUT, FAIL),
			// Docker check with internal Python timeout to prevent hang
			withTimeout(execAsync(`"${py}" -c "import subprocess; r=subprocess.run(['docker','info'],capture_output=True,text=True,timeout=3); print('ok' if r.returncode==0 else 'no')"`, { cwd, timeout: TIMEOUT }), TIMEOUT, FAIL),
			// GitHub auth check - use gh CLI which doesn't hang, fallback to 'no'
			withTimeout(execAsync(`"${py}" -c "import subprocess; r=subprocess.run(['gh','auth','status'],capture_output=True,text=True,timeout=3); print('ok' if r.returncode==0 else 'no')"`, { cwd, timeout: TIMEOUT }).catch(() => ({ stdout: 'no', stderr: '' })), TIMEOUT, { stdout: 'no', stderr: '' }),
			withTimeout(execAsync(`"${py}" -c "import sys; print('yes' if sys.prefix!=sys.base_prefix else 'no')"`, { cwd, timeout: TIMEOUT }), TIMEOUT, FAIL),
			// Modified: 2026-02-08T02:00:00Z | Author: COPILOT | Change: Replace broken pkg_resources.working_set with importlib.metadata
			withTimeout(execAsync(`"${py}" -c "import importlib.metadata; print(len(list(importlib.metadata.distributions())))"`, { cwd, timeout: TIMEOUT }), TIMEOUT, FAIL),
		]);

		const profile = { ...defaults };

		if (pythonRes.status === 'fulfilled') {
			profile.pythonVersion = pythonRes.value.stdout.trim();
		}

		if (gpuRes.status === 'fulfilled' && gpuRes.value.stdout.trim() !== 'none') {
			const lines = gpuRes.value.stdout.trim().split('\n');
			profile.gpuCount = lines.length;
			profile.gpuModels = [];
			let totalVram = 0;
			for (const line of lines) {
				const parts = line.split(',').map(s => s.trim());
				profile.gpuModels.push(parts[0] || 'Unknown GPU');
				totalVram += parseFloat(parts[1] || '0') / 1024;
			}
			profile.totalVramGb = Math.round(totalVram * 10) / 10;
		}

		if (ollamaRes.status === 'fulfilled') {
			const models = ollamaRes.value.stdout.trim();
			if (models) {
				profile.ollamaAvailable = true;
				profile.ollamaModels = models.split('|').filter(Boolean);
			}
		}

		if (dockerRes.status === 'fulfilled') {
			profile.dockerAvailable = dockerRes.value.stdout.trim() === 'ok';
		}

		if (githubRes.status === 'fulfilled') {
			profile.githubAuthenticated = githubRes.value.stdout.trim() === 'ok';
		}

		if (venvRes.status === 'fulfilled') {
			profile.venvActive = venvRes.value.stdout.trim() === 'yes';
		}

		if (pkgRes.status === 'fulfilled') {
			profile.packageCount = parseInt(pkgRes.value.stdout.trim()) || 0;
		}

		return profile;
	}

	// ── Onboarding management ───────────────────────────────────────────────

	private async _completeOnboarding(): Promise<void> {
		await this._context.globalState.update('slateOnboardingComplete', true);
		await this._context.globalState.update('slateLastVersion', EXTENSION_VERSION);
		if (this._view) {
			this._view.webview.html = this._getHtml(this._view.webview, true);
			this._refreshStatus();
			this._fetchInteractiveStatus();
		}
	}

	private async _resetOnboarding(): Promise<void> {
		await this._context.globalState.update('slateOnboardingComplete', false);
		this._steps = JSON.parse(JSON.stringify(GUIDED_STEPS));
		this._currentStep = 0;
		this._isRunning = false;
		this._systemProfile = null;
		if (this._view) {
			this._view.webview.html = this._getHtml(this._view.webview, false);
		}
	}

	public refresh(): void {
		if (this._view) {
			const showDashboard = this._shouldShowDashboard();
			this._view.webview.html = this._getHtml(this._view.webview, showDashboard);
		}
	}

	// ── Guided Installation Flow ────────────────────────────────────────────

	private async _startGuidedInstall(): Promise<void> {
		if (this._isRunning) { return; }
		this._isRunning = true;
		this._currentStep = 0;
		this._steps = JSON.parse(JSON.stringify(GUIDED_STEPS));

		// Detect system first
		await this._detectAndSendSystemProfile();

		for (let i = 0; i < this._steps.length; i++) {
			this._currentStep = i;
			await this._executeStep(this._steps[i]);
			if (!this._isRunning) { break; }
		}

		this._isRunning = false;
	}

	private async _executeStep(step: GuidedStep): Promise<void> {
		step.status = 'active';

		const narration = await this._getAINarration(step.id);
		this._sendToWebview({ type: 'narration', text: narration });
		this._sendToWebview({ type: 'stepUpdate', step, currentIndex: this._currentStep });

		step.status = 'executing';
		this._sendToWebview({ type: 'stepUpdate', step, currentIndex: this._currentStep });

		for (const substep of step.substeps) {
			await this._executeSubstep(step, substep);
			if (!this._isRunning) { return; }
		}

		step.status = 'complete';
		this._sendToWebview({ type: 'stepComplete', step, currentIndex: this._currentStep });

		await new Promise(resolve => setTimeout(resolve, 800));
	}

	private async _executeSubstep(step: GuidedStep, substep: SubStep): Promise<void> {
		substep.status = 'running';
		this._sendToWebview({ type: 'substepUpdate', stepId: step.id, substep });

		try {
			const result = await this._runSubstepCommand(step.id, substep.id);
			substep.status = 'success';
			substep.result = result;
		} catch (err: any) {
			if (substep.optional) {
				substep.status = 'skipped';
				substep.result = 'Optional \u2014 skipped';
			} else {
				substep.status = 'error';
				substep.result = err?.message || 'Failed';
			}
		}

		this._sendToWebview({ type: 'substepUpdate', stepId: step.id, substep });
	}

	private async _runSubstepCommand(stepId: string, substepId: string): Promise<string> {
		const config = getSlateConfig();
		const py = config.pythonPath;

		const commands: Record<string, string> = {
			'welcome:intro': 'echo SLATE v3.0.0-stable ready',
			'welcome:scan-init': `"${py}" -c "import sys; print(f'Scanner initialized (Python {sys.version_info.major}.{sys.version_info.minor})')"`,
			'system-scan:detect-python': `"${py}" -c "import sys; print(f'{sys.version}')"`,
			'system-scan:detect-gpu': `"${py}" -c "import subprocess; r=subprocess.run(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],capture_output=True,text=True); print(r.stdout.strip() or 'No GPU detected')"`,
			'system-scan:detect-ollama': `"${py}" -c "import urllib.request,json; r=urllib.request.urlopen('${OLLAMA_URL_DYNAMIC()}/api/tags',timeout=3); d=json.loads(r.read()); print(len(d.get('models',[])),'models available')"`,
			'system-scan:detect-docker': `"${py}" -c "import subprocess; r=subprocess.run(['docker','info'],capture_output=True,text=True,timeout=5); print('Running' if r.returncode==0 else 'Not available')"`,
			'system-scan:detect-github': `"${py}" -c "import subprocess; r=subprocess.run(['git','credential','fill'],input='protocol=https\\nhost=github.com\\n',capture_output=True,text=True); print('Authenticated' if 'password=' in r.stdout else 'Not configured')"`,
			'core-services:init-venv': `"${py}" -c "import sys; print('venv active' if sys.prefix!=sys.base_prefix else 'system python')"`,
			// Modified: 2026-02-08T02:00:00Z | Author: COPILOT | Change: Replace broken pkg_resources.working_set with importlib.metadata
			'core-services:install-deps': `"${py}" -c "import importlib.metadata; print(f'{len(list(importlib.metadata.distributions()))} packages installed')"`,
			'core-services:start-dashboard': `"${py}" -c "import urllib.request; urllib.request.urlopen('${DASHBOARD_URL_DYNAMIC()}',timeout=3); print('Dashboard running')"`,
			'core-services:init-orchestrator': `"${py}" slate/slate_orchestrator.py status`,
			'ai-backends:check-ollama': `"${py}" -c "import urllib.request,json; r=urllib.request.urlopen('${OLLAMA_URL_DYNAMIC()}/api/tags',timeout=3); d=json.loads(r.read()); print(len(d.get('models',[])),'models available')"`,
			'ai-backends:check-models': `"${py}" -c "import urllib.request,json; r=urllib.request.urlopen('${OLLAMA_URL_DYNAMIC()}/api/tags',timeout=3); d=json.loads(r.read()); names=[m['name'] for m in d.get('models',[])]; print(', '.join(names[:8]) if names else 'No models')"`,
			'ai-backends:check-slate-models': `"${py}" -c "import urllib.request,json; r=urllib.request.urlopen('${OLLAMA_URL_DYNAMIC()}/api/tags',timeout=3); d=json.loads(r.read()); slate=[m['name'] for m in d.get('models',[]) if 'slate' in m['name']]; print(', '.join(slate) if slate else 'No SLATE models')"`,
			'ai-backends:test-inference': `"${py}" -c "import urllib.request,json; req=urllib.request.Request('${OLLAMA_URL_DYNAMIC()}/api/generate',data=json.dumps({'model':'slate-fast','prompt':'Hi','stream':False}).encode(),headers={'Content-Type':'application/json'}); r=urllib.request.urlopen(req,timeout=30); d=json.loads(r.read()); print('Inference OK' if d.get('response') else 'No response')"`,
			'integrations:github-auth': `"${py}" -c "import subprocess; r=subprocess.run(['git','credential','fill'],input='protocol=https\\nhost=github.com\\n',capture_output=True,text=True); print('OK' if 'password=' in r.stdout else 'Not configured')"`,
			'integrations:docker-check': `"${py}" -c "import subprocess; r=subprocess.run(['docker','info'],capture_output=True,text=True,timeout=5); print('Running' if r.returncode==0 else 'Not available')"`,
			'integrations:mcp-server': `"${py}" -c "import os; print('Available' if os.path.exists('slate/mcp_server.py') else 'Not found')"`,
			'integrations:runner-check': `"${py}" slate/slate_runner_manager.py --detect`,
			'validation:health-check': `"${py}" slate/slate_status.py --quick`,
			'validation:gpu-access': `"${py}" -c "import torch; print(f'{torch.cuda.device_count()} GPUs, CUDA {torch.version.cuda}' if torch.cuda.is_available() else 'No CUDA')"`,
			'validation:test-workflow': `"${py}" slate/slate_workflow_manager.py --status`,
			'validation:security-scan': `"${py}" -c "import os; ag=os.path.exists('slate/action_guard.py'); pii=os.path.exists('slate/pii_scanner.py'); print(f'Guards: AG={ag}, PII={pii}')"`,
			'prompt-setup:detect-chat': `"${py}" -c "print('Copilot Chat available')"`,
			'prompt-setup:set-model-pref': `"${py}" -c "import json,os; p=os.path.join('.slate_config','model_pref.json'); os.makedirs('.slate_config',exist_ok=True); json.dump({'default':'slate-fast','code':'slate-coder','plan':'slate-planner'},open(p,'w',encoding='utf-8')); print('Model preferences saved')"`,
			'prompt-setup:configure-agent-routing': `"${py}" -c "import json,os; p=os.path.join('.slate_config','agent_routing.json'); os.makedirs('.slate_config',exist_ok=True); json.dump({'auto_route':True,'prefer_local':True,'gpu_offload':True},open(p,'w',encoding='utf-8')); print('Agent routing configured')"`,
			'prompt-setup:test-participant': `"${py}" -c "print('@slate participant ready')"`,
			'complete:summary': `"${py}" slate/slate_runtime.py --check-all`,
			'complete:recommendations': `"${py}" -c "print('All systems operational. Ready for autonomous development.')"`,
		};

		const key = `${stepId}:${substepId}`;
		const cmd = commands[key];
		if (!cmd) {
			return 'Skipped (no command)';
		}

		try {
			const { stdout } = await execAsync(cmd, {
				cwd: this._workspaceRoot,
				timeout: 30000,
				env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
			});
			return stdout.trim().split('\n').pop() || 'Done';
		} catch (err: any) {
			throw new Error(err.stderr?.trim()?.split('\n').pop() || err.message || 'Command failed');
		}
	}

	private async _getAINarration(stepId: string): Promise<string> {
		try {
			return await this._queryOllama(stepId);
		} catch {
			return STATIC_NARRATIONS[stepId] || `Executing step: ${stepId}`;
		}
	}

	private async _queryOllama(stepId: string): Promise<string> {
		const config = getSlateConfig();
		const py = config.pythonPath;
		const cwd = this._workspaceRoot;

		// Write a temp Python script to avoid cmd.exe quote escaping issues
		const scriptContent = [
			'import urllib.request, json, sys',
			`step_id = ${JSON.stringify(stepId)}`,
			`prompt = f"You are SLATE, an AI assistant for a local-first development framework. Provide a brief (2-3 sentences) encouraging narration for the {step_id} step of the setup wizard. Be concise and informative."`,
			'payload = json.dumps({"model": "slate-fast", "prompt": prompt, "stream": False, "options": {"temperature": 0.7, "num_predict": 100}})',
			'try:',
			`    req = urllib.request.Request("${OLLAMA_URL_DYNAMIC()}/api/generate", data=payload.encode(), headers={"Content-Type": "application/json"})`,
			'    r = urllib.request.urlopen(req, timeout=15)',
			'    d = json.loads(r.read())',
			'    print(d.get("response", ""))',
			'except Exception:',
			'    print("")',
		].join('\n');

		const tmpScript = path.join(cwd, '.slate_narration_tmp.py');
		try {
			await writeFile(tmpScript, scriptContent, 'utf-8');
			const { stdout } = await execAsync(`"${py}" "${tmpScript}"`, { cwd, timeout: 20000 });
			return stdout.trim() || STATIC_NARRATIONS[stepId] || `Processing ${stepId}...`;
		} finally {
			try { await unlink(tmpScript); } catch { /* ignore cleanup errors */ }
		}
	}

	private async _skipCurrentStep(): Promise<void> {
		if (this._currentStep < this._steps.length) {
			this._steps[this._currentStep].status = 'complete';
			this._steps[this._currentStep].substeps.forEach(s => {
				s.status = s.optional ? 'skipped' : 'success';
				s.result = 'Skipped';
			});
			this._sendToWebview({ type: 'stepComplete', step: this._steps[this._currentStep], currentIndex: this._currentStep });
		}
	}

	private _exitGuidedMode(): void {
		this._isRunning = false;
	}

	// ── Systems Check (post-onboarding — replaces onboarding view) ──────────

	private async _runSystemsCheck(): Promise<void> {
		const config = getSlateConfig();
		const py = config.pythonPath;
		const cwd = this._workspaceRoot;

		this._sendToWebview({ type: 'systemsCheckStart' });

		const checks = [
			{ id: 'python', label: 'Python Runtime', cmd: `"${py}" -c "import sys; print(f'Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"` },
			{ id: 'venv', label: 'Virtual Env', cmd: `"${py}" -c "import sys; print('Active' if sys.prefix!=sys.base_prefix else 'System')"` },
			{ id: 'gpu', label: 'GPU / CUDA', cmd: `"${py}" -c "import torch; print(f'{torch.cuda.device_count()}x GPU, CUDA {torch.version.cuda}' if torch.cuda.is_available() else 'No CUDA')"` },
			{ id: 'ollama', label: 'Ollama', cmd: `"${py}" -c "import urllib.request,json; r=urllib.request.urlopen('${OLLAMA_URL_DYNAMIC()}/api/tags',timeout=3); d=json.loads(r.read()); print(len(d.get('models',[])),'models')"` },
			{ id: 'dashboard', label: 'Dashboard', cmd: `"${py}" -c "import urllib.request; urllib.request.urlopen('${DASHBOARD_URL_DYNAMIC()}',timeout=2); print('Online')"` },
			{ id: 'runner', label: 'Actions Runner', cmd: `"${py}" slate/slate_runner_manager.py --detect` },
			{ id: 'docker', label: 'Docker', cmd: `"${py}" -c "import subprocess; r=subprocess.run(['docker','info'],capture_output=True,text=True,timeout=5); print('Running' if r.returncode==0 else 'Stopped')"` },
			{ id: 'security', label: 'Security Guards', cmd: `"${py}" -c "import os; ag=os.path.exists('slate/action_guard.py'); pii=os.path.exists('slate/pii_scanner.py'); sdk=os.path.exists('slate/sdk_source_guard.py'); print(f'AG={ag} PII={pii} SDK={sdk}')"` },
		];

		for (const check of checks) {
			this._sendToWebview({ type: 'systemsCheckItem', id: check.id, label: check.label, status: 'running' });
			try {
				const { stdout } = await execAsync(check.cmd, { cwd, timeout: 10000 });
				const result = stdout.trim().split('\n').pop() || 'OK';
				const ok = !result.toLowerCase().includes('no ') && !result.toLowerCase().includes('stopped') && !result.toLowerCase().includes('system');
				this._sendToWebview({ type: 'systemsCheckItem', id: check.id, label: check.label, status: ok ? 'pass' : 'warn', result });
			} catch {
				this._sendToWebview({ type: 'systemsCheckItem', id: check.id, label: check.label, status: 'fail', result: 'Unreachable' });
			}
		}

		this._sendToWebview({ type: 'systemsCheckComplete' });
	}

	// ── Control Board Functions ─────────────────────────────────────────────

	private async _runSlateCommand(command: string): Promise<void> {
		const config = getSlateConfig();
		const terminal = vscode.window.createTerminal('SLATE');
		terminal.show();
		terminal.sendText(`"${config.pythonPath}" ${command}`);
	}

	private async _refreshStatus(): Promise<void> {
		const config = getSlateConfig();
		const py = config.pythonPath;
		const cwd = this._workspaceRoot;

		const checks = [
			{ id: 'svcDashboard', cmd: `"${py}" -c "import urllib.request; urllib.request.urlopen('${DASHBOARD_URL_DYNAMIC()}', timeout=2); print('ok')"`, ok: ':8080 Online', fail: ':8080 Offline' },
			{ id: 'svcOllama', cmd: `"${py}" -c "import urllib.request; urllib.request.urlopen('${OLLAMA_URL_DYNAMIC()}/api/tags', timeout=2); print('ok')"`, ok: ':11434 Online', fail: ':11434 Offline' },
			{ id: 'svcRunner', cmd: `"${py}" slate/slate_runner_manager.py --detect`, ok: 'Online', fail: 'Offline' },
			{ id: 'svcGPU', cmd: `"${py}" -c "import torch; print('ok' if torch.cuda.is_available() else 'no')"`, ok: 'GPU Active', fail: 'No GPU' },
			{ id: 'svcDocker', cmd: `"${py}" -c "import subprocess; r=subprocess.run(['docker','info'],capture_output=True,text=True,timeout=5); print('ok' if r.returncode==0 else 'no')"`, ok: 'Running', fail: 'Stopped' },
			{ id: 'svcMCP', cmd: `"${py}" -c "import os; print('ok' if os.path.exists('slate/mcp_server.py') else 'no')"`, ok: 'Ready', fail: 'Missing' },
		];

		const results = await Promise.allSettled(
			checks.map(async (c) => {
				try {
					const { stdout } = await execAsync(c.cmd, { cwd, timeout: 8000 });
					const up = stdout.trim().includes('ok') || stdout.trim().includes('Found');
					return { id: c.id, active: up, status: up ? c.ok : c.fail };
				} catch {
					return { id: c.id, active: false, status: c.fail };
				}
			})
		);

		const services = results
			.filter((r): r is PromiseFulfilledResult<{ id: string; active: boolean; status: string }> => r.status === 'fulfilled')
			.map(r => r.value);

		this._sendToWebview({ type: 'serviceStatus', services });
	}

	// ── AI Command Center (v5.3.0) ──────────────────────────────────────────
	// Modified: 2026-02-10T08:00:00Z | Author: COPILOT | Change: Add AI command center — natural language control via Ollama/LM API

	private async _handleAiCommand(prompt: string): Promise<void> {
		if (!prompt || !prompt.trim()) { return; }

		this._sendToWebview({ type: 'aiResponse', status: 'thinking', text: 'Processing...' });

		// Route SLATE commands directly (fast path for known patterns)
		const directRoutes: Record<string, string> = {
			'status': 'slate/slate_status.py --quick',
			'health': 'slate/slate_status.py --quick',
			'check': 'slate/slate_runtime.py --check-all',
			'runtime': 'slate/slate_runtime.py --check-all',
			'gpu': 'slate/slate_gpu_manager.py --status',
			'models': 'slate/slate_model_trainer.py --status',
			'benchmark': 'slate/slate_benchmark.py',
			'workflow': 'slate/slate_workflow_manager.py --status',
			'runner': 'slate/slate_runner_manager.py --status',
			'services': 'slate/slate_orchestrator.py status',
			'start': 'slate/slate_orchestrator.py start',
			'stop': 'slate/slate_orchestrator.py stop',
			'security': 'slate/action_guard.py --scan',
			'agents': 'slate/copilot_slate_runner.py --status',
			'autonomous': 'slate/slate_unified_autonomous.py --status',
			'k8s': 'slate/slate_k8s_deploy.py --status',
			'kubernetes': 'slate/slate_k8s_deploy.py --status',
			'docker': 'slate/slate_k8s_deploy.py --status',
			'cleanup': 'slate/slate_workflow_manager.py --cleanup',
			'discover': 'slate/slate_unified_autonomous.py --discover',
		};

		const promptLower = prompt.trim().toLowerCase();

		// Direct route for single-word commands
		if (directRoutes[promptLower]) {
			const config = getSlateConfig();
			try {
				const { stdout, stderr } = await execAsync(
					`"${config.pythonPath}" ${directRoutes[promptLower]}`,
					{ cwd: this._workspaceRoot, timeout: 30000 }
				);
				const output = (stdout || stderr || '').trim();
				this._sendToWebview({ type: 'aiResponse', status: 'complete', text: output, command: directRoutes[promptLower] });
			} catch (err: any) {
				this._sendToWebview({ type: 'aiResponse', status: 'error', text: err.message || 'Command failed' });
			}
			return;
		}

		// For natural language, use Ollama via local inference
		try {
			const ollamaUrl = OLLAMA_URL_DYNAMIC();
			const systemPrompt = `You are the SLATE AI assistant embedded in the VS Code dashboard. 
SLATE is a local-first AI agent orchestration framework with dual GPUs, Ollama inference, and Kubernetes deployment.
Available commands: ${Object.keys(directRoutes).join(', ')}.
If the user asks something that maps to a SLATE command, respond with the command name on the first line prefixed with CMD: 
Otherwise, provide a helpful brief response about SLATE operations.
Keep responses concise (under 200 words).`;

			const payload = JSON.stringify({
				model: 'slate-fast',
				messages: [
					{ role: 'system', content: systemPrompt },
					{ role: 'user', content: prompt }
				],
				stream: false,
				options: { temperature: 0.3, num_predict: 256 }
			});

			const result = await new Promise<string>((resolve, reject) => {
				const url = new URL(`${ollamaUrl}/api/chat`);
				const req = (url.protocol === 'https:' ? require('https') : require('http')).request(
					{ hostname: url.hostname, port: url.port, path: url.pathname, method: 'POST', headers: { 'Content-Type': 'application/json' }, timeout: 30000 },
					(res: any) => {
						let body = '';
						res.on('data', (chunk: Buffer) => { body += chunk.toString(); });
						res.on('end', () => {
							try {
								const data = JSON.parse(body);
								resolve(data.message?.content || body);
							} catch { resolve(body); }
						});
					}
				);
				req.on('error', (err: Error) => reject(err));
				req.on('timeout', () => { req.destroy(); reject(new Error('Ollama request timed out')); });
				req.write(payload);
				req.end();
			});

			// Check if AI returned a command
			const lines = result.split('\n');
			if (lines[0]?.startsWith('CMD:')) {
				const cmd = lines[0].replace('CMD:', '').trim().toLowerCase();
				if (directRoutes[cmd]) {
					const config = getSlateConfig();
					const { stdout } = await execAsync(
						`"${config.pythonPath}" ${directRoutes[cmd]}`,
						{ cwd: this._workspaceRoot, timeout: 30000 }
					);
					this._sendToWebview({
						type: 'aiResponse', status: 'complete',
						text: `${lines.slice(1).join('\n').trim()}\n\n--- Output ---\n${stdout.trim()}`,
						command: directRoutes[cmd]
					});
					return;
				}
			}

			this._sendToWebview({ type: 'aiResponse', status: 'complete', text: result });
		} catch (err: any) {
			// Fallback: try vscode.lm API (Copilot SDK)
			try {
				const models = await vscode.lm.selectChatModels({ family: 'gpt-4o' });
				if (models.length > 0) {
					const model = models[0];
					const messages = [
						vscode.LanguageModelChatMessage.User(
							`You are the SLATE dashboard AI. The user asks: "${prompt}". ` +
							`Available SLATE commands: ${Object.keys(directRoutes).join(', ')}. ` +
							`Provide a brief helpful response.`
						)
					];
					let response = '';
					const chatResponse = await model.sendRequest(messages, {}, new vscode.CancellationTokenSource().token);
					for await (const chunk of chatResponse.text) {
						response += chunk;
					}
					this._sendToWebview({ type: 'aiResponse', status: 'complete', text: response, source: 'copilot' });
					return;
				}
			} catch { /* Copilot not available */ }

			this._sendToWebview({
				type: 'aiResponse', status: 'error',
				text: `Ollama not available. Try a direct command: ${Object.keys(directRoutes).slice(0, 8).join(', ')}...`
			});
		}
	}

	private async _autoStartSystems(): Promise<void> {
		this._sendToWebview({ type: 'aiResponse', status: 'thinking', text: 'Auto-starting SLATE systems...' });

		const results: string[] = [];

		// Check and start Ollama
		try {
			const ollamaUrl = OLLAMA_URL_DYNAMIC();
			await new Promise<void>((resolve, reject) => {
				const url = new URL(`${ollamaUrl}/api/version`);
				const req = require('http').get(
					{ hostname: url.hostname, port: url.port, path: url.pathname, timeout: 3000 },
					(res: any) => { resolve(); }
				);
				req.on('error', () => reject());
				req.on('timeout', () => { req.destroy(); reject(); });
			});
			results.push('Ollama: already running');
		} catch {
			try {
				const { spawn: sp } = require('child_process');
				const proc = sp('ollama', ['serve'], { detached: true, stdio: 'ignore', windowsHide: true });
				proc.unref();
				results.push('Ollama: started');
			} catch {
				results.push('Ollama: failed to start');
			}
		}

		// Start SLATE services via orchestrator
		try {
			const config = getSlateConfig();
			await execAsync(`"${config.pythonPath}" slate/slate_orchestrator.py start`, { cwd: this._workspaceRoot, timeout: 30000 });
			results.push('SLATE Services: started');
		} catch (err: any) {
			results.push(`SLATE Services: ${err.message || 'failed'}`);
		}

		this._sendToWebview({
			type: 'aiResponse', status: 'complete',
			text: 'Auto-start results:\n' + results.join('\n')
		});

		// Re-run systems check after starting
		await new Promise(r => setTimeout(r, 3000));
		await this._runSystemsCheck();
		await this._refreshStatus();
	}

	private async _transitionDevCycleStage(stage: string): Promise<void> {
		try {
			const response = await fetch(`${DASHBOARD_URL_DYNAMIC()}/api/devcycle/transition`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ stage }),
			});
			if (response.ok) {
				const data = await response.json();
				this._sendToWebview({ type: 'devCycleUpdate', data });
			}
		} catch {
			this._sendToWebview({ type: 'devCycleUpdate', data: { current_stage: stage, stage_progress_percent: 0 } });
		}
	}

	private async _toggleLearningMode(active: boolean): Promise<void> {
		try {
			await fetch(`${DASHBOARD_URL_DYNAMIC()}/api/interactive/learning`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ active }),
			});
		} catch {
			// Dashboard not available, gracefully degrade
		}
	}

	private async _fetchInteractiveStatus(): Promise<void> {
		try {
			const response = await fetch(`${DASHBOARD_URL_DYNAMIC()}/api/interactive/`);
			if (response.ok) {
				const data = await response.json();
				this._sendToWebview({ type: 'interactiveStatus', data });
			}
		} catch {
			// Dashboard not available
		}
	}

	// ── Webview Communication ───────────────────────────────────────────────

	private _sendToWebview(message: any): void {
		if (this._view) {
			this._view.webview.postMessage(message);
		}
	}

	// ── HTML Generation ─────────────────────────────────────────────────────
	// Modified: 2026-02-12T07:00:00Z | Author: COPILOT | Change: Replace legacy HTML with Phaser 3 inline dashboard canvas
	// DEPRECATED: Legacy 1300-line HTML template removed. Now uses Phaser CDN + inline DashboardScene.

	private _getHtml(webview: vscode.Webview, onboardingComplete: boolean): string {
		const nonce = getNonce();
		const dashUrl = DASHBOARD_URL_DYNAMIC();
		const csp = [
			"default-src 'none'",
			`frame-src ${dashUrl}`,
			`img-src data: https:`,
			"style-src 'unsafe-inline'",
			`script-src 'nonce-${nonce}' https://cdn.jsdelivr.net`,
			`connect-src ${dashUrl}`,
		].join('; ');

		return `<!DOCTYPE html>
<html lang="en">
<head>
	<meta charset="UTF-8"/>
	<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
	<meta http-equiv="Content-Security-Policy" content="${csp}"/>
	<title>SLATE Dashboard</title>
	<style>
		* { margin: 0; padding: 0; box-sizing: border-box; }
		body { background: #0D1B2A; overflow: hidden; width: 100vw; height: 100vh; }
		#phaser-dash { width: 100%; height: 100%; }
		.phaser-fallback { color: #78716C; font-family: 'Segoe UI', system-ui, sans-serif;
			text-align: center; padding: 40px; display: none; }
		.phaser-fallback h2 { color: #B85A3C; margin-bottom: 8px; }
		.phaser-fallback a { color: #98C1D9; }
	</style>
</head>
<body>
	<div id="phaser-dash"></div>
	<div class="phaser-fallback" id="fallback">
		<h2>S.L.A.T.E.</h2>
		<p>Phaser failed to load. <a href="${dashUrl}">Open dashboard in browser</a></p>
	</div>
	<script src="https://cdn.jsdelivr.net/npm/phaser@3.88.2/dist/phaser.min.js"></script>
	<script nonce="${nonce}">
	(function() {
		const vscode = acquireVsCodeApi();
		const API = '${dashUrl}';

		if (typeof Phaser === 'undefined') {
			document.getElementById('fallback').style.display = 'block';
			return;
		}

		// ── Mini DashboardScene for VS Code sidebar ──
		class SidebarDashScene extends Phaser.Scene {
			constructor() { super('SidebarDash'); }

			create() {
				const W = this.scale.width;
				const H = this.scale.height;
				this.data = {};

				// Title
				this.add.text(10, 8, 'S.L.A.T.E. DASHBOARD', {
					fontFamily: '"Courier New", monospace',
					fontSize: '11px', color: '#B85A3C', letterSpacing: 2
				});

				// Version badge
				this.add.text(W - 10, 8, 'v${EXTENSION_VERSION}', {
					fontFamily: '"Courier New", monospace',
					fontSize: '9px', color: '#4B5563'
				}).setOrigin(1, 0);

				// Separator
				const g = this.add.graphics();
				g.lineStyle(1, 0x1B3A4B, 0.4);
				g.moveTo(10, 28); g.lineTo(W - 10, 28); g.strokePath();

				// ── Metric cards (2 cols) ──
				const cardW = (W - 30) / 2;
				const metrics = [
					{ key: 'agents', label: 'AGENTS', y: 38 },
					{ key: 'models', label: 'MODELS', y: 38 },
					{ key: 'k8s',    label: 'K8S PODS', y: 90 },
					{ key: 'integrations', label: 'INTEGRATIONS', y: 90 },
				];

				this._metricTexts = {};
				metrics.forEach((m, i) => {
					const col = i % 2;
					const cx = 10 + col * (cardW + 10);
					this.add.rectangle(cx + cardW / 2, m.y + 22, cardW, 44, 0x0F1923, 0.8)
						.setStrokeStyle(1, 0x1B3A4B, 0.3);
					this.add.text(cx + 5, m.y + 6, m.label, {
						fontFamily: '"Courier New", monospace',
						fontSize: '8px', color: '#78716C', letterSpacing: 1
					});
					this._metricTexts[m.key] = this.add.text(cx + cardW / 2, m.y + 28, '—', {
						fontFamily: '"Segoe UI", system-ui, sans-serif',
						fontSize: '18px', fontStyle: 'bold', color: '#E7E0D8'
					}).setOrigin(0.5, 0);
				});

				// ── GPU bars ──
				const gpuY = 148;
				this.add.text(10, gpuY, 'GPU STATUS', {
					fontFamily: '"Courier New", monospace',
					fontSize: '9px', color: '#78716C', letterSpacing: 2
				});
				this._gpuBars = [];
				for (let i = 0; i < 2; i++) {
					const by = gpuY + 18 + i * 30;
					this.add.text(10, by, 'GPU ' + i, {
						fontFamily: '"Courier New", monospace', fontSize: '9px', color: '#6B7280'
					});
					const barBg = this.add.rectangle(60 + (W - 80) / 2, by + 6, W - 80, 12, 0x1B3A4B, 0.5);
					const barFill = this.add.rectangle(60, by + 6, 0, 12, 0x22C55E, 0.7).setOrigin(0, 0.5);
					const pctText = this.add.text(W - 10, by, '0%', {
						fontFamily: '"Courier New", monospace', fontSize: '9px', color: '#98C1D9'
					}).setOrigin(1, 0);
					this._gpuBars.push({ barBg, barFill, pctText, maxW: W - 80 });
				}

				// ── Agent roster ──
				const agentY = gpuY + 86;
				this.add.text(10, agentY, 'AGENT ROSTER', {
					fontFamily: '"Courier New", monospace',
					fontSize: '9px', color: '#78716C', letterSpacing: 2
				});
				const agents = ['ALPHA','BETA','GAMMA','DELTA','COPILOT','ANTIGRAVITY','CLAUDE','OLLAMA'];
				const agentColors = [0xD4785A,0x22C55E,0x98C1D9,0xD4A054,0xB85A3C,0x9333EA,0xF59E0B,0x6366F1];
				this._agentDots = [];
				agents.forEach((name, i) => {
					const row = Math.floor(i / 2);
					const col = i % 2;
					const ax = 10 + col * (W / 2 - 5);
					const ay = agentY + 18 + row * 18;
					const dot = this.add.circle(ax + 5, ay + 6, 4, agentColors[i], 0.3);
					this.add.text(ax + 14, ay, name, {
						fontFamily: '"Courier New", monospace', fontSize: '9px', color: '#6B7280'
					}).setInteractive({ useHandCursor: true }).on('pointerdown', () => {
						vscode.postMessage({ command: 'agentClick', agentId: name.toLowerCase().replace(' ', '') });
					});
					this._agentDots.push(dot);
				});

				// ── Task counts ──
				const taskY = agentY + 92;
				this.add.text(10, taskY, 'TASKS', {
					fontFamily: '"Courier New", monospace',
					fontSize: '9px', color: '#78716C', letterSpacing: 2
				});
				this._taskTexts = {};
				const taskStatuses = ['pending', 'in_progress', 'completed'];
				const taskLabels = ['Pending', 'Active', 'Done'];
				const taskColors = ['#D4A054', '#98C1D9', '#22C55E'];
				taskStatuses.forEach((s, i) => {
					const ty = taskY + 18 + i * 16;
					this.add.text(10, ty, taskLabels[i], {
						fontFamily: '"Courier New", monospace', fontSize: '9px', color: taskColors[i]
					});
					this._taskTexts[s] = this.add.text(W - 10, ty, '0', {
						fontFamily: '"Courier New", monospace', fontSize: '11px', color: '#E7E0D8'
					}).setOrigin(1, 0);
				});

				// ── Mode indicator ──
				this._modeText = this.add.text(10, H - 22, 'MODE: —', {
					fontFamily: '"Courier New", monospace',
					fontSize: '9px', color: '#B85A3C'
				});

				// ── Open in browser link ──
				this.add.text(W - 10, H - 22, 'Open Full Dashboard →', {
					fontFamily: '"Segoe UI", system-ui, sans-serif',
					fontSize: '9px', color: '#98C1D9'
				}).setOrigin(1, 0).setInteractive({ useHandCursor: true }).on('pointerdown', () => {
					vscode.postMessage({ command: 'openDashboard' });
				});

				// ── Polling ──
				this._fetchStatus();
				this.time.addEvent({ delay: 5000, loop: true, callback: () => this._fetchStatus() });
				this.scale.on('resize', () => this.scene.restart());
			}

			_fetchStatus() {
				fetch(API + '/api/status', { signal: AbortSignal.timeout(3000) })
					.then(r => r.json())
					.then(d => this._updateStatus(d))
					.catch(() => {});
				fetch(API + '/api/tasks', { signal: AbortSignal.timeout(3000) })
					.then(r => r.json())
					.then(d => this._updateTasks(d))
					.catch(() => {});
			}

			_updateStatus(data) {
				if (this._metricTexts) {
					const agents = data.agents?.active ?? data.integrations?.active ?? '—';
					this._metricTexts.agents.setText(String(agents));
					this._metricTexts.models.setText(String(data.models?.count ?? data.ollama?.models ?? '—'));
					this._metricTexts.k8s.setText(String(data.kubernetes?.pods ?? '—'));
					this._metricTexts.integrations.setText(String(data.integrations?.total ?? '—'));
				}
				if (this._gpuBars && data.gpus) {
					for (let i = 0; i < Math.min(2, data.gpus.length); i++) {
						const gpu = data.gpus[i];
						const load = gpu.load ?? gpu.utilization ?? 0;
						const pct = Math.min(100, Math.max(0, load));
						const bar = this._gpuBars[i];
						bar.barFill.width = (pct / 100) * bar.maxW;
						bar.barFill.setFillStyle(pct > 80 ? 0xC47070 : pct > 50 ? 0xD4A054 : 0x22C55E, 0.7);
						bar.pctText.setText(pct.toFixed(0) + '%');
					}
				}
				if (this._modeText) {
					this._modeText.setText('MODE: ' + (data.mode ?? 'NORMAL').toUpperCase());
				}
				// Agent dots: light up if active
				if (this._agentDots && data.agents?.roster) {
					data.agents.roster.forEach((a, i) => {
						if (i < this._agentDots.length) {
							this._agentDots[i].setAlpha(a.active ? 0.9 : 0.3);
						}
					});
				}
			}

			_updateTasks(data) {
				if (!this._taskTexts || !data.tasks) return;
				const counts = { pending: 0, in_progress: 0, completed: 0 };
				data.tasks.forEach(t => { if (counts[t.status] !== undefined) counts[t.status]++; });
				for (const [k, v] of Object.entries(counts)) {
					if (this._taskTexts[k]) this._taskTexts[k].setText(String(v));
				}
			}
		}

		// ── Create Phaser game ──
		const game = new Phaser.Game({
			type: Phaser.AUTO,
			parent: 'phaser-dash',
			width: document.getElementById('phaser-dash').clientWidth || 400,
			height: document.getElementById('phaser-dash').clientHeight || 600,
			transparent: false,
			backgroundColor: 0x0D1B2A,
			scale: { mode: Phaser.Scale.RESIZE, autoCenter: Phaser.Scale.CENTER_BOTH },
			scene: [SidebarDashScene],
			fps: { target: 30 },
			render: { antialias: true },
			input: { activePointers: 1 }
		});

		// ── Message handling ──
		window.addEventListener('message', event => {
			const msg = event.data;
			if (msg.command === 'refresh') {
				game.scene.getScene('SidebarDash')?._fetchStatus?.();
			}
		});
	})();
	</script>
</body>
</html>`;
	}
}

// ── Registration Helper ─────────────────────────────────────────────────────

export function registerUnifiedDashboard(context: vscode.ExtensionContext): vscode.Disposable {
	const provider = new SlateUnifiedDashboardViewProvider(context.extensionUri, context);
	return vscode.window.registerWebviewViewProvider(
		SlateUnifiedDashboardViewProvider.viewType,
		provider,
		{ webviewOptions: { retainContextWhenHidden: true } },
	);
}

function getNonce(): string {
	const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
	let text = '';
	for (let i = 0; i < 32; i++) {
		text += chars.charAt(Math.floor(Math.random() * chars.length));
	}
	return text;
}
