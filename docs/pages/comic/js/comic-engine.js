/**
 * The Forge of SLATE: Origins — Interactive Comic Book Engine
 * Modified: 2026-02-11T14:30:00-05:00 | Author: Gemini (Antigravity)
 * Other AIs: add date+marker to your changes too
 *
 * Choose-your-own-adventure comic engine with:
 * - Branching story navigation
 * - Panel-by-panel scroll reveal with IntersectionObserver
 * - Canvas-based animated panels (fire, gears, sparks)
 * - localStorage state persistence
 * - Character-specific dialogue rendering
 * - Reading progress tracking
 */

(function ComicEngine() {
    'use strict';

    // ── State ───────────────────────────────────────────────────────
    let storyData = null;
    let currentPageIndex = 0;
    let currentPath = [];       // ['prologue', 'act1', 'act2', 'branch1']
    let branchChoices = {};     // { branch1: 'pursue_tinker', act4: 'destroy_machine' }
    let readingStarted = false;
    const STORAGE_KEY = 'slate_comic_state';

    // ── DOM References ──────────────────────────────────────────────
    const titlePage = document.getElementById('comic-title-page');
    const readerContainer = document.getElementById('comic-reader');
    const progressFill = document.getElementById('comic-progress-fill');
    const pageCounter = document.getElementById('comic-page-counter');
    const startBtn = document.getElementById('comic-start-btn');
    const restartBtn = document.getElementById('comic-restart-btn');

    // ── Init ────────────────────────────────────────────────────────
    async function init() {
        try {
            const resp = await fetch('data/story.json');
            storyData = await resp.json();
            populateTitlePage();
            loadState();

            if (readingStarted && currentPath.length > 0) {
                showReader();
                renderPath();
            }

            if (startBtn) startBtn.addEventListener('click', startReading);
            if (restartBtn) restartBtn.addEventListener('click', restartReading);

            setupScrollObserver();
            setupProgressTracker();
        } catch (err) {
            console.error('Comic Engine: Failed to load story data', err);
        }
    }

    // ── Title Page ──────────────────────────────────────────────────
    function populateTitlePage() {
        if (!storyData) return;

        const charGallery = document.getElementById('comic-characters');
        if (charGallery) {
            charGallery.innerHTML = '';
            for (const [key, char] of Object.entries(storyData.characters)) {
                const card = document.createElement('div');
                card.className = 'comic-char-card';
                card.innerHTML = `
                    <div class="comic-char-icon" style="border-color: ${char.color}">
                        ${char.icon}
                    </div>
                    <div class="comic-char-name" style="color: ${char.color}">${char.name}</div>
                    <div class="comic-char-role">${char.role}</div>
                `;
                charGallery.appendChild(card);
            }
        }
    }

    // ── Start / Restart ─────────────────────────────────────────────
    function startReading() {
        readingStarted = true;
        // Determine initial linear path up to first branch
        currentPath = buildLinearPath();
        saveState();
        showReader();
        renderPath();
    }

    function restartReading() {
        readingStarted = false;
        currentPath = [];
        branchChoices = {};
        localStorage.removeItem(STORAGE_KEY);
        readerContainer.innerHTML = '';
        readerContainer.style.display = 'none';
        titlePage.style.display = '';
        window.scrollTo(0, 0);
    }

    function showReader() {
        if (titlePage) titlePage.style.display = 'none';
        if (readerContainer) readerContainer.style.display = 'block';
    }

    // ── Path Building ───────────────────────────────────────────────
    function buildLinearPath() {
        // Build the story path up to the first unresolved branch
        const path = [];
        const pages = storyData.pages;

        for (const page of pages) {
            // Skip branch-specific pages unless we've chosen that branch
            if (page.id.startsWith('act3_') || page.id.startsWith('epilogue_')) {
                continue;
            }
            path.push(page.id);
            if (page.branch) break; // Stop at first branch
        }
        return path;
    }

    function getPageById(id) {
        return storyData.pages.find(p => p.id === id);
    }

    function resolveBranch(branchPageId, choiceId) {
        branchChoices[branchPageId] = choiceId;
        const page = getPageById(branchPageId);
        if (!page || !page.branch) return;

        const choice = page.branch.options.find(o => o.id === choiceId);
        if (!choice || !choice.next) return;

        // Add the chosen path page
        currentPath.push(choice.next);

        // After act3 branches, both lead to act4
        const nextPage = getPageById(choice.next);
        if (nextPage) {
            // Find subsequent pages in order
            const allIds = storyData.pages.map(p => p.id);
            const nextIdx = allIds.indexOf(choice.next);
            // After act3 variant, go to act4 (Tinker's Truth)
            if (choice.next.startsWith('act3_')) {
                if (!currentPath.includes('act4')) {
                    currentPath.push('act4');
                }
            }
        }

        saveState();
        renderPath();
    }

    // ── Rendering ───────────────────────────────────────────────────
    function renderPath() {
        if (!readerContainer || !storyData) return;
        readerContainer.innerHTML = '';

        for (const pageId of currentPath) {
            const page = getPageById(pageId);
            if (!page) continue;
            renderStoryPage(page);
        }

        updatePageCounter();
        setupScrollObserver();
        initAnimatedPanels();
    }

    function renderStoryPage(page) {
        // Chapter header
        const header = document.createElement('div');
        header.className = 'comic-chapter-header';
        header.innerHTML = `
            <div class="comic-chapter-label">${storyData.title}</div>
            <h2 class="comic-chapter-title">${page.chapter}</h2>
        `;
        readerContainer.appendChild(header);

        // Panels
        const pageContainer = document.createElement('div');
        pageContainer.className = 'comic-page';
        pageContainer.dataset.pageId = page.id;

        for (const panel of page.panels) {
            pageContainer.appendChild(renderPanel(panel, page));
        }

        readerContainer.appendChild(pageContainer);

        // Branch decision point
        if (page.branch) {
            if (branchChoices[page.id]) {
                // Already chosen — show selected choice
                const chosen = page.branch.options.find(o => o.id === branchChoices[page.id]);
                const chosenDiv = document.createElement('div');
                chosenDiv.className = 'comic-branch';
                chosenDiv.innerHTML = `
                    <div class="comic-branch-prompt">${page.branch.prompt}</div>
                    <div class="comic-branch-options">
                        <div class="comic-branch-btn" style="border-color: var(--comic-copper); opacity: 0.7; cursor: default;">
                            <span class="comic-branch-btn-text">✓ ${chosen.text}</span>
                            <span class="comic-branch-btn-consequence">${chosen.consequence}</span>
                        </div>
                    </div>
                `;
                readerContainer.appendChild(chosenDiv);
            } else {
                // Show choice buttons
                const branchDiv = document.createElement('div');
                branchDiv.className = 'comic-branch';
                branchDiv.innerHTML = `<div class="comic-branch-prompt">${page.branch.prompt}</div>`;

                const optionsDiv = document.createElement('div');
                optionsDiv.className = 'comic-branch-options';

                for (const option of page.branch.options) {
                    const btn = document.createElement('button');
                    btn.className = 'comic-branch-btn';
                    btn.innerHTML = `
                        <span class="comic-branch-btn-text">${option.text}</span>
                        <span class="comic-branch-btn-consequence">${option.consequence}</span>
                    `;
                    btn.addEventListener('click', () => {
                        resolveBranch(page.id, option.id);
                    });
                    optionsDiv.appendChild(btn);
                }

                branchDiv.appendChild(optionsDiv);
                readerContainer.appendChild(branchDiv);
            }
        }

        // Ending card
        if (page.ending) {
            const endDiv = document.createElement('div');
            endDiv.className = 'comic-ending';
            endDiv.innerHTML = `
                <div class="comic-ending-text">${page.ending.text}</div>
                <a href="${page.ending.link}" class="comic-ending-link">
                    ${page.ending.linkText}
                </a>
                <div style="margin-top: 20px;">
                    <button id="comic-restart-inline" class="comic-start-btn" style="background: transparent; border: 1px solid var(--comic-panel-border); box-shadow: none; font-size: 13px; padding: 10px 24px;">
                        ← Read Again (Different Path)
                    </button>
                </div>
            `;
            readerContainer.appendChild(endDiv);

            // Wire up restart
            const restartInline = endDiv.querySelector('#comic-restart-inline');
            if (restartInline) restartInline.addEventListener('click', restartReading);
        }
    }

    function renderPanel(panel, page) {
        const div = document.createElement('div');
        const layout = panel.layout || 'wide';
        const mood = panel.mood || '';
        div.className = `comic-panel layout-${layout}${mood ? ' mood-' + mood : ''}`;
        div.dataset.panelId = panel.id;

        let html = '';

        // Art area with animated canvas or placeholder
        html += `<div class="comic-panel-art">`;

        if (panel.animated && panel.animationType) {
            html += `<canvas class="comic-panel-canvas" data-animation="${panel.animationType}" data-mood="${mood}"></canvas>`;
            // Add FX overlay
            html += `<div class="comic-fx-${panel.animationType}"></div>`;
        } else {
            // Static art placeholder — procedurally generated
            html += `<canvas class="comic-panel-canvas" data-animation="static" data-mood="${mood}"></canvas>`;
        }

        html += `</div>`;

        // Content area
        html += `<div class="comic-panel-content">`;

        // Dialogue
        if (panel.dialogue && panel.dialogue.length > 0) {
            html += `<div class="comic-dialogue">`;
            for (const line of panel.dialogue) {
                const char = storyData.characters[line.character];
                if (!char) continue;
                html += `
                    <div class="comic-speech char-${line.character}">
                        <div class="comic-speech-icon" style="border-color: ${char.color}">
                            ${char.icon}
                        </div>
                        <div class="comic-speech-bubble">
                            <div class="comic-speech-name" style="color: ${char.color}">${char.name}</div>
                            <div class="comic-speech-text">${line.text}</div>
                        </div>
                    </div>
                `;
            }
            html += `</div>`;
        }

        // Narration
        if (panel.narration) {
            html += `<div class="comic-narration">${panel.narration}</div>`;
        }

        html += `</div>`;

        div.innerHTML = html;
        return div;
    }

    // ── Canvas Animations ───────────────────────────────────────────
    function initAnimatedPanels() {
        const canvases = document.querySelectorAll('.comic-panel-canvas');
        canvases.forEach(canvas => {
            const rect = canvas.parentElement.getBoundingClientRect();
            canvas.width = Math.max(rect.width, 400);
            canvas.height = Math.max(rect.height, 250);
            const ctx = canvas.getContext('2d');
            const type = canvas.dataset.animation;
            const mood = canvas.dataset.mood;

            if (type === 'fire') drawFireScene(ctx, canvas.width, canvas.height);
            else if (type === 'gears') drawGearsScene(ctx, canvas.width, canvas.height);
            else if (type === 'lightning') drawLightningScene(ctx, canvas.width, canvas.height);
            else if (type === 'fog') drawFogScene(ctx, canvas.width, canvas.height);
            else if (type === 'combat') drawCombatScene(ctx, canvas.width, canvas.height);
            else if (type === 'sparks') drawSparksScene(ctx, canvas.width, canvas.height);
            else drawStaticScene(ctx, canvas.width, canvas.height, mood);
        });
    }

    // ── Scene Renderers (procedural art) ────────────────────────────
    // These create atmospheric backgrounds in the style of the Da Vinci/Turner fusion

    function drawStaticScene(ctx, w, h, mood) {
        // Base gradient based on mood
        const gradients = {
            warm: ['#2D1F15', '#1A140F', '#3D2A1A'],
            dark: ['#1A0808', '#0A0505', '#2A1010'],
            tense: ['#1A1008', '#0F0A05', '#2A1A10'],
            grief: ['#0D1520', '#0A0F18', '#15202D'],
            melancholy: ['#141210', '#0A0908', '#1E1C1A'],
            relief: ['#0F1A10', '#0A140B', '#152A15'],
            resolve: ['#1A1510', '#0F0D08', '#2D2515'],
            dread: ['#1A0505', '#100303', '#250808'],
            action: ['#1A1510', '#0F0B05', '#2D2010'],
            wonder: ['#0D151A', '#080F14', '#15202A'],
            complex: ['#15101A', '#0D0A14', '#201520'],
            empathy: ['#1A1510', '#14100D', '#252018'],
            hope: ['#101A15', '#0A140F', '#15251A'],
            triumph: ['#1A1808', '#141005', '#2D2A10'],
            bittersweet: ['#1A1210', '#140F0D', '#251A15']
        };

        const colors = gradients[mood] || gradients.warm;

        // Sky gradient
        const skyGrad = ctx.createLinearGradient(0, 0, 0, h);
        skyGrad.addColorStop(0, colors[0]);
        skyGrad.addColorStop(0.5, colors[1]);
        skyGrad.addColorStop(1, colors[2]);
        ctx.fillStyle = skyGrad;
        ctx.fillRect(0, 0, w, h);

        // Blueprint grid overlay
        ctx.strokeStyle = 'rgba(184, 90, 60, 0.04)';
        ctx.lineWidth = 0.5;
        for (let x = 0; x < w; x += 32) {
            ctx.beginPath();
            ctx.moveTo(x, 0);
            ctx.lineTo(x, h);
            ctx.stroke();
        }
        for (let y = 0; y < h; y += 32) {
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(w, y);
            ctx.stroke();
        }

        // Atmospheric particles
        for (let i = 0; i < 30; i++) {
            const px = Math.random() * w;
            const py = Math.random() * h;
            const r = Math.random() * 2 + 0.5;
            const alpha = Math.random() * 0.15 + 0.02;
            ctx.beginPath();
            ctx.arc(px, py, r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(184, 90, 60, ${alpha})`;
            ctx.fill();
        }

        // Vignette
        const vigGrad = ctx.createRadialGradient(w / 2, h / 2, w * 0.3, w / 2, h / 2, w * 0.7);
        vigGrad.addColorStop(0, 'transparent');
        vigGrad.addColorStop(1, 'rgba(0, 0, 0, 0.4)');
        ctx.fillStyle = vigGrad;
        ctx.fillRect(0, 0, w, h);
    }

    function drawFireScene(ctx, w, h) {
        // Dark base
        const grad = ctx.createLinearGradient(0, 0, 0, h);
        grad.addColorStop(0, '#1A0505');
        grad.addColorStop(0.3, '#2A0808');
        grad.addColorStop(0.6, '#3A1508');
        grad.addColorStop(1, '#1A0A05');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);

        // Turner-style swirling sky
        for (let i = 0; i < 8; i++) {
            const cx = w * (0.2 + Math.random() * 0.6);
            const cy = h * (0.1 + Math.random() * 0.4);
            const rx = Math.random() * 200 + 100;
            const ry = Math.random() * 100 + 50;
            const swirl = ctx.createRadialGradient(cx, cy, 0, cx, cy, rx);
            swirl.addColorStop(0, `rgba(239, ${Math.floor(68 + Math.random() * 100)}, ${Math.floor(30 + Math.random() * 40)}, 0.15)`);
            swirl.addColorStop(1, 'transparent');
            ctx.fillStyle = swirl;
            ctx.beginPath();
            ctx.ellipse(cx, cy, rx, ry, Math.random() * Math.PI, 0, Math.PI * 2);
            ctx.fill();
        }

        // Fire glow from bottom
        const fireGrad = ctx.createLinearGradient(0, h, 0, h * 0.5);
        fireGrad.addColorStop(0, 'rgba(232, 168, 76, 0.3)');
        fireGrad.addColorStop(0.5, 'rgba(184, 90, 60, 0.1)');
        fireGrad.addColorStop(1, 'transparent');
        ctx.fillStyle = fireGrad;
        ctx.fillRect(0, 0, w, h);

        // Fire particles
        for (let i = 0; i < 40; i++) {
            const px = Math.random() * w;
            const py = h - Math.random() * h * 0.6;
            const r = Math.random() * 3 + 1;
            ctx.beginPath();
            ctx.arc(px, py, r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(${200 + Math.floor(Math.random() * 55)}, ${100 + Math.floor(Math.random() * 100)}, ${20 + Math.floor(Math.random() * 40)}, ${0.1 + Math.random() * 0.3})`;
            ctx.fill();
        }

        // Silhouette ground
        ctx.fillStyle = '#0A0303';
        ctx.beginPath();
        ctx.moveTo(0, h * 0.85);
        for (let x = 0; x <= w; x += 20) {
            ctx.lineTo(x, h * 0.85 - Math.random() * 30 - (Math.sin(x * 0.02) * 15));
        }
        ctx.lineTo(w, h);
        ctx.lineTo(0, h);
        ctx.closePath();
        ctx.fill();
    }

    function drawGearsScene(ctx, w, h) {
        // Workshop background
        const grad = ctx.createLinearGradient(0, 0, 0, h);
        grad.addColorStop(0, '#1A1508');
        grad.addColorStop(1, '#0F0D08');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);

        // Blueprint grid
        ctx.strokeStyle = 'rgba(184, 90, 60, 0.06)';
        ctx.lineWidth = 0.5;
        for (let x = 0; x < w; x += 24) {
            ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
        }
        for (let y = 0; y < h; y += 24) {
            ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
        }

        // Da Vinci-style gear drawings
        function drawGear(cx, cy, radius, teeth) {
            ctx.save();
            ctx.translate(cx, cy);
            ctx.strokeStyle = 'rgba(184, 90, 60, 0.12)';
            ctx.lineWidth = 1.5;
            ctx.beginPath();
            ctx.arc(0, 0, radius * 0.3, 0, Math.PI * 2);
            ctx.stroke();
            ctx.beginPath();
            ctx.arc(0, 0, radius, 0, Math.PI * 2);
            ctx.stroke();
            // Teeth
            for (let i = 0; i < teeth; i++) {
                const angle = (i / teeth) * Math.PI * 2;
                const innerR = radius;
                const outerR = radius + radius * 0.2;
                const toothWidth = Math.PI / teeth * 0.6;
                ctx.beginPath();
                ctx.arc(0, 0, innerR, angle - toothWidth, angle + toothWidth);
                ctx.lineTo(Math.cos(angle + toothWidth) * outerR, Math.sin(angle + toothWidth) * outerR);
                ctx.arc(0, 0, outerR, angle + toothWidth, angle - toothWidth, true);
                ctx.closePath();
                ctx.stroke();
            }
            // Spokes
            for (let i = 0; i < 4; i++) {
                const angle = (i / 4) * Math.PI * 2;
                ctx.beginPath();
                ctx.moveTo(Math.cos(angle) * radius * 0.3, Math.sin(angle) * radius * 0.3);
                ctx.lineTo(Math.cos(angle) * radius * 0.9, Math.sin(angle) * radius * 0.9);
                ctx.stroke();
            }
            ctx.restore();
        }

        drawGear(w * 0.3, h * 0.35, 60, 12);
        drawGear(w * 0.55, h * 0.3, 40, 8);
        drawGear(w * 0.7, h * 0.6, 70, 14);
        drawGear(w * 0.15, h * 0.7, 35, 10);
        drawGear(w * 0.85, h * 0.25, 25, 6);

        // Warm light glow
        const warmGlow = ctx.createRadialGradient(w * 0.4, h * 0.5, 0, w * 0.4, h * 0.5, w * 0.5);
        warmGlow.addColorStop(0, 'rgba(232, 168, 76, 0.06)');
        warmGlow.addColorStop(1, 'transparent');
        ctx.fillStyle = warmGlow;
        ctx.fillRect(0, 0, w, h);
    }

    function drawLightningScene(ctx, w, h) {
        // Stormy sky
        const grad = ctx.createLinearGradient(0, 0, 0, h);
        grad.addColorStop(0, '#050510');
        grad.addColorStop(0.5, '#0A0A1A');
        grad.addColorStop(1, '#0D0D15');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);

        // Cloud masses
        for (let i = 0; i < 5; i++) {
            const cx = Math.random() * w;
            const cy = Math.random() * h * 0.4;
            const cloud = ctx.createRadialGradient(cx, cy, 0, cx, cy, 150);
            cloud.addColorStop(0, 'rgba(30, 30, 50, 0.4)');
            cloud.addColorStop(1, 'transparent');
            ctx.fillStyle = cloud;
            ctx.fillRect(0, 0, w, h);
        }

        // Dragon silhouette suggestion
        ctx.fillStyle = 'rgba(5, 5, 15, 0.7)';
        ctx.beginPath();
        const dw = w * 0.4;
        const dx = w * 0.3;
        const dy = h * 0.2;
        ctx.moveTo(dx, dy);
        ctx.quadraticCurveTo(dx + dw * 0.3, dy - 40, dx + dw * 0.5, dy);
        ctx.quadraticCurveTo(dx + dw * 0.7, dy + 20, dx + dw, dy - 10);
        ctx.lineTo(dx + dw * 0.9, dy + 30);
        ctx.quadraticCurveTo(dx + dw * 0.5, dy + 50, dx + dw * 0.1, dy + 20);
        ctx.closePath();
        ctx.fill();

        // Lightning bolt
        ctx.strokeStyle = 'rgba(152, 193, 217, 0.15)';
        ctx.lineWidth = 2;
        ctx.beginPath();
        let lx = w * 0.55;
        let ly = 0;
        for (let i = 0; i < 8; i++) {
            lx += (Math.random() - 0.5) * 40;
            ly += h / 8;
            ctx.lineTo(lx, ly);
        }
        ctx.stroke();
    }

    function drawFogScene(ctx, w, h) {
        // Deep passage
        const grad = ctx.createLinearGradient(0, 0, 0, h);
        grad.addColorStop(0, '#0D1520');
        grad.addColorStop(1, '#080D15');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);

        // Turner-style atmospheric fog layers
        for (let i = 0; i < 6; i++) {
            const fy = h * 0.3 + i * (h * 0.1);
            const fogGrad = ctx.createLinearGradient(0, fy - 30, 0, fy + 30);
            fogGrad.addColorStop(0, 'transparent');
            fogGrad.addColorStop(0.5, `rgba(152, 193, 217, ${0.03 + i * 0.01})`);
            fogGrad.addColorStop(1, 'transparent');
            ctx.fillStyle = fogGrad;
            ctx.fillRect(0, fy - 30, w, 60);
        }

        // Distant light
        const light = ctx.createRadialGradient(w * 0.5, h * 0.4, 0, w * 0.5, h * 0.4, w * 0.3);
        light.addColorStop(0, 'rgba(184, 90, 60, 0.08)');
        light.addColorStop(1, 'transparent');
        ctx.fillStyle = light;
        ctx.fillRect(0, 0, w, h);

        // Passage walls
        ctx.fillStyle = 'rgba(5, 8, 12, 0.8)';
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(w * 0.2, 0);
        ctx.lineTo(w * 0.35, h);
        ctx.lineTo(0, h);
        ctx.closePath();
        ctx.fill();

        ctx.beginPath();
        ctx.moveTo(w, 0);
        ctx.lineTo(w * 0.8, 0);
        ctx.lineTo(w * 0.65, h);
        ctx.lineTo(w, h);
        ctx.closePath();
        ctx.fill();
    }

    function drawCombatScene(ctx, w, h) {
        // Dynamic action background
        const grad = ctx.createRadialGradient(w * 0.5, h * 0.5, 0, w * 0.5, h * 0.5, w * 0.6);
        grad.addColorStop(0, '#2A1A10');
        grad.addColorStop(1, '#0F0A05');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);

        // Speed lines (Stan Lee style)
        ctx.strokeStyle = 'rgba(184, 90, 60, 0.06)';
        ctx.lineWidth = 1;
        const centerX = w * 0.45;
        const centerY = h * 0.4;
        for (let i = 0; i < 30; i++) {
            const angle = Math.random() * Math.PI * 2;
            const r1 = 80 + Math.random() * 50;
            const r2 = 200 + Math.random() * 300;
            ctx.beginPath();
            ctx.moveTo(centerX + Math.cos(angle) * r1, centerY + Math.sin(angle) * r1);
            ctx.lineTo(centerX + Math.cos(angle) * r2, centerY + Math.sin(angle) * r2);
            ctx.stroke();
        }

        // Impact burst
        const burst = ctx.createRadialGradient(centerX, centerY, 0, centerX, centerY, 100);
        burst.addColorStop(0, 'rgba(232, 168, 76, 0.15)');
        burst.addColorStop(0.5, 'rgba(184, 90, 60, 0.05)');
        burst.addColorStop(1, 'transparent');
        ctx.fillStyle = burst;
        ctx.fillRect(0, 0, w, h);
    }

    function drawSparksScene(ctx, w, h) {
        // Workshop/forge
        drawGearsScene(ctx, w, h);

        // Sparks overlay
        for (let i = 0; i < 50; i++) {
            const sx = w * 0.3 + Math.random() * w * 0.4;
            const sy = h * 0.2 + Math.random() * h * 0.6;
            const r = Math.random() * 2 + 0.5;
            const alpha = Math.random() * 0.4 + 0.1;
            ctx.beginPath();
            ctx.arc(sx, sy, r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(${220 + Math.floor(Math.random() * 35)}, ${150 + Math.floor(Math.random() * 80)}, ${30 + Math.floor(Math.random() * 40)}, ${alpha})`;
            ctx.fill();
        }
    }

    // ── Scroll Observer (panel reveal) ──────────────────────────────
    function setupScrollObserver() {
        const panels = document.querySelectorAll('.comic-panel:not(.visible)');
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.15, rootMargin: '0px 0px -50px 0px' });

        panels.forEach(p => observer.observe(p));
    }

    // ── Progress Tracker ────────────────────────────────────────────
    function setupProgressTracker() {
        window.addEventListener('scroll', () => {
            if (!progressFill) return;
            const scrollTop = window.scrollY;
            const docHeight = document.documentElement.scrollHeight - window.innerHeight;
            const progress = docHeight > 0 ? (scrollTop / docHeight) * 100 : 0;
            progressFill.style.width = `${Math.min(progress, 100)}%`;
        });
    }

    function updatePageCounter() {
        if (pageCounter) {
            pageCounter.textContent = `${currentPath.length} PAGES LOADED`;
        }
    }

    // ── State Persistence ───────────────────────────────────────────
    function saveState() {
        const state = {
            version: 1,
            started: readingStarted,
            path: currentPath,
            choices: branchChoices,
            timestamp: Date.now()
        };
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
        } catch (_) { /* localStorage full — fail silently */ }
    }

    function loadState() {
        try {
            const raw = localStorage.getItem(STORAGE_KEY);
            if (!raw) return;
            const state = JSON.parse(raw);
            if (state.version !== 1) return;
            readingStarted = state.started || false;
            currentPath = state.path || [];
            branchChoices = state.choices || {};
        } catch (_) { /* Corrupt state — start fresh */ }
    }

    // ── Canvas Resize Handler ───────────────────────────────────────
    function handleResize() {
        // Debounced resize for canvas panels
        clearTimeout(handleResize._timer);
        handleResize._timer = setTimeout(() => {
            initAnimatedPanels();
        }, 300);
    }
    window.addEventListener('resize', handleResize);

    // ── Boot ────────────────────────────────────────────────────────
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
