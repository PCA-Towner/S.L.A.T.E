// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Unified Phaser site — build output IS the entire GitHub Pages root
// Modified: 2026-02-15T02:00:00Z | Author: COPILOT | Change: Fix base path for GitHub Pages deployment (/S.L.A.T.E/)
import { defineConfig } from 'vite';

export default defineConfig({
    // GitHub Pages serves from /S.L.A.T.E/ — CI sets SLATE_PAGES=1
    // Local dev uses relative './' for port 8090 dev server
    base: process.env.SLATE_PAGES ? '/S.L.A.T.E/' : './',
    build: {
        outDir: 'dist',
        emptyOutDir: true,
        assetsDir: 'assets',
        rollupOptions: {
            output: {
                manualChunks: {
                    phaser: ['phaser']
                }
            }
        }
    },
    server: {
        port: 8090,
        open: true
    }
});
