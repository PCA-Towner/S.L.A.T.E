// Modified: 2026-02-11T23:00:00Z | Author: COPILOT | Change: Create heartbeat monitor — watchdog for agent freeze detection + auto-continuation
import * as vscode from 'vscode';
import * as fs from 'fs';
import * as path from 'path';

// ─── Configuration ─────────────────────────────────────────────────────────
const HEARTBEAT_INTERVAL_MS = 30_000;           // Check every 30 seconds
const FREEZE_THRESHOLD_MS = 30 * 60 * 1000;     // 30 minutes = freeze
const FAULT_COOLDOWN_MS = 5 * 60 * 1000;        // 5 min between fault-triggered prompts
const STATE_FILE_NAME = '.slate_heartbeat.json';
const METRICS_FILE_NAME = '.slate_behavioral_metrics.json';

// ─── Types ─────────────────────────────────────────────────────────────────

export interface HeartbeatState {
	/** ISO timestamp of last observed agent activity */
	lastActivity: string;
	/** ISO timestamp of last pulse from the behavioral loop */
	lastPulse: string;
	/** Whether the behavioral loop is currently running */
	loopActive: boolean;
	/** Current mission being executed */
	currentMission: string;
	/** Total missions completed this session */
	missionsCompleted: number;
	/** Total freezes detected this session */
	freezesDetected: number;
	/** Total faults detected this session */
	faultsDetected: number;
	/** Session start time */
	sessionStart: string;
	/** Whether the monitor is armed */
	armed: boolean;
	/** Last continuation trigger reason */
	lastTriggerReason: string;
	/** PID of the behavioral loop process */
	loopPid: number | null;
}

export interface BehavioralMetrics {
	timestamp: string;
	sessionDuration: number;
	missionsAttempted: number;
	missionsCompleted: number;
	missionsFailed: number;
	freezesDetected: number;
	faultsDetected: number;
	autoRecoveries: number;
	avgMissionDuration: number;
	missionDurations: number[];
	missionResults: MissionResult[];
	uptime: number;
}

export interface MissionResult {
	mission: string;
	category: string;
	startTime: string;
	endTime: string;
	durationMs: number;
	success: boolean;
	error?: string;
	toolCalls: number;
}

// ─── Heartbeat Monitor ─────────────────────────────────────────────────────

export class SlateHeartbeatMonitor implements vscode.Disposable {
	private timer: NodeJS.Timeout | undefined;
	private state: HeartbeatState;
	private stateFilePath: string;
	private metricsFilePath: string;
	private lastFaultTrigger: number = 0;
	private disposables: vscode.Disposable[] = [];
	private statusBarItem: vscode.StatusBarItem;
	private onFreezeCallbacks: ((reason: string) => void)[] = [];
	private onFaultCallbacks: ((reason: string) => void)[] = [];

	constructor(private workspaceRoot: string) {
		this.stateFilePath = path.join(workspaceRoot, STATE_FILE_NAME);
		this.metricsFilePath = path.join(workspaceRoot, METRICS_FILE_NAME);
		this.state = this.loadState();

		// Status bar indicator
		this.statusBarItem = vscode.window.createStatusBarItem(
			vscode.StatusBarAlignment.Right, 50
		);
		this.statusBarItem.command = 'slate.heartbeatStatus';
		this.disposables.push(this.statusBarItem);
	}

	// ─── Lifecycle ──────────────────────────────────────────────────────

	/** Start the heartbeat timer */
	start(): void {
		this.state.armed = true;
		this.state.sessionStart = new Date().toISOString();
		this.state.loopActive = false;
		this.saveState();
		this.updateStatusBar();

		// Check heartbeat periodically
		this.timer = setInterval(() => this.check(), HEARTBEAT_INTERVAL_MS);

		// Register commands
		this.disposables.push(
			vscode.commands.registerCommand('slate.heartbeatStatus', () => this.showStatus()),
			vscode.commands.registerCommand('slate.heartbeatArm', () => this.arm()),
			vscode.commands.registerCommand('slate.heartbeatDisarm', () => this.disarm()),
		);

		console.log('[HeartbeatMonitor] Started — checking every 30s, freeze threshold 30min');
	}

	/** Stop the heartbeat timer */
	stop(): void {
		if (this.timer) {
			clearInterval(this.timer);
			this.timer = undefined;
		}
		this.state.armed = false;
		this.saveState();
		this.updateStatusBar();
		console.log('[HeartbeatMonitor] Stopped');
	}

	dispose(): void {
		this.stop();
		this.disposables.forEach(d => d.dispose());
		this.statusBarItem.dispose();
	}

