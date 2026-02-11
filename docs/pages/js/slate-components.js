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
    const navItems = [
        { id: 'home', label: 'Home', href: prefix + 'index.html' },
        { id: 'how-it-works', label: 'How It Works', href: prefix + 'how-it-works.html' },
        { id: 'capabilities', label: 'Capabilities', href: prefix + 'status.html' },
        { id: 'tech-tree', label: 'Tech Tree', href: prefix + 'tech-tree.html' },
        { id: 'learn', label: 'Learn', href: prefix + 'learn/index.html' }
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
                <img src="${prefix}assets/slate-logo-v2.svg" alt="SLATE Logo">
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
    const footerHTML = `
    <footer class="footer">
        <div class="container">
            <div class="footer-links">
                <a href="${ghRepo}" target="_blank">GitHub</a>
                <a href="${ghRepo}/wiki" target="_blank">Wiki</a>
                <a href="${ghRepo}/discussions" target="_blank">Discussions</a>
                <a href="${prefix}how-it-works.html">How It Works</a>
                <a href="${prefix}architecture.html">Architecture</a>
                <a href="${prefix}tech-tree.html">Tech Tree</a>
                <a href="${prefix}learn/index.html">Learn</a>
                <a href="${prefix}brand.html">Brand</a>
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
                Built by Claude Code, GitHub Copilot, and Gemini working together.
                <a href="${ghRepo}/blob/main/CONTRIBUTING.md">Contributions welcome</a>.
            </p>
        </div>
    </footer>`;

    // ── Inject ──────────────────────────────────────────────────────────────
    // Nav: insert at start of <body>
    const navPlaceholder = document.getElementById('slate-nav');
    if (navPlaceholder) {
        navPlaceholder.outerHTML = navHTML;
    } else {
        document.body.insertAdjacentHTML('afterbegin', navHTML);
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
