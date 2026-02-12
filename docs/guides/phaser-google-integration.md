# Phaser + Google Integration Guide

This guide details the standard pattern for integrating Google services (Fonts, Analytics) into SLATE Phaser projects in a cost-free, privacy-conscious manner.

## Overview

We use a modular `GoogleService` class to handle external dependencies. This ensures:
1.  **Zero Cost**: Uses free tiers (Google Fonts, GA4 Free).
2.  **Performance**: Preloads fonts to prevent FOUT (Flash of Unstyled Text).
3.  **Privacy**: Uses minimal tracking configuration.

## Implementation

### 1. The `GoogleService` Class

Create `src/game/services/GoogleService.ts`:

```typescript
import WebFont from 'webfontloader';

export class GoogleService {
    private static _instance: GoogleService;

    private constructor() {}

    public static get instance(): GoogleService {
        if (!this._instance) {
            this._instance = new GoogleService();
        }
        return this._instance;
    }

    // Load fonts using WebFontLoader
    public loadFonts(families: string[]): Promise<void> {
        return new Promise((resolve) => {
            WebFont.load({
                google: { families },
                active: resolve,
                inactive: resolve // Fail gracefully
            });
        });
    }

    // Initialize GA4 (Measurement ID)
    public initAnalytics(measurementId: string) {
        if (typeof window === 'undefined' || document.getElementById('ga-script')) return;
        
        const script = document.createElement('script');
        script.id = 'ga-script';
        script.async = true;
        script.src = `https://www.googletagmanager.com/gtag/js?id=${measurementId}`;
        document.head.appendChild(script);

        const config = document.createElement('script');
        config.innerHTML = `
            window.dataLayer = window.dataLayer || [];
            function gtag(){dataLayer.push(arguments);}
            gtag('js', new Date());
            gtag('config', '${measurementId}');
        `;
        document.head.appendChild(config);
    }
}
```

### 2. Dependencies
Install `webfontloader`:
```bash
npm install webfontloader @types/webfontloader
```

### 3. Usage in `main.ts`

Initialize services *before* starting the game to ensure assets are ready.

```typescript
import { GoogleService } from './game/services/GoogleService';
import StartGame from './game/main';

const google = GoogleService.instance;

document.addEventListener('DOMContentLoaded', () => {
    // Load 'Inter' font from Google Fonts
    google.loadFonts(['Inter:400,700']).then(() => {
        // Start game only after fonts are loaded
        StartGame('game-container');
    });
});
```

### 4. HTML Config (`index.html`)

Add preconnects for performance:

```html
<head>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <!-- ... -->
</head>
```

## Checklist for Agents
- [ ] Install `webfontloader`
- [ ] Copy `GoogleService.ts`
- [ ] Update `main.ts` to await `loadFonts`
- [ ] Add preconnect tags to `index.html`
- [ ] Verify build with `npm run build`
