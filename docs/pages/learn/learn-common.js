// Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: SLATE Learn Center — shared JS for issue reporting, progress tracking, interactive tutorials
// SECURITY: All data stored in localStorage only. No telemetry. No tracking. No data leaves the browser.

'use strict';

/* ═══════════════════════════════════════════════════════════════════════════════
   SLATE LEARN CENTER — Common JavaScript
   ═══════════════════════════════════════════════════════════════════════════════
   Features:
   1. Issue Reporting System — logs issues to localStorage, exports as JSON for SLATE ingestion
   2. Progress Tracking — tracks lesson completion per-user in localStorage
   3. Interactive Quiz Engine — powers embedded quizzes in lessons
   4. Code Sandbox — safe code preview with syntax highlighting
   5. Animated Diagram Controller — manages CSS animation states
   ═══════════════════════════════════════════════════════════════════════════════ */

// ─── ISSUE REPORTING SYSTEM ─────────────────────────────────────────────────
const SlateIssueReporter = {
    STORAGE_KEY: 'slate_learn_issues',
    MAX_ISSUES: 200,

    getIssues() {
        try {
            return JSON.parse(localStorage.getItem(this.STORAGE_KEY) || '[]');
        } catch { return []; }
    },

    report(issue) {
        const issues = this.getIssues();
        const entry = {
            id: `ISS-${Date.now().toString(36).toUpperCase()}`,
            timestamp: new Date().toISOString(),
            page: window.location.pathname,
            lesson: document.title,
            type: issue.type || 'bug',        // bug | content | suggestion | accessibility
            severity: issue.severity || 'low', // low | medium | high
            description: issue.description || '',
            element: issue.element || '',
            userAgent: navigator.userAgent,
            resolved: false
        };
        issues.unshift(entry);
        if (issues.length > this.MAX_ISSUES) issues.length = this.MAX_ISSUES;
        localStorage.setItem(this.STORAGE_KEY, JSON.stringify(issues));
        return entry.id;
    },

    exportForSlate() {
        const issues = this.getIssues().filter(i => !i.resolved);
        return JSON.stringify({
            exported: new Date().toISOString(),
            source: 'slate-learn-center',
            version: '1.0.0',
            count: issues.length,
            issues
        }, null, 2);
    },

    clearResolved() {
        const issues = this.getIssues().filter(i => !i.resolved);
        localStorage.setItem(this.STORAGE_KEY, JSON.stringify(issues));
    },

    getCount() {
        return this.getIssues().filter(i => !i.resolved).length;
    }
};

// ─── PROGRESS TRACKING ──────────────────────────────────────────────────────
const SlateProgress = {
    STORAGE_KEY: 'slate_learn_progress',

    getProgress() {
        try {
            return JSON.parse(localStorage.getItem(this.STORAGE_KEY) || '{}');
        } catch { return {}; }
    },

    markComplete(lessonId, sectionId) {
        const progress = this.getProgress();
        if (!progress[lessonId]) progress[lessonId] = { sections: {}, startedAt: new Date().toISOString() };
        progress[lessonId].sections[sectionId] = {
            completedAt: new Date().toISOString()
        };
        localStorage.setItem(this.STORAGE_KEY, JSON.stringify(progress));
        this.updateUI();
    },

    isComplete(lessonId, sectionId) {
        const progress = this.getProgress();
        return !!(progress[lessonId]?.sections?.[sectionId]);
    },

    getLessonPercent(lessonId, totalSections) {
        const progress = this.getProgress();
        if (!progress[lessonId]) return 0;
        const done = Object.keys(progress[lessonId].sections).length;
        return Math.round((done / totalSections) * 100);
    },

    updateUI() {
        document.querySelectorAll('[data-progress-check]').forEach(el => {
            const [lesson, section] = el.dataset.progressCheck.split(':');
            if (this.isComplete(lesson, section)) {
                el.classList.add('completed');
                el.querySelector('.check-icon')?.classList.add('checked');
            }
        });
    }
};

// ─── INTERACTIVE QUIZ ENGINE ─────────────────────────────────────────────────
const SlateQuiz = {
    check(quizId) {
        const quiz = document.getElementById(quizId);
        if (!quiz) return;
        const questions = quiz.querySelectorAll('.quiz-question');
        let correct = 0;
        let total = questions.length;

        questions.forEach(q => {
            const selected = q.querySelector('input:checked');
            const feedback = q.querySelector('.quiz-feedback');
            if (!selected) {
                if (feedback) { feedback.textContent = 'Please select an answer.'; feedback.className = 'quiz-feedback warning'; }
                return;
            }
            const isCorrect = selected.dataset.correct === 'true';
            if (isCorrect) {
                correct++;
                q.classList.add('correct');
                q.classList.remove('incorrect');
                if (feedback) { feedback.textContent = '✓ Correct!'; feedback.className = 'quiz-feedback correct'; }
            } else {
                q.classList.add('incorrect');
                q.classList.remove('correct');
                const correctAnswer = q.querySelector('[data-correct="true"]');
                if (feedback) {
                    feedback.textContent = `✗ The correct answer is: ${correctAnswer?.parentElement?.textContent?.trim() || 'See explanation above.'}`;
                    feedback.className = 'quiz-feedback incorrect';
                }
            }
        });

        const result = quiz.querySelector('.quiz-result');
        if (result) {
            const pct = Math.round((correct / total) * 100);
            result.textContent = `Score: ${correct}/${total} (${pct}%)`;
            result.className = `quiz-result ${pct >= 80 ? 'pass' : pct >= 50 ? 'partial' : 'fail'}`;
            if (pct >= 80) {
                const lessonId = quiz.dataset.lesson;
                const sectionId = quiz.dataset.section;
                if (lessonId && sectionId) SlateProgress.markComplete(lessonId, sectionId);
            }
        }
    }
};