	// ─── Activity Tracking ──────────────────────────────────────────────

	/** Record agent activity (call this from the participant handler) */
	recordActivity(): void {
		this.state.lastActivity = new Date().toISOString();
		this.saveState();
		this.updateStatusBar();
	}

	/** Record a heartbeat pulse from the behavioral loop */
	recordPulse(mission: string): void {
		this.state.lastPulse = new Date().toISOString();
		this.state.currentMission = mission;
		this.state.loopActive = true;
		this.saveState();
		this.updateStatusBar();
	}

	/** Record mission completion */
	recordMissionComplete(success: boolean): void {
		if (success) {
			this.state.missionsCompleted++;
		}
		this.saveState();
		this.updateStatusBar();
	}

	/** Mark the behavioral loop as active with its PID */
	setLoopActive(pid: number | null): void {
		this.state.loopActive = pid !== null;
		this.state.loopPid = pid;
		this.saveState();
		this.updateStatusBar();
	}

	// ─── Callbacks ──────────────────────────────────────────────────────

	/** Register a callback for freeze detection */
	onFreeze(callback: (reason: string) => void): void {
		this.onFreezeCallbacks.push(callback);
	}

	/** Register a callback for fault detection */
	onFault(callback: (reason: string) => void): void {
		this.onFaultCallbacks.push(callback);
	}

	// ─── Core Check Logic ───────────────────────────────────────────────

	/** Main heartbeat check — called every 30 seconds */
	private check(): void {
		if (!this.state.armed) { return; }

		const now = Date.now();
		const lastActivity = this.state.lastActivity
			? new Date(this.state.lastActivity).getTime() : 0;
		const lastPulse = this.state.lastPulse
			? new Date(this.state.lastPulse).getTime() : 0;
		const latestSignal = Math.max(lastActivity, lastPulse);
		const silenceMs = now - latestSignal;

		// ─── Freeze Detection ───────────────────────────────────────────
		if (latestSignal > 0 && silenceMs >= FREEZE_THRESHOLD_MS) {
			this.state.freezesDetected++;
			this.state.lastTriggerReason = `Freeze detected: ${Math.round(silenceMs / 60000)}min silence`;
			this.saveState();

			console.log(`[HeartbeatMonitor] FREEZE DETECTED — ${Math.round(silenceMs / 60000)}min silence`);
			this.triggerContinuation('freeze', this.state.lastTriggerReason);

			// Reset activity to prevent repeated triggers
			this.state.lastActivity = new Date().toISOString();
			this.saveState();
		}

		// ─── Fault Detection ───────────────────────────────────────────
		if (this.state.loopActive && this.state.loopPid) {
			this.checkLoopHealth();
		}

		this.updateStatusBar();
	}

	/** Check if the behavioral loop process is still alive */
	private checkLoopHealth(): void {
		if (!this.state.loopPid) { return; }

		const now = Date.now();
		if (now - this.lastFaultTrigger < FAULT_COOLDOWN_MS) { return; }

		// Check if the Python behavioral loop process is alive
		try {
			// On Windows, check via tasklist
			const cp = require('child_process');
			const result = cp.execSync(
				`tasklist /FI "PID eq ${this.state.loopPid}" /NH`,
				{ encoding: 'utf-8', timeout: 5000 }
			);

			if (!result.includes(String(this.state.loopPid))) {
				// Process died
				this.state.faultsDetected++;
				this.state.loopActive = false;
				this.state.lastTriggerReason = `Fault: behavioral loop process ${this.state.loopPid} died`;
				this.lastFaultTrigger = now;
				this.saveState();

				console.log(`[HeartbeatMonitor] FAULT — loop process ${this.state.loopPid} not found`);
				this.triggerContinuation('fault', this.state.lastTriggerReason);
			}
		} catch {
			// Can't check — not a fault
		}

		// Check pulse staleness — if loop claims active but no pulse in 10 min
		if (this.state.lastPulse) {
			const pulseSilence = now - new Date(this.state.lastPulse).getTime();
			if (pulseSilence > 10 * 60 * 1000) { // 10 minutes
				this.state.faultsDetected++;
				this.state.lastTriggerReason = `Fault: no pulse from behavioral loop in ${Math.round(pulseSilence / 60000)}min`;
				this.lastFaultTrigger = now;
				this.saveState();

				console.log(`[HeartbeatMonitor] FAULT — stale pulse (${Math.round(pulseSilence / 60000)}min)`);
				this.triggerContinuation('fault', this.state.lastTriggerReason);
			}
		}
	}

