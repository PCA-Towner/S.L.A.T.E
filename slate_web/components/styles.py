def get_dashboard_css(tokens_css: str) -> str:
    css_parts = []

    # ─── Part 1: Core Layout & Typography ───
    css_parts.append("""
        body {
            background-color: var(--sl-bg-surface);
            color: var(--sl-text-primary);
            font-family: var(--sl-font-sans);
            margin: 0;
            padding: 0;
            overflow-x: hidden;
            display: flex;
            flex-direction: column;
            height: 100vh;
        }

        * { box-sizing: border-box; }

        a {
            color: var(--sl-accent);
            text-decoration: none;
            transition: color var(--sl-duration-short);
        }
        a:hover { color: var(--sl-accent-dim); }

        /* ─── Typography ───────────────────────────────────────────── */
        h1, h2, h3, h4, h5, h6 { margin: 0; font-weight: 600; line-height: 1.2; }
        p { margin: 0; line-height: 1.5; }

        /* ─── Layout Utilities ─────────────────────────────────────── */
        .flex { display: flex; }
        .flex-col { display: flex; flex-direction: column; }
        .items-center { align-items: center; }
        .justify-between { justify-content: space-between; }
        .gap-2 { gap: var(--sl-space-2); }
        .gap-4 { gap: var(--sl-space-4); }
        .w-full { width: 100%; }
        .h-full { height: 100%; }

        /* ─── Grid System ──────────────────────────────────────────── */
        .grid {
            display: grid;
            grid-template-columns: repeat(12, 1fr);
            gap: var(--sl-space-4);
            padding: var(--sl-space-4);
            max-width: 1600px;
            margin: 0 auto;
            width: 100%;
        }
        .col-12 { grid-column: span 12; }
        .col-8 { grid-column: span 8; }
        .col-6 { grid-column: span 6; }
        .col-4 { grid-column: span 4; }
        .col-3 { grid-column: span 3; }

        @media (max-width: 1200px) {
            .col-8 { grid-column: span 12; }
            .col-4 { grid-column: span 6; }
        }
        @media (max-width: 900px) {
            .col-6, .col-4 { grid-column: span 12; }
        }
        @media (max-width: 600px) {
            .grid { padding: var(--sl-space-2); gap: var(--sl-space-2); }
            .col-3 { grid-column: span 6; }
        }

        /* ─── Cards ────────────────────────────────────────────────── */
        .card {
            background: var(--sl-bg-container);
            border: 1px solid var(--sl-border);
            border-radius: var(--sl-radius-lg);
            overflow: hidden;
            display: flex;
            flex-direction: column;
            position: relative;
            transition: all var(--sl-duration-medium) var(--sl-ease-emphasized);
            box-shadow: var(--sl-elevation-1);
        }

        .card:hover {
            border-color: rgba(255,255,255,0.08);
            transform: translateY(-2px);
            box-shadow: var(--sl-elevation-2);
        }

        .card-header {
            padding: var(--sl-space-3) var(--sl-space-4);
            border-bottom: 1px solid rgba(255,255,255,0.03);
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: rgba(255,255,255,0.01);
        }

        .card-title {
            font-size: 0.85rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--sl-text-secondary);
            display: flex;
            align-items: center;
            gap: var(--sl-space-2);
        }

        .card-title::before {
            content: '';
            display: block;
            width: 4px;
            height: 14px;
            background: var(--sl-accent);
            border-radius: 2px;
        }

        .card-action {
            font-size: 0.65rem;
            color: var(--sl-accent);
            background: rgba(184,115,51,0.08);
            padding: 2px 8px;
            border-radius: var(--sl-radius-full);
            cursor: pointer;
            border: 1px solid transparent;
            transition: all 0.2s ease;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            font-weight: 600;
        }
        .card-action:hover {
            background: var(--sl-accent);
            color: var(--sl-text-on-accent);
        }

        /* Schematic Card Overlay (Spec 012 Phase 2) */
        .card-schematic {
            position: relative;
            margin-top: var(--sl-space-3);
            border: 1px solid rgba(255,255,255,0.04);
            border-radius: var(--sl-radius-md);
            background: rgba(10,9,8,0.4);
            padding: var(--sl-space-2);
            transition: border-color 0.2s ease;
            cursor: pointer;
        }
        .card-schematic:hover {
            border-color: var(--sl-accent-dim);
        }
        .cs-expand {
            position: absolute;
            top: 4px;
            right: 4px;
            width: 20px;
            height: 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            border: none;
            background: transparent;
            color: var(--sl-text-disabled);
            cursor: pointer;
            font-size: 1rem;
            opacity: 0;
            transition: opacity 0.2s;
        }
        .card-schematic:hover .cs-expand { opacity: 1; }

        .schematic-status-overlay {
            display: flex;
            justify-content: center;
            gap: 8px;
            margin-top: 4px;
        }
        .schematic-status-chip {
            font-size: 0.55rem;
            color: var(--sl-text-disabled);
            display: flex;
            align-items: center;
            gap: 3px;
            font-family: var(--sl-font-mono);
        }
        .ssc-dot { width: 4px; height: 4px; border-radius: 50%; background: var(--sl-text-disabled); }
        .ssc-dot.active { background: var(--sl-success); box-shadow: 0 0 4px var(--sl-success); }
        .ssc-dot.idle { background: var(--sl-warning); }

        /* ─── Top Bar ──────────────────────────────────────────────── */
        .topbar {
            height: 64px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 var(--sl-space-5);
            background: rgba(6,6,6,0.85); /* Glassmorphism */
            backdrop-filter: blur(12px);
            border-bottom: 1px solid rgba(255,255,255,0.04);
            position: sticky;
            top: 0;
            z-index: 40;
        }

        .topbar-brand {
            display: flex;
            align-items: center;
            gap: var(--sl-space-3);
        }

        .topbar-title h1 {
            font-size: 1rem;
            color: var(--sl-text-primary);
            letter-spacing: 0.02em;
        }

        .topbar-title .subtitle {
            font-size: 0.7rem;
            color: var(--sl-text-tertiary);
            display: block;
        }

        .topbar-actions {
            display: flex;
            align-items: center;
            gap: var(--sl-space-3);
        }

        .topbar-status {
            font-family: var(--sl-font-mono);
            font-size: 0.65rem;
            color: var(--sl-text-secondary);
            display: flex;
            align-items: center;
            gap: var(--sl-space-2);
            padding: 4px 10px;
            background: rgba(255,255,255,0.03);
            border-radius: var(--sl-radius-full);
            border: 1px solid rgba(255,255,255,0.04);
        }
    """)

    # ─── Part 2: Components ───
    css_parts.append("""
        .pulse-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: var(--sl-success);
            box-shadow: 0 0 8px var(--sl-success);
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.5); opacity: 0.5; }
            100% { transform: scale(1); opacity: 1; }
        }
    """)
    
    # ─── Placeholder for continuation ───
    
    # ─── Part 3: Advanced Components & Metrics ───
    css_parts.append("""
        .gpu-meters {
            display: flex;
            flex-direction: column;
            gap: 8px;
        }
        .gpu-meter-row {
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .gpu-meter-label {
            font-size: 0.6rem;
            color: var(--sl-text-secondary);
            min-width: 60px;
            font-family: var(--sl-font-mono);
        }
        .gpu-meter-bar {
            flex: 1;
            height: 8px;
            background: rgba(255,255,255,0.05);
            border-radius: 4px;
            overflow: hidden;
        }
        .gpu-meter-fill {
            height: 100%;
            border-radius: 4px;
            transition: width 0.5s ease;
            background: linear-gradient(90deg, var(--sl-accent), rgba(184,90,60,0.7));
        }
        .gpu-meter-value {
            font-size: 0.65rem;
            font-weight: 600;
            font-family: var(--sl-font-mono);
            min-width: 36px;
            text-align: right;
        }
        .gpu-tasks-list {
            margin-top: 12px;
            padding-top: 12px;
            border-top: 1px solid rgba(255,255,255,0.04);
        }
        .gpu-task-item {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 4px 0;
            font-size: 0.65rem;
            color: var(--sl-text-secondary);
            font-family: var(--sl-font-mono);
        }
        .gpu-load-scheduler {
            grid-column: 1 / -1;
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 16px;
            background: var(--sl-bg-container);
            border: 1px solid var(--sl-border);
            border-radius: 8px;
            font-size: 0.7rem;
        }
        .gpu-load-bar {
            flex: 1;
            height: 12px;
            background: rgba(255,255,255,0.05);
            border-radius: 6px;
            overflow: hidden;
            position: relative;
        }
        .gpu-load-fill-0 {
            position: absolute;
            left: 0;
            top: 0;
            height: 100%;
            background: linear-gradient(90deg, var(--sl-accent), rgba(184,90,60,0.4));
            border-radius: 6px 0 0 6px;
            transition: width 0.5s ease;
        }
        .gpu-load-fill-1 {
            position: absolute;
            right: 0;
            top: 0;
            height: 100%;
            background: linear-gradient(270deg, #98C1D9, rgba(152,193,217,0.4));
            border-radius: 0 6px 6px 0;
            transition: width 0.5s ease;
        }

        /* ─── Schematic & Watchmaker CSS ─── */
        .schematic-hero {
            position: relative;
            height: 280px;
            background: radial-gradient(circle at 50% 30%, #1a1816 0%, #060606 70%);
            border-bottom: 1px solid var(--sl-border);
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .schematic-overlay {
            position: absolute;
            top: 20px;
            left: 20px;
            pointer-events: none;
            z-index: 2;
        }
        .schematic-title {
            font-family: var(--sl-font-mono);
            font-size: 0.7rem;
            text-transform: uppercase;
            letter-spacing: 0.15em;
            color: var(--sl-text-disabled);
            display: block;
            margin-bottom: 4px;
        }
        .schematic-live-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 8px;
            background: rgba(34,197,94,0.1);
            border: 1px solid rgba(34,197,94,0.2);
            border-radius: 4px;
            color: #22c55e;
            font-size: 0.6rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .schematic-live-dot {
            width: 6px;
            height: 6px;
            background: #22c55e;
            border-radius: 50%;
            box-shadow: 0 0 6px #22c55e;
            animation: pulse 2s infinite;
        }
        .schematic-content {
            width: 100%;
            height: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            opacity: 0;
            animation: fadeIn 1s ease forwards;
            animation-delay: 0.2s;
        }
        .schematic-loading {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 12px;
            color: var(--sl-text-disabled);
            font-family: var(--sl-font-mono);
            font-size: 0.7rem;
        }
        .schematic-loading-spinner {
            width: 24px;
            height: 24px;
            border: 2px solid rgba(255,255,255,0.1);
            border-top-color: var(--sl-accent);
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        
        /* ... Additional styles from original template ... */
        .pipeline {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0;
            padding: var(--sl-space-4) 0;
        }

        .pipe-node {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: var(--sl-space-1);
        }

        .pipe-icon {
            width: 44px;
            height: 44px;
            border-radius: var(--sl-radius-md);
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 0.85rem;
            border: 1px solid var(--sl-border);
            background: var(--sl-bg-container);
            color: var(--sl-text-secondary);
            transition: all var(--sl-duration-medium) var(--sl-ease-standard);
        }
    """)
    
    # ─── Part 4: Navigation & Final Polish ───
    css_parts.append("""
        /* Nav Sidebar */
        .dashboard-layout {
            display: flex;
            min-height: 100vh;
        }
        .nav-sidebar {
            width: 220px;
            min-height: 100vh;
            background: #060606;
            border-right: 1px solid rgba(255,255,255,0.06);
            position: fixed;
            left: 0;
            top: 0;
            z-index: 50;
            display: flex;
            flex-direction: column;
            padding: var(--sl-space-5) 0;
            overflow-y: auto;
        }
        /* ... (rest of nav styles) ... */
        .main-content {
            margin-left: 220px;
            flex: 1;
            min-height: 100vh;
        }
        @media (max-width: 900px) {
            .nav-sidebar { width: 56px; overflow: hidden; }
            .main-content { margin-left: 56px; }
        }
    """)

    # ─── Part 5: Watchmaker 3D Dashboard (Phase 3) ───
    css_parts.append("""
        /* ─── 3D Perspective Container ────────────────────────────── */
        .dashboard-3d {
            perspective: 1200px;
            transform-style: preserve-3d;
            padding: var(--sl-space-4);
        }

        /* Z-Layer System */
        .z-background { transform: translateZ(-200px); position: relative; z-index: 0; }
        .z-grid { transform: translateZ(-100px); position: relative; z-index: 1; }
        .z-connections { transform: translateZ(-50px); position: relative; z-index: 2; }
        .z-components { transform: translateZ(0px); position: relative; z-index: 3; }
        .z-floating { transform: translateZ(50px); position: relative; z-index: 4; }
        .z-overlay { transform: translateZ(100px); position: relative; z-index: 5; }

        /* ─── Watchmaker Card ─────────────────────────────────────── */
        .watchmaker-card {
            background: var(--sl-bg-container);
            border: 1px solid var(--sl-border);
            border-radius: var(--sl-radius-lg);
            padding: 20px 24px;
            transition: all 0.3s ease;
            --card-rx: 0deg;
            --card-ry: 0deg;
            --card-tz: 0px;
            --card-shadow-x: 0px;
            --card-shadow-y: 4px;
        }
        .watchmaker-card:hover {
            border-color: rgba(255,255,255,0.1);
            box-shadow: 0 8px 32px rgba(0,0,0,0.3);
        }
        .watchmaker-card.active {
            border-color: rgba(184,90,60,0.3);
        }
        .watchmaker-card-header {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 16px;
        }

        /* ─── Gear Icon ───────────────────────────────────────────── */
        .gear-icon {
            width: 20px;
            height: 20px;
            color: var(--sl-accent);
            animation: gear-spin 8s linear infinite;
        }
        @keyframes gear-spin {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
        }

        /* ─── Status Jewel ────────────────────────────────────────── */
        .status-jewel {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            display: inline-block;
            background: #6B7280;
            transition: all 0.3s ease;
        }
        .status-jewel.active {
            background: #22C55E;
            box-shadow: 0 0 8px rgba(34,197,94,0.5);
            animation: jewel-pulse 2s infinite;
        }
        .status-jewel.pending {
            background: #F59E0B;
            box-shadow: 0 0 6px rgba(245,158,11,0.4);
            animation: jewel-pulse 3s infinite;
        }
        .status-jewel.error {
            background: #EF4444;
            box-shadow: 0 0 8px rgba(239,68,68,0.5);
            animation: jewel-pulse 1s infinite;
        }
        .status-jewel.inactive {
            background: #6B7280;
            box-shadow: none;
        }
        @keyframes jewel-pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.6; }
        }

        /* ─── SSC Dot Extended States ─────────────────────────────── */
        .ssc-dot.warning { background: #F59E0B; box-shadow: 0 0 4px #F59E0B; }
        .ssc-dot.error { background: #EF4444; box-shadow: 0 0 4px #EF4444; }

        /* ─── Health Ring ─────────────────────────────────────────── */
        .health-ring {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0;
            padding: 20px 0;
            flex-wrap: wrap;
        }
        .health-ring-node {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 4px;
            padding: 12px 16px;
            min-width: 80px;
        }
        .health-ring-connector {
            width: 40px;
            height: 2px;
            background: linear-gradient(90deg, var(--sl-border), var(--sl-accent-dim), var(--sl-border));
            animation: connector-pulse 3s infinite;
        }
        @keyframes connector-pulse {
            0%, 100% { opacity: 0.4; }
            50% { opacity: 1; }
        }

        /* ─── Constellation View ──────────────────────────────────── */
        .constellation-view {
            position: relative;
            overflow: hidden;
        }
        .constellation-legend {
            display: flex;
            align-items: center;
            gap: 16px;
            padding: 12px 24px;
            border-top: 1px solid rgba(255,255,255,0.04);
            font-size: 0.65rem;
            color: var(--sl-text-disabled);
        }
        .constellation-legend-item {
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .data-flow-line {
            stroke: rgba(152,193,217,0.3);
            stroke-dasharray: 6,4;
            animation: flow-dash 2s linear infinite;
        }
        @keyframes flow-dash {
            to { stroke-dashoffset: -20; }
        }

        /* ─── GPU Workbench ───────────────────────────────────────── */
        .gpu-workbench {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }
        .gpu-unit {
            background: var(--sl-bg-container);
            border: 1px solid var(--sl-border);
            border-radius: var(--sl-radius-lg);
            padding: 20px;
        }
        .gpu-unit-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 16px;
        }
        .gpu-unit-title {
            font-weight: 600;
            font-size: 0.85rem;
        }

        /* ─── Task Pipeline ───────────────────────────────────────── */
        .task-pipeline-viz {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0;
            padding: 24px 0;
        }
        .task-pipeline-stage {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 8px;
            padding: 16px 24px;
            border: 1px solid var(--sl-border);
            border-radius: var(--sl-radius-md);
            min-width: 100px;
            transition: all 0.3s ease;
        }
        .task-pipeline-stage.current {
            border-color: var(--sl-accent);
            background: rgba(184,90,60,0.08);
        }
        .task-pipeline-stage-name {
            font-size: 0.7rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--sl-text-secondary);
        }
        .task-pipeline-stage-count {
            font-size: 1.2rem;
            font-weight: 700;
            font-family: var(--sl-font-mono);
        }
        .task-pipeline-arrow {
            font-size: 1.2rem;
            color: var(--sl-text-disabled);
            padding: 0 8px;
        }

        /* ─── Schematic Modal ─────────────────────────────────────── */
        .schematic-modal-overlay {
            display: none;
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0,0,0,0.8);
            backdrop-filter: blur(8px);
            z-index: 1000;
            align-items: center;
            justify-content: center;
        }
        .schematic-modal-overlay.active {
            display: flex;
        }
        .schematic-modal {
            background: var(--sl-bg-container);
            border: 1px solid var(--sl-border);
            border-radius: var(--sl-radius-lg);
            width: 90vw;
            max-width: 1200px;
            max-height: 90vh;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        .schematic-modal-header {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 16px 24px;
            border-bottom: 1px solid var(--sl-border);
        }
        .schematic-modal-title {
            font-weight: 600;
            font-size: 1rem;
            flex: 1;
        }
        .schematic-modal-body {
            flex: 1;
            overflow: auto;
            padding: 24px;
            min-height: 300px;
        }
        .schematic-modal-footer {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 12px 24px;
            border-top: 1px solid var(--sl-border);
            font-size: 0.6rem;
            color: var(--sl-text-disabled);
        }
        .schematic-modal-close {
            width: 32px;
            height: 32px;
            display: flex;
            align-items: center;
            justify-content: center;
            border: none;
            background: transparent;
            color: var(--sl-text-secondary);
            font-size: 1.5rem;
            cursor: pointer;
            border-radius: var(--sl-radius-sm);
        }
        .schematic-modal-close:hover {
            background: rgba(255,255,255,0.05);
        }

        /* ─── Schematic Compact Widget ────────────────────────────── */
        .schematic-compact {
            background: #1A1816;
            border: 1px solid #3A3634;
            border-radius: 8px;
            padding: 8px;
            cursor: pointer;
            transition: border-color 0.2s;
        }
        .schematic-compact:hover {
            border-color: var(--sl-accent-dim);
        }
        .schematic-compact svg {
            width: 100%;
            height: auto;
        }
        .schematic-compact-label {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding-top: 4px;
            font-size: 0.6rem;
            color: var(--sl-text-disabled);
        }
        .sc-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: var(--sl-success);
        }
    """)

    # ─── Part 6: Watchmaker Phase 4 - Animation System ───
    css_parts.append("""
        /* ─── Gear Speed Tiers ────────────────────────────────────── */
        .gear-speed-idle { animation-duration: 30s; }
        .gear-speed-low { animation-duration: 20s; }
        .gear-speed-medium { animation-duration: 10s; }
        .gear-speed-high { animation-duration: 5s; }
        .gear-speed-max { animation-duration: 2s; }

        .gear-paused { animation-play-state: paused; }
        .gear-reverse { animation-direction: reverse; }

        @keyframes gear-spin-eased {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
        }

        /* ─── Flow Line Variants ──────────────────────────────────── */
        .flow-fast { animation-duration: 0.6s; }
        .flow-medium { animation-duration: 1.5s; }
        .flow-slow { animation-duration: 4s; }
        .flow-inactive { animation-play-state: paused; opacity: 0.3; }

        .flow-glow {
            filter: drop-shadow(0 0 4px rgba(152,193,217,0.6));
        }
        @keyframes flow-pulse-glow {
            0%, 100% { filter: drop-shadow(0 0 2px rgba(152,193,217,0.3)); }
            50% { filter: drop-shadow(0 0 8px rgba(152,193,217,0.8)); }
        }

        /* ─── Jewel Pulse Variants ────────────────────────────────── */
        @keyframes jewel-pulse-urgent {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.4; transform: scale(1.3); }
        }
        @keyframes jewel-pulse-slow {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.7; }
        }
        @keyframes jewel-breathe {
            0%, 100% { opacity: 0.6; transform: scale(0.95); }
            50% { opacity: 1; transform: scale(1.05); }
        }
        .pulse-urgent { animation: jewel-pulse-urgent 0.8s infinite; }
        .pulse-slow { animation: jewel-pulse-slow 4s infinite; }
        .breathe { animation: jewel-breathe 6s infinite; }

        /* ─── Card Hover Depth ────────────────────────────────────── */
        .depth-tracking {
            transform: perspective(600px) rotateX(var(--card-rx)) rotateY(var(--card-ry)) translateZ(var(--card-tz));
            transition: transform 0.1s ease;
        }
        .depth-lift {
            transform: translateZ(20px);
            box-shadow: var(--card-shadow-x) var(--card-shadow-y) 24px rgba(0,0,0,0.4);
        }
        @keyframes card-shimmer {
            0% { background-position: -200% 0; }
            100% { background-position: 200% 0; }
        }
        .shimmer-active {
            background-image: linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.03) 50%, transparent 100%);
            background-size: 200% 100%;
            animation: card-shimmer 2s ease;
        }

        /* ─── Gear Background & Parallax ──────────────────────────── */
        .gear-bg {
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            pointer-events: none;
            z-index: 0;
            overflow: hidden;
        }
        .gear-parallax-layer {
            position: absolute;
            transition: transform 0.1s linear;
        }
        .gear-parallax-far { opacity: 0.08; }
        .gear-parallax-mid { opacity: 0.05; }
        .gear-parallax-near { opacity: 0.12; }

        .gear-layer-1 { top: 10%; left: 5%; width: 120px; height: 120px; }
        .gear-layer-2 { top: 20%; right: 10%; width: 80px; height: 80px; }
        .gear-layer-3 { bottom: 15%; left: 15%; width: 150px; height: 150px; }
        .gear-layer-4 { bottom: 25%; right: 20%; width: 70px; height: 70px; }
        .gear-layer-5 { top: 50%; left: 50%; width: 100px; height: 100px; }

        .gear-animated {
            animation: gear-spin 20s linear infinite;
        }
        .gear-animated.reverse {
            animation-direction: reverse;
        }

        /* ─── Reduced Motion Accessibility ────────────────────────── */
        @media (prefers-reduced-motion: reduce) {
            .gear-animated,
            .data-flow-line,
            .pulse-urgent,
            .pulse-slow,
            .breathe,
            .depth-tracking,
            .status-jewel.active,
            .status-jewel.pending,
            .status-jewel.error,
            .health-ring-connector,
            .pulse-dot,
            .schematic-live-dot,
            .schematic-loading-spinner {
                animation: none !important;
                transition: none !important;
            }
        }
    """)

    # ─── Part 7: Phase 5 - Information Architecture ───
    css_parts.append("""
        /* ─── Breadcrumb Trail ────────────────────────────────────── */
        .breadcrumb-trail {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 10px var(--sl-space-4);
            position: sticky;
            top: 64px;
            z-index: 35;
            background: rgba(6,6,6,0.9);
            border-bottom: 1px solid rgba(255,255,255,0.03);
            font-size: 0.7rem;
        }
        .breadcrumb-item {
            display: flex;
            align-items: center;
            color: var(--sl-text-disabled);
            cursor: pointer;
            padding: 2px 6px;
            border-radius: 4px;
            transition: color 0.2s;
        }
        .breadcrumb-item.active {
            color: var(--sl-text-primary);
        }
        .breadcrumb-item:hover {
            color: var(--sl-accent);
        }
        .breadcrumb-separator {
            color: var(--sl-text-disabled);
            font-size: 0.6rem;
        }
        .breadcrumb-depth-label {
            margin-left: auto;
            font-size: 0.55rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            padding: 2px 8px;
            border-radius: 4px;
            font-family: var(--sl-font-mono);
        }

        /* Depth tier colors */
        .depth-surface { background: rgba(34,197,94,0.1); color: #22C55E; }
        .depth-mechanism { background: rgba(59,130,246,0.1); color: #3B82F6; }
        .depth-components { background: rgba(245,158,11,0.1); color: #F59E0B; }
        .depth-internals { background: rgba(239,68,68,0.1); color: #EF4444; }
        .depth-core { background: rgba(168,85,247,0.1); color: #A855F7; }

        /* ─── Tier Indicator ──────────────────────────────────────── */
        .tier-indicator {
            display: flex;
            align-items: center;
            gap: 4px;
        }
        .tier-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: rgba(255,255,255,0.1);
            border: 1px solid rgba(255,255,255,0.2);
            transition: all 0.3s ease;
        }
        .tier-dot.filled {
            background: var(--sl-accent);
            border-color: var(--sl-accent);
            box-shadow: 0 0 4px var(--sl-accent);
        }
        .tier-label {
            font-size: 0.55rem;
            color: var(--sl-text-disabled);
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-left: 4px;
        }

        /* ─── Schematic Section Header ────────────────────────────── */
        .schematic-section-header {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 16px 0;
            border-bottom: 1px solid var(--sl-border);
            position: relative;
        }
        .schematic-section-header::before {
            content: '';
            position: absolute;
            bottom: -1px;
            left: 0;
            width: 40px;
            height: 2px;
            background: var(--sl-accent);
        }
        .schematic-section-icon {
            width: 28px;
            height: 28px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: rgba(184,90,60,0.1);
            border-radius: 6px;
            color: var(--sl-accent);
            font-size: 0.85rem;
        }
        .schematic-section-meta {
            margin-left: auto;
            font-size: 0.6rem;
            color: var(--sl-text-disabled);
        }
        .schematic-section-title {
            font-weight: 600;
            font-size: 0.85rem;
        }
        .schematic-section-subtitle {
            font-size: 0.65rem;
            color: var(--sl-text-disabled);
        }

        /* ─── Drilldown Interaction ───────────────────────────────── */
        .drilldown-trigger {
            cursor: pointer;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .drilldown-trigger:hover {
            transform: scale(1.02);
            box-shadow: 0 4px 16px rgba(0,0,0,0.2);
        }
        .drilldown-detail {
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.4s ease, opacity 0.3s ease;
            opacity: 0;
        }
        .drilldown-detail.expanded {
            max-height: 2000px;
            opacity: 1;
        }

        /* ─── Zoom / Focus ────────────────────────────────────────── */
        .focus-container {
            transition: all 0.4s ease;
        }
        .focus-container.focused {
            transform: scale(1.05);
            z-index: 10;
            box-shadow: 0 12px 48px rgba(0,0,0,0.4);
        }
        .focus-container.dimmed {
            opacity: 0.3;
            pointer-events: none;
        }
        .focus-dismiss {
            position: absolute;
            top: 8px;
            right: 8px;
            width: 24px;
            height: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
            border: none;
            background: rgba(255,255,255,0.05);
            color: var(--sl-text-secondary);
            font-size: 0.8rem;
            cursor: pointer;
            border-radius: 50%;
            opacity: 0;
            transition: opacity 0.2s;
        }
        .focus-container.focused .focus-dismiss { opacity: 1; }

        /* ─── Schematic Grid ──────────────────────────────────────── */
        .schematic-grid {
            display: grid;
            gap: 16px;
        }
        .cols-2 { grid-template-columns: repeat(2, 1fr); }
        .cols-3 { grid-template-columns: repeat(3, 1fr); }
        .cols-4 { grid-template-columns: repeat(4, 1fr); }

        /* ─── Responsive: Phase 5 ─────────────────────────────────── */
        @media (max-width: 900px) {
            .gpu-workbench { grid-template-columns: 1fr; }
            .schematic-grid { grid-template-columns: 1fr; }
            .cols-2, .cols-3, .cols-4 { grid-template-columns: 1fr; }
            .schematic-modal {
                width: 96vw;
                max-height: 90vh;
            }
        }
        @media (max-width: 600px) {
            .breadcrumb-trail { font-size: 0.6rem; gap: 4px; }
            .health-ring { flex-direction: column; }
        }
    """)

    return f"""
        /* ═══════════════════════════════════════════════════════════════
           SLATE Design System v4.0
           ═══════════════════════════════════════════════════════════════ */
        :root {{
            {tokens_css}
        }}
    """ + "".join(css_parts)