// ─── CODE SANDBOX ────────────────────────────────────────────────────────────
const SlateSandbox = {
    init() {
        document.querySelectorAll('.sandbox-run').forEach(btn => {
            btn.addEventListener('click', () => {
                const sandbox = btn.closest('.code-sandbox');
                const code = sandbox?.querySelector('code, .sandbox-code')?.textContent;
                const output = sandbox?.querySelector('.sandbox-output');
                if (!output || !code) return;
                output.textContent = '▸ This is a preview-only sandbox. Code is not executed for security.\n▸ Copy the code and try it in your local environment!';
                output.classList.add('visible');
            });
        });
    }
};

// ─── ISSUE REPORT MODAL ─────────────────────────────────────────────────────
function createIssueModal() {
    if (document.getElementById('slate-issue-modal')) return;

    const modal = document.createElement('div');
    modal.id = 'slate-issue-modal';
    modal.className = 'issue-modal';
    modal.innerHTML = `
        <div class="issue-modal-backdrop" onclick="closeIssueModal()"></div>
        <div class="issue-modal-content">
            <h3>⚑ Report an Issue</h3>
            <p class="issue-modal-hint">Found a problem? Let us know. Issues are stored locally and picked up by SLATE when it has capacity.</p>
            <label>Type</label>
            <select id="issue-type">
                <option value="bug">Bug — Something isn't working</option>
                <option value="content">Content — Incorrect or unclear info</option>
                <option value="suggestion">Suggestion — Improvement idea</option>
                <option value="accessibility">Accessibility — Hard to use/read</option>
            </select>
            <label>Severity</label>
            <select id="issue-severity">
                <option value="low">Low — Minor inconvenience</option>
                <option value="medium">Medium — Impacts learning</option>
                <option value="high">High — Blocks progress</option>
            </select>
            <label>Description</label>
            <textarea id="issue-desc" rows="4" placeholder="Describe what happened or what could be improved..."></textarea>
            <div class="issue-modal-actions">
                <button class="sat-btn sat-btn-decline" onclick="closeIssueModal()">Cancel</button>
                <button class="sat-btn sat-btn-primary" onclick="submitIssue()">Submit Report</button>
            </div>
            <div id="issue-confirm" class="issue-confirm"></div>
        </div>
    `;
    document.body.appendChild(modal);
}

function openIssueModal() {
    createIssueModal();
    document.getElementById('slate-issue-modal').classList.add('open');
}

function closeIssueModal() {
    document.getElementById('slate-issue-modal')?.classList.remove('open');
}

function submitIssue() {
    const desc = document.getElementById('issue-desc')?.value?.trim();
    if (!desc) {
        document.getElementById('issue-confirm').textContent = 'Please describe the issue.';
        document.getElementById('issue-confirm').className = 'issue-confirm warning';
        return;
    }
    const id = SlateIssueReporter.report({
        type: document.getElementById('issue-type')?.value,
        severity: document.getElementById('issue-severity')?.value,
        description: desc
    });
    document.getElementById('issue-confirm').textContent = `✓ Issue ${id} logged. SLATE will review it when available.`;
    document.getElementById('issue-confirm').className = 'issue-confirm success';
    document.getElementById('issue-desc').value = '';
    setTimeout(closeIssueModal, 2500);
}

function exportIssues() {
    const json = SlateIssueReporter.exportForSlate();
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `slate-learn-issues-${new Date().toISOString().slice(0,10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
}

// ─── SECTION COMPLETION BUTTONS ──────────────────────────────────────────────
function initSectionButtons() {
    document.querySelectorAll('.section-complete-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const lesson = btn.dataset.lesson;
            const section = btn.dataset.section;
            SlateProgress.markComplete(lesson, section);
            btn.textContent = '✓ Section Complete';
            btn.classList.add('completed');
            btn.disabled = true;
            updateLessonProgress(lesson);
        });
    });
}

function updateLessonProgress(lessonId) {
    const bar = document.querySelector(`.lesson-progress-fill[data-lesson="${lessonId}"]`);
    const total = document.querySelectorAll(`[data-lesson="${lessonId}"].section-complete-btn`).length;
    if (bar && total) {
        const pct = SlateProgress.getLessonPercent(lessonId, total);
        bar.style.width = pct + '%';
        const label = document.querySelector(`.progress-label[data-lesson="${lessonId}"]`);
        if (label) label.textContent = pct + '% Complete';
    }
}

// ─── ANIMATED DIAGRAM CONTROLLER ─────────────────────────────────────────────
function initAnimatedDiagrams() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate');
            }
        });
    }, { threshold: 0.3 });

    document.querySelectorAll('.anim-diagram').forEach(el => observer.observe(el));
}

// ─── INIT ────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    SlateSandbox.init();
    SlateProgress.updateUI();
    initSectionButtons();
    initAnimatedDiagrams();

    // Restore completed states for section buttons
    document.querySelectorAll('.section-complete-btn').forEach(btn => {
        const lesson = btn.dataset.lesson;
        const section = btn.dataset.section;
        if (SlateProgress.isComplete(lesson, section)) {
            btn.textContent = '✓ Section Complete';
            btn.classList.add('completed');
            btn.disabled = true;
        }
    });
});