	/** Trigger continuation by sending a message to the chat */
	private triggerContinuation(type: 'freeze' | 'fault', reason: string): void {
		// Fire callbacks
		const callbacks = type === 'freeze' ? this.onFreezeCallbacks : this.onFaultCallbacks;
		for (const cb of callbacks) {
			try { cb(reason); } catch { /* suppress */ }
		}

		// Show notification with action
		const icon = type === 'freeze' ? '🧊' : '⚠️';
		const label = type === 'freeze' ? 'Freeze Detected' : 'Fault Detected';
		vscode.window.showWarningMessage(
			`${icon} SLATE ${label}: ${reason}`,
			'Continue', 'Investigate', 'Dismiss'
		).then(action => {
			if (action === 'Continue') {
				// Send auto-pilot stability mission to @slate
				vscode.commands.executeCommand('workbench.action.chat.open', {
					query: '@slate Run emergency self-healing: check all services, fix any issues, restart failed loops, report system state.',
				});
			} else if (action === 'Investigate') {
				vscode.commands.executeCommand('slate.heartbeatStatus');
			}
		});
	}

	// ─── Status / UI ────────────────────────────────────────────────────

	private updateStatusBar(): void {
		if (!this.state.armed) {
			this.statusBarItem.text = '$(debug-pause) SLATE Loop: Off';
			this.statusBarItem.color = undefined;
			this.statusBarItem.tooltip = 'SLATE Behavioral Loop — Disarmed\nClick for status';
		} else if (this.state.loopActive) {
			this.statusBarItem.text = `$(sync~spin) SLATE Loop: Active (${this.state.missionsCompleted})`;
			this.statusBarItem.color = new vscode.ThemeColor('charts.green');
			this.statusBarItem.tooltip = [
				'SLATE Behavioral Loop — Running',
				`Mission: ${this.state.currentMission || 'idle'}`,
				`Completed: ${this.state.missionsCompleted}`,
				`Freezes: ${this.state.freezesDetected}`,
				`Faults: ${this.state.faultsDetected}`,
				'Click for detailed status',
			].join('\n');
		} else {
			this.statusBarItem.text = `$(eye) SLATE Loop: Watching`;
			this.statusBarItem.color = new vscode.ThemeColor('charts.yellow');
			this.statusBarItem.tooltip = [
				'SLATE Heartbeat Monitor — Armed',
				`Watching for agent freezes (threshold: 30min)`,
				`Freezes: ${this.state.freezesDetected}`,
				`Faults: ${this.state.faultsDetected}`,
				'Click for status',
			].join('\n');
		}
		this.statusBarItem.show();
	}

	private showStatus(): void {
		const now = new Date();
		const lastActivity = this.state.lastActivity ? new Date(this.state.lastActivity) : null;
		const lastPulse = this.state.lastPulse ? new Date(this.state.lastPulse) : null;
		const sessionStart = this.state.sessionStart ? new Date(this.state.sessionStart) : now;

		const silenceMin = lastActivity
			? Math.round((now.getTime() - lastActivity.getTime()) / 60000) : -1;
		const pulseSilenceMin = lastPulse
			? Math.round((now.getTime() - lastPulse.getTime()) / 60000) : -1;
		const uptimeMin = Math.round((now.getTime() - sessionStart.getTime()) / 60000);

		const panel = vscode.window.createOutputChannel('SLATE Heartbeat Monitor');
		panel.clear();
		panel.appendLine('═══════════════════════════════════════════════════════════════');
		panel.appendLine('  SLATE Heartbeat Monitor');
		panel.appendLine('═══════════════════════════════════════════════════════════════');
		panel.appendLine('');
		panel.appendLine(`  Armed:           ${this.state.armed ? '✅ Yes' : '❌ No'}`);
		panel.appendLine(`  Loop Active:     ${this.state.loopActive ? '✅ Running' : '⏸️ Stopped'}`);
		panel.appendLine(`  Loop PID:        ${this.state.loopPid ?? 'N/A'}`);
		panel.appendLine(`  Session Uptime:  ${uptimeMin} minutes`);
		panel.appendLine('');
		panel.appendLine(`  Last Activity:   ${lastActivity?.toISOString() ?? 'Never'} (${silenceMin >= 0 ? silenceMin + 'min ago' : 'N/A'})`);
		panel.appendLine(`  Last Pulse:      ${lastPulse?.toISOString() ?? 'Never'} (${pulseSilenceMin >= 0 ? pulseSilenceMin + 'min ago' : 'N/A'})`);
		panel.appendLine(`  Current Mission: ${this.state.currentMission || 'None'}`);
		panel.appendLine('');
		panel.appendLine('  ─── Counters ─────────────────────────────────────────');
		panel.appendLine(`  Missions Done:   ${this.state.missionsCompleted}`);
		panel.appendLine(`  Freezes:         ${this.state.freezesDetected}`);
		panel.appendLine(`  Faults:          ${this.state.faultsDetected}`);
		panel.appendLine(`  Last Trigger:    ${this.state.lastTriggerReason || 'None'}`);
		panel.appendLine('');
		panel.appendLine('  ─── Thresholds ───────────────────────────────────────');
		panel.appendLine(`  Freeze:          ${FREEZE_THRESHOLD_MS / 60000} minutes`);
		panel.appendLine(`  Check Interval:  ${HEARTBEAT_INTERVAL_MS / 1000} seconds`);
		panel.appendLine(`  Fault Cooldown:  ${FAULT_COOLDOWN_MS / 60000} minutes`);
		panel.appendLine('');
		panel.appendLine('═══════════════════════════════════════════════════════════════');
		panel.show();
	}

