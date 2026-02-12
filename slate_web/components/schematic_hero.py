def get_schematic_hero() -> str:
    """Returns the main System Architecture schematic hero HTML."""
    return """
    <!-- Schematic Hero - Live System Architecture -->
    <div class="schematic-hero" id="system-schematic" data-live="true" role="img" aria-label="SLATE system architecture diagram showing connected services">
        <div class="schematic-overlay">
            <span class="schematic-title">System Architecture</span>
            <span class="schematic-live-badge">
                <span class="schematic-live-dot"></span>
                Live
            </span>
        </div>
        <div class="schematic-content" id="schematic-svg-container">
            <div class="schematic-loading">
                <div class="schematic-loading-spinner"></div>
                <span>Loading schematic...</span>
            </div>
        </div>
    </div>
    """

def get_sidebar_schematic_widget() -> str:
    """Returns the compact schematic widget for the sidebar."""
    return """
    <!-- Compact Schematic Widget (Spec 012 Phase 2) -->
    <div style="padding: 0 var(--sl-space-4); margin-bottom: var(--sl-space-4);">
        <div class="schematic-compact" id="sidebar-schematic" onclick="openSchematicModal('system')" title="Click to expand system architecture">
            <div id="sidebar-schematic-svg">
                <svg viewBox="0 0 160 100" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;opacity:0.6;">
                    <rect x="5" y="10" width="30" height="20" rx="3" fill="none" stroke="#3A3634" stroke-width="1"/>
                    <rect x="65" y="10" width="30" height="20" rx="3" fill="none" stroke="#3A3634" stroke-width="1"/>
                    <rect x="125" y="10" width="30" height="20" rx="3" fill="none" stroke="#3A3634" stroke-width="1"/>
                    <rect x="35" y="50" width="30" height="20" rx="3" fill="none" stroke="#3A3634" stroke-width="1"/>
                    <rect x="95" y="50" width="30" height="20" rx="3" fill="none" stroke="#3A3634" stroke-width="1"/>
                    <rect x="65" y="75" width="30" height="20" rx="3" fill="none" stroke="#3A3634" stroke-width="1"/>
                    <line x1="35" y1="20" x2="65" y2="20" stroke="#2A2624" stroke-width="0.5"/>
                    <line x1="95" y1="20" x2="125" y2="20" stroke="#2A2624" stroke-width="0.5"/>
                    <line x1="50" y1="30" x2="50" y2="50" stroke="#2A2624" stroke-width="0.5"/>
                    <line x1="110" y1="30" x2="110" y2="50" stroke="#2A2624" stroke-width="0.5"/>
                    <line x1="65" y1="60" x2="80" y2="75" stroke="#2A2624" stroke-width="0.5"/>
                    <line x1="95" y1="60" x2="80" y2="75" stroke="#2A2624" stroke-width="0.5"/>
                </svg>
            </div>
            <div class="schematic-compact-label">
                <span>System</span>
                <span class="sc-dot"></span>
            </div>
        </div>
    </div>
    """

def get_gpu_topology_schematic() -> str:
    """Returns the SVG schematic for GPU topology."""
    return """
    <!-- GPU Topology Card Schematic (Spec 012 Phase 2) -->
    <div class="card-schematic" id="gpu-topology-schematic" onclick="openSchematicModal('inference')" title="GPU topology — click to expand">
        <button class="cs-expand" aria-label="Expand schematic">&#x26F6;</button>
        <svg viewBox="0 0 300 80" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;">
            <rect x="5" y="10" width="60" height="28" rx="4" fill="none" stroke="#3A3634" stroke-width="1"/>
            <text x="35" y="27" text-anchor="middle" fill="#666" font-size="8" font-family="Consolas, monospace">GPU 0</text>
            <rect x="120" y="10" width="60" height="28" rx="4" fill="none" stroke="#3A3634" stroke-width="1"/>
            <text x="150" y="27" text-anchor="middle" fill="#666" font-size="8" font-family="Consolas, monospace">GPU 1</text>
            <rect x="235" y="10" width="60" height="28" rx="4" fill="none" stroke="#3A3634" stroke-width="1"/>
            <text x="265" y="27" text-anchor="middle" fill="#666" font-size="8" font-family="Consolas, monospace">Ollama</text>
            <rect x="5" y="50" width="60" height="22" rx="4" fill="none" stroke="#2A2624" stroke-width="0.8"/>
            <text x="35" y="64" text-anchor="middle" fill="#555" font-size="7" font-family="Consolas, monospace">16GB VRAM</text>
            <rect x="120" y="50" width="60" height="22" rx="4" fill="none" stroke="#2A2624" stroke-width="0.8"/>
            <text x="150" y="64" text-anchor="middle" fill="#555" font-size="7" font-family="Consolas, monospace">16GB VRAM</text>
            <line x1="65" y1="24" x2="120" y2="24" stroke="#2A2624" stroke-width="0.8" stroke-dasharray="3,2"/>
            <line x1="180" y1="24" x2="235" y2="24" stroke="#2A2624" stroke-width="0.8" stroke-dasharray="3,2"/>
            <line x1="35" y1="38" x2="35" y2="50" stroke="#2A2624" stroke-width="0.5"/>
            <line x1="150" y1="38" x2="150" y2="50" stroke="#2A2624" stroke-width="0.5"/>
        </svg>
    </div>
    """

