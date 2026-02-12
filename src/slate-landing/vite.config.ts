import { defineConfig } from 'vite';

// Modified: 2026-02-11T22:00:00Z | Author: COPILOT | Change: Vite config for Phaser landing page
// Modified: 2026-02-12T03:00:00Z | Author: COPILOT | Change: Set base path for GitHub Pages deployment

export default defineConfig({
    base: process.env.PAGES_BASE ?? '/S.L.A.T.E/',
    build: {
        outDir: 'dist',
        assetsDir: 'assets',
        sourcemap: false,
        minify: 'esbuild',
        rollupOptions: {
            output: {
                manualChunks: {
                    phaser: ['phaser']
                }
            }
        }
    },
    server: {
        port: 3000,
        host: '127.0.0.1',
        strictPort: true
    },
    preview: {
        port: 3000,
        host: '127.0.0.1'
    }
});