	private arm(): void {
		this.state.armed = true;
		this.saveState();
		this.updateStatusBar();
		vscode.window.showInformationMessage('SLATE Heartbeat Monitor armed — watching for agent freezes');
	}

	private disarm(): void {
		this.state.armed = false;
		this.saveState();
		this.updateStatusBar();
		vscode.window.showInformationMessage('SLATE Heartbeat Monitor disarmed');
	}

	// ─── Persistence ────────────────────────────────────────────────────

	private loadState(): HeartbeatState {
		try {
			if (fs.existsSync(this.stateFilePath)) {
				const data = fs.readFileSync(this.stateFilePath, 'utf-8');
				return JSON.parse(data);
			}
		} catch { /* fresh state */ }

		return {
			lastActivity: '',
			lastPulse: '',
			loopActive: false,
			currentMission: '',
			missionsCompleted: 0,
			freezesDetected: 0,
			faultsDetected: 0,
			sessionStart: new Date().toISOString(),
			armed: false,
			lastTriggerReason: '',
			loopPid: null,
		};
	}

	private saveState(): void {
		try {
			fs.writeFileSync(this.stateFilePath, JSON.stringify(this.state, null, 2), 'utf-8');
		} catch { /* best-effort */ }
	}

	// ─── Metrics Export ─────────────────────────────────────────────────

	/** Export behavioral metrics for the benchmark system */
	getMetrics(): BehavioralMetrics {
		const now = new Date();
		const sessionStart = this.state.sessionStart ? new Date(this.state.sessionStart) : now;
		const sessionDurationMs = now.getTime() - sessionStart.getTime();

		// Load mission results from metrics file
		let missionResults: MissionResult[] = [];
		let missionDurations: number[] = [];
		try {
			if (fs.existsSync(this.metricsFilePath)) {
				const data = JSON.parse(fs.readFileSync(this.metricsFilePath, 'utf-8'));
				missionResults = data.missionResults ?? [];
				missionDurations = missionResults.map(r => r.durationMs);
			}
		} catch { /* fresh */ }

		const avgDuration = missionDurations.length > 0
			? missionDurations.reduce((a, b) => a + b, 0) / missionDurations.length
			: 0;

		return {
			timestamp: now.toISOString(),
			sessionDuration: sessionDurationMs,
			missionsAttempted: missionResults.length,
			missionsCompleted: this.state.missionsCompleted,
			missionsFailed: missionResults.filter(r => !r.success).length,
			freezesDetected: this.state.freezesDetected,
			faultsDetected: this.state.faultsDetected,
			autoRecoveries: this.state.freezesDetected + this.state.faultsDetected,
			avgMissionDuration: avgDuration,
			missionDurations,
			missionResults,
			uptime: sessionDurationMs / 1000,
		};
	}

	/** Record a mission result to the metrics file */
	recordMissionResult(result: MissionResult): void {
		try {
			let data: { missionResults: MissionResult[] } = { missionResults: [] };
			if (fs.existsSync(this.metricsFilePath)) {
				data = JSON.parse(fs.readFileSync(this.metricsFilePath, 'utf-8'));
			}
			data.missionResults.push(result);
			// Keep last 500 results
			if (data.missionResults.length > 500) {
				data.missionResults = data.missionResults.slice(-500);
			}
			fs.writeFileSync(this.metricsFilePath, JSON.stringify(data, null, 2), 'utf-8');
		} catch { /* best-effort */ }
	}
}
