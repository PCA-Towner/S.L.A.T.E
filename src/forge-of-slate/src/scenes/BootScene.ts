// Modified: 2026-02-11 | Author: Claude Opus 4.6 | Change: Dashboard boot — connection check (spec 028 v2)
import Phaser from 'phaser';
import { SLATE } from '../config';

export class BootScene extends Phaser.Scene {
    constructor() {
        super({ key: 'BootScene' });
    }

    create(): void {
        this.checkConnection();
        this.scene.start('PreloadScene');
    }

    private async checkConnection(): Promise<void> {
        try {
            const controller = new AbortController();
            const timeout = setTimeout(() => controller.abort(), SLATE.API_TIMEOUT_MS);
            const resp = await fetch(`${SLATE.API_ENDPOINT}/api/status`, { signal: controller.signal });
            clearTimeout(timeout);
            this.registry.set('online', resp.ok);
        } catch {
            this.registry.set('online', false);
        }
    }
}
