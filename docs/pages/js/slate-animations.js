/**
 * S.L.A.T.E. Animations v1.0
 * Modified: 2026-02-13T07:05:00-05:00 | Author: Gemini (Antigravity)
 * Change: Create lightweight aurora canvas + scroll animations to replace Phaser
 * NOTE: All AIs modifying this file must add a dated comment.
 *
 * Features:
 *  - Aurora particle canvas (60 particles, full-spectrum hue cycling)
 *  - Scroll-triggered stat counter animation
 *  - Tech tree progress bar animation
 *  - Smooth scroll for anchor links
 */

(function () {
    'use strict';

    // ── Aurora Particle Canvas ──────────────────────────────────────────────
    const canvas = document.getElementById('aurora-canvas');
    if (canvas) {
        const ctx = canvas.getContext('2d');
        let particles = [];
        let animationId;
        let elapsed = 0;

        function resize() {
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
        }

        function initParticles() {
            particles = [];
            for (let i = 0; i < 50; i++) {
                particles.push({
                    x: Math.random() * canvas.width,
                    y: Math.random() * canvas.height,
                    vx: (Math.random() - 0.5) * 0.3,
                    vy: (Math.random() - 0.5) * 0.2,
                    size: 1 + Math.random() * 2.5,
                    huePos: Math.random(),
                });
            }
        }

        function hslToRgba(h, s, l, a) {
            // h: 0-360, s: 0-100, l: 0-100
            s /= 100;
            l /= 100;
            const k = n => (n + h / 30) % 12;
            const aa = s * Math.min(l, 1 - l);
            const f = n => l - aa * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)));
            return `rgba(${Math.round(f(0) * 255)}, ${Math.round(f(8) * 255)}, ${Math.round(f(4) * 255)}, ${a})`;
        }

        function sampleAuroraColor(pos) {
            // Aurora spectrum: copper → gold → blue → purple → green → back
            const hue = (pos * 360 + 20) % 360;
            return { h: hue, s: 60, l: 55 };
        }

        function draw(timestamp) {
            elapsed = timestamp / 1000;
            ctx.clearRect(0, 0, canvas.width, canvas.height);

            for (const p of particles) {
                p.x += p.vx;
                p.y += p.vy;
                const alpha = 0.12 + Math.sin(elapsed + p.x * 0.01) * 0.08;

                // Wrap around
                if (p.x < -10) p.x = canvas.width + 10;
                if (p.x > canvas.width + 10) p.x = -10;
                if (p.y < -10) p.y = canvas.height + 10;
                if (p.y > canvas.height + 10) p.y = -10;

                const color = sampleAuroraColor(p.huePos + elapsed * 0.01);
                ctx.beginPath();
                ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
                ctx.fillStyle = hslToRgba(color.h, color.s, color.l, alpha);
                ctx.fill();
            }

            animationId = requestAnimationFrame(draw);
        }

        // Respect reduced motion
        const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
        if (!prefersReducedMotion.matches) {
            resize();
            initParticles();
            animationId = requestAnimationFrame(draw);
            window.addEventListener('resize', () => {
                resize();
            });
        }

        prefersReducedMotion.addEventListener('change', (e) => {
            if (e.matches) {
                cancelAnimationFrame(animationId);
                ctx.clearRect(0, 0, canvas.width, canvas.height);
            } else {
                resize();
                initParticles();
                animationId = requestAnimationFrame(draw);
            }
        });
    }

    // ── Stat Counter Animation ──────────────────────────────────────────────
    const statNumbers = document.querySelectorAll('.stat-number[data-target]');
    const animatedStats = new Set();

    function animateCounter(el) {
        const target = parseInt(el.dataset.target, 10);
        const duration = 1500;
        const start = performance.now();

        function tick(now) {
            const progress = Math.min((now - start) / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
            el.textContent = Math.round(target * eased);
            if (progress < 1) {
                requestAnimationFrame(tick);
            } else {
                el.textContent = target;
            }
        }

        requestAnimationFrame(tick);
    }

    const statObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting && !animatedStats.has(entry.target)) {
                animatedStats.add(entry.target);
                animateCounter(entry.target);
            }
        });
    }, { threshold: 0.5 });

    statNumbers.forEach(el => statObserver.observe(el));

    // ── Tech Tree Progress Bar ──────────────────────────────────────────────
    const techtreeFill = document.getElementById('techtree-fill');
    if (techtreeFill) {
        const ttObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    // 43 specs total — approximately 65% defined/in-progress
                    techtreeFill.style.width = '65%';
                    ttObserver.unobserve(entry.target);
                }
            });
        }, { threshold: 0.3 });
        ttObserver.observe(techtreeFill.parentElement);
    }

    // ── Smooth Scroll for Anchor Links ──────────────────────────────────────
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
                // Update URL without jumping
                history.pushState(null, '', this.getAttribute('href'));
            }
        });
    });

    // ── Live Status Fetch (local dev only) ──────────────────────────────────
    const statusText = document.getElementById('status-text');
    if (statusText) {
        const host = window.location.hostname;
        const isLocal = host === '127.0.0.1' || host === 'localhost';
        if (isLocal) {
            fetch('http://127.0.0.1:8080/api/health', { signal: AbortSignal.timeout(2000) })
                .then(r => r.json())
                .then(data => {
                    statusText.textContent =
                        `${data.status || 'operational'} | ${data.agents || 8} agents | ${data.gpus || 2} GPUs | ${data.models || 11} models`;
                })
                .catch(() => { /* keep default text */ });
        }
    }
})();