def get_agent_pipeline_schematic() -> str:
    """Returns the SVG schematic for Agent pipeline."""
    return """
    <!-- Agent Pipeline Card Schematic (Spec 012 Phase 2) -->
    <div class="card-schematic" id="agent-pipeline-schematic" onclick="openSchematicModal('system')" title="Agent pipeline — click to expand">
        <button class="cs-expand" aria-label="Expand schematic">&#x26F6;</button>
        <svg viewBox="0 0 400 60" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;">
            <rect x="5" y="15" width="50" height="30" rx="4" fill="none" stroke="#3A3634" stroke-width="1"/>
            <text x="30" y="34" text-anchor="middle" fill="#666" font-size="7" font-family="Consolas, monospace">ALPHA</text>
            <rect x="75" y="15" width="50" height="30" rx="4" fill="none" stroke="#3A3634" stroke-width="1"/>
            <text x="100" y="34" text-anchor="middle" fill="#666" font-size="7" font-family="Consolas, monospace">BETA</text>
            <rect x="145" y="15" width="50" height="30" rx="4" fill="none" stroke="#3A3634" stroke-width="1"/>
            <text x="170" y="34" text-anchor="middle" fill="#666" font-size="7" font-family="Consolas, monospace">GAMMA</text>
            <rect x="215" y="15" width="50" height="30" rx="4" fill="none" stroke="#3A3634" stroke-width="1"/>
            <text x="240" y="34" text-anchor="middle" fill="#666" font-size="7" font-family="Consolas, monospace">DELTA</text>
            <rect x="285" y="15" width="56" height="30" rx="4" fill="none" stroke="#3A3634" stroke-width="1"/>
            <text x="313" y="34" text-anchor="middle" fill="#666" font-size="7" font-family="Consolas, monospace">COPILOT</text>
            <line x1="55" y1="30" x2="75" y2="30" stroke="#2A2624" stroke-width="0.8" stroke-dasharray="2,2"/>
            <line x1="125" y1="30" x2="145" y2="30" stroke="#2A2624" stroke-width="0.8" stroke-dasharray="2,2"/>
            <line x1="195" y1="30" x2="215" y2="30" stroke="#2A2624" stroke-width="0.8" stroke-dasharray="2,2"/>
            <line x1="265" y1="30" x2="285" y2="30" stroke="#2A2624" stroke-width="0.8" stroke-dasharray="2,2"/>
            <rect x="360" y="18" width="35" height="24" rx="3" fill="none" stroke="#B85A3C" stroke-width="1" opacity="0.6"/>
            <text x="378" y="34" text-anchor="middle" fill="#B85A3C" font-size="6" font-family="Consolas, monospace">ROUTER</text>
            <line x1="341" y1="30" x2="360" y2="30" stroke="#B85A3C" stroke-width="0.6" opacity="0.4"/>
        </svg>
        <div class="schematic-status-overlay">
            <span class="schematic-status-chip"><span class="ssc-dot active"></span>ALPHA</span>
            <span class="schematic-status-chip"><span class="ssc-dot active"></span>BETA</span>
            <span class="schematic-status-chip"><span class="ssc-dot active"></span>GAMMA</span>
            <span class="schematic-status-chip"><span class="ssc-dot idle"></span>DELTA</span>
            <span class="schematic-status-chip"><span class="ssc-dot active"></span>COPILOT</span>
        </div>
    </div>
    """
