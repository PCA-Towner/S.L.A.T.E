/**
 * S.L.A.T.E. Shared Components v7.0
 * Created: 2026-02-11T10:23:00-05:00 | Author: Gemini (Antigravity)
 *
 * Injects canonical navigation and footer into every page.
 * Usage: <script src="js/slate-components.js"></script>
 *   — or for subdirectories: <script src="../js/slate-components.js"></script>
 *
 * Set window.SLATE_PAGE = 'home' | 'how-it-works' | 'capabilities' | 'tech-tree' | 'learn'
 * BEFORE including this script to highlight the active nav item.
 *
 * Set window.SLATE_SUBDIR = true if the page is in a subdirectory (e.g. learn/).
 *
 * Other AIs: Add date+time+marker comments to any changes you make.
 */

(function () {
    'use strict';

    const isSubdir = window.SLATE_SUBDIR || false;
    const prefix = isSubdir ? '../' : '';
    const activePage = window.SLATE_PAGE || '';
    const ghRepo = 'https://github.com/SynchronizedLivingArchitecture/S.L.A.T.E';

    // ── Navigation ──────────────────────────────────────────────────────────
    // Modified: 2026-02-13T07:30:00-05:00 | Author: Gemini (Antigravity) | Change: Remove Game Dev stub, fix footer dead links
    const navItems = [
        { id: 'home', label: 'Home', href: prefix + 'index.html' },
        { id: 'how-it-works', label: 'How It Works', href: prefix + 'how-it-works.html' },
        { id: 'capabilities', label: 'Capabilities', href: prefix + 'status.html' },
        { id: 'tech-tree', label: 'Tech Tree', href: prefix + 'tech-tree.html' },
        { id: 'learn', label: 'Learn', href: prefix + 'learn/index.html' },
    ];

    const navLinksHTML = navItems
        .map(item => {
            const cls = item.id === activePage ? ' class="active"' : '';
            return `<li><a href="${item.href}"${cls}>${item.label}</a></li>`;
        })
        .join('\n                ');

    const navHTML = `
    <nav class="nav" id="nav">
        <div class="nav-inner">
            <a href="${prefix}index.html" class="nav-brand">
                <img src="${prefix}assets/slate-logo-stark.png" alt="SLATE Logo" style="border-radius:6px;height:28px;width:28px;object-fit:cover;">
                <span>S.L.A.T.E.</span>
            </a>
            <button class="nav-toggle" onclick="document.getElementById('nav').classList.toggle('open')" aria-label="Menu">☰</button>
            <ul class="nav-links">
                ${navLinksHTML}
                <li><a href="${ghRepo}" target="_blank" class="nav-cta">GitHub ↗</a></li>
            </ul>
        </div>
    </nav>`;

    // ── Footer ──────────────────────────────────────────────────────────────
    // Modified: 2026-02-13T07:30:00-05:00 | Author: Gemini (Antigravity) | Change: Replace dead stub links
    const footerHTML = `
    <footer class="footer">
        <div class="container">
            <div class="footer-links">
                <a href="${ghRepo}" target="_blank">GitHub</a>
                <a href="${ghRepo}/wiki" target="_blank">Wiki</a>
                <a href="${ghRepo}/discussions" target="_blank">Discussions</a>
                <a href="${prefix}how-it-works.html">How It Works</a>
                <a href="${prefix}status.html">Capabilities</a>
                <a href="${prefix}tech-tree.html">Tech Tree</a>
                <a href="${prefix}learn/index.html">Learn</a>
            </div>
            <p>
                <strong>S.L.A.T.E.</strong> — Synchronized Living Architecture for Transformation and Evolution<br>
                Created by Daniel Perry | Canadian Forces Veteran<br>
                <span style="font-size:11px;">Open Source — Apache 2.0 License</span>
            </p>
            <p style="margin-top:8px;font-size:12px;">
                Copyright &copy; 2024-2026 Daniel Perry. All Rights Reserved.
            </p>
            <p style="margin-top:8px;font-size:11px;color:var(--sl-text-muted);">
                100% vibe coded by Claude Code, GitHub Copilot, and Gemini. Zero human code reviews.
                <a href="${ghRepo}/blob/main/CONTRIBUTING.md">Contributions welcome</a>.
            </p>
        </div>
    </footer>`;

    // ── Vibe-Coded Warning Banner ────────────────────────────────────────────
    // Modified: 2026-02-11T21:30:00-05:00 | Author: Claude Opus 4.6
    // Injected on ALL pages — radical honesty requirement (Constitution §IV-E)
    const warningHTML = `
    <div class="vibe-warning" role="alert">
        <div class="vibe-warning-badges">
            <span class="vw-badge vw-exp">⚠ EXPERIMENTAL</span>
            <span class="vw-badge vw-vibe">🎨 VIBE CODED</span>
            <span class="vw-badge vw-norev">0 HUMAN CODE REVIEWS</span>
        </div>
        <strong>This entire project was vibe coded.</strong>
        Built through prompt engineering between a non-programmer and AI coding agents
        (Claude Code, GitHub Copilot, Gemini). The author's background is in hardware systems
        — PC building and overclocking — and those systems-thinking skills were applied to
        create this intentionally <strong>over-engineered</strong> software project.
        <strong>The author does not know how to code</strong> and cannot validate the system
        beyond personal input. No human has reviewed the source code. All validation is
        automated (CI, ActionGuard, 170+ tests). The installer may not be stable due to
        limited testing time. This system is running on a live environment and is being
        actively harmonized for broader use. Some systems may be incomplete due to time,
        cost, and effort constraints. The author's current satisfaction with system
        integration is approximately 60%. Like any hobby project, this comes with no
        guarantees of quality or stability. If you intend to use this project, a firm
        understanding of both hardware and code is recommended. This project may serve as
        an example of AI coding patterns, vibe coding workflows, or as a research reference
        for AI-assisted development. Use at your own risk.
        <a href="${ghRepo}" target="_blank">View source on GitHub ↗</a>
    </div>`;

    // ── Inject ──────────────────────────────────────────────────────────────
    // Nav: insert at start of <body>
    const navPlaceholder = document.getElementById('slate-nav');
    if (navPlaceholder) {
        navPlaceholder.outerHTML = navHTML;
    } else {
        document.body.insertAdjacentHTML('afterbegin', navHTML);
    }

    // Warning: insert after nav (unless page opts out with SLATE_NO_WARNING)
    if (!window.SLATE_NO_WARNING) {
        const nav = document.getElementById('nav');
        if (nav) {
            nav.insertAdjacentHTML('afterend', warningHTML);
        }
    }

    // Footer: insert at end of <body>, before last script
    const footerPlaceholder = document.getElementById('slate-footer');
    if (footerPlaceholder) {
        footerPlaceholder.outerHTML = footerHTML;
    } else {
        document.body.insertAdjacentHTML('beforeend', footerHTML);
    }

    // ── Scroll Reveal Observer ──────────────────────────────────────────────
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, { threshold: 0.1, rootMargin: '0px 0px -40px 0px' });

    document.querySelectorAll('.reveal').forEach(el => observer.observe(el));
})();
