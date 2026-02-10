# Spec 029: SLATE Hierarchy Architecture

- **Status**: Specified
- **Created**: 2026-02-10
- **Author**: Claude Opus 4.5
- **Priority**: Critical
- **Spec-Kit**: Yes

## Overview

Define the SLATE deployment hierarchy that separates development, user, and project instances to ensure stability for end users while maintaining rapid development velocity.

## Problem Statement

Currently, SLATE development happens directly on the same codebase that users install. This causes:
1. Users experience development instability
2. Breaking changes affect production users
3. Development-specific files clutter the repository
4. No isolation between projects and core SLATE

## Architecture

### Hierarchy Levels

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              SLATE HIERARCHY                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌───────────────────────────────────────────────────────────────────┐    │
│   │                     [SLATE] (Development)                          │    │
│   │                                                                    │    │
│   │   • Runs LOCALLY ONLY - never pushed to GitHub                    │    │
│   │   • Contains experimental features, debugging, dev configs        │    │
│   │   • Develops and tests changes before promoting to SLATE-USER     │    │
│   │   • Full access to all SLATE internals                            │    │
│   │   • May be unstable, crashy, work-in-progress                     │    │
│   │                                                                    │    │
│   └───────────────────────────┬───────────────────────────────────────┘    │
│                               │                                             │
│                               │ develops/promotes                           │
│                               ▼                                             │
│   ┌───────────────────────────────────────────────────────────────────┐    │
│   │                    [SLATE-USER] (Stable)                           │    │
│   │                                                                    │    │
│   │   • Pushed to GitHub - what users install                         │    │
│   │   • Stable, tested, production-ready                              │    │
│   │   • No development cruft or experimental features                 │    │
│   │   • Clean install experience                                      │    │
│   │   • Adaptive to user's system requirements                        │    │
│   │                                                                    │    │
│   └───────────────────────────┬───────────────────────────────────────┘    │
│                               │                                             │
│                               │ spawns/manages                              │
│                               ▼                                             │
│   ┌───────────────────────────────────────────────────────────────────┐    │
│   │                   [SLATE-PROJECT] (Isolated)                       │    │
│   │                                                                    │    │
│   │   • Runs in Docker container ("mini-SLATE")                       │    │
│   │   • Isolated from SLATE-USER stability                            │    │
│   │   • If SLATE drops, project waits (doesn't crash)                 │    │
│   │   • Links back to SLATE-USER for operations                       │    │
│   │   • Examples: slate-game, slate-web, custom integrations          │    │
│   │                                                                    │    │
│   └───────────────────────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Deployment Flow

```
Developer Local                              GitHub (Public)
─────────────────                            ─────────────────

[SLATE] (Dev)
    │
    │ ── test & stabilize ──►
    │
    ▼
[SLATE-USER] (Local) ───── push ────────►  [SLATE-USER] (GitHub)
    │                                              │
    │                                              │ users clone
    │                                              ▼
    │                                        [User's SLATE-USER]
    │                                              │
    │                                              │ spawns
    ▼                                              ▼
[slate-game] (Docker) ◄── feedback ────── [User's SLATE-PROJECT]
```

## Component Specifications

### 1. SLATE (Development) - Local Only

**Purpose**: Active development environment

**Characteristics**:
- Never pushed to GitHub main branch
- Contains all experimental features
- Full debugging enabled
- Development-specific configurations
- May have broken or incomplete features

**Files (LOCAL ONLY - .gitignore)**:
```
.slate_dev/                    # Development-specific configs
  ├── dev_config.json          # Development overrides
  ├── experimental/            # Experimental features
  ├── debug_logs/              # Verbose logging
  └── scratch/                 # Temporary development files

slate_dev_only/                # Development-only modules
  ├── experimental_agents/     # Agents under development
  ├── test_harnesses/          # Testing infrastructure
  └── performance_profilers/   # Profiling tools
```

### 2. SLATE-USER (Stable) - GitHub Deployment

**Purpose**: Clean, stable installation for end users

**Characteristics**:
- What gets pushed to GitHub
- Thoroughly tested before release
- No development cruft
- Adaptive installation based on system requirements
- Clean documentation and onboarding

**Installation Behavior**:
```python
class SlateUserInstaller:
    """Adaptive installer for SLATE-USER."""

    def install(self, user_system: SystemProfile) -> InstallResult:
        # Check system requirements
        requirements = self.detect_requirements(user_system)

        if requirements.meets_minimum():
            # Full SLATE-USER installation
            return self.install_full()
        else:
            # Adaptive installation
            return self.install_adaptive(requirements)

    def install_adaptive(self, requirements: Requirements) -> InstallResult:
        """Install what the system can support."""
        components = []

        # Core (always installed)
        components.append("slate-core")

        # GPU services (if GPU available)
        if requirements.has_gpu:
            components.append("slate-gpu")
            components.append("ollama")
        else:
            # Create as project (runs lighter)
            components.append("slate-gpu-project")

        # Memory-heavy services
        if requirements.ram_gb >= 16:
            components.append("chromadb")
        else:
            # Defer to project or skip
            components.append("chromadb-lite")

        return self.install_components(components)
```

### 3. SLATE-PROJECT (Isolated Docker)

**Purpose**: Isolated environment for project development

**Characteristics**:
- Runs in Docker container
- Has own mini-SLATE runtime
- Links to parent SLATE-USER for services
- Graceful degradation if SLATE-USER drops
- Complete isolation from SLATE stability

**Docker Architecture**:
```yaml
# docker-compose.slate-project.yml
version: '3.8'

services:
  slate-project:
    image: ghcr.io/synchronizedlivingarchitecture/slate-project:latest
    container_name: ${PROJECT_NAME:-slate-project}
    environment:
      - SLATE_PARENT_HOST=host.docker.internal
      - SLATE_PARENT_PORT=8080
      - SLATE_RESILIENCE_MODE=wait  # wait, fallback, standalone
      - PROJECT_NAME=${PROJECT_NAME}
    volumes:
      - ./project:/workspace
      - slate-project-data:/data
    networks:
      - slate-network
    healthcheck:
      test: ["CMD", "python", "-c", "import slate_project; slate_project.health_check()"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped

  # Mini Ollama for project (optional, if parent unavailable)
  ollama-project:
    image: ollama/ollama:latest
    profiles:
      - standalone
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

volumes:
  slate-project-data:

networks:
  slate-network:
    driver: bridge
```

**Resilience Handler**:
```python
class SlateProjectResilience:
    """Handles connection to parent SLATE-USER."""

    def __init__(self, parent_host: str, parent_port: int):
        self.parent_url = f"http://{parent_host}:{parent_port}"
        self.connected = False
        self.mode = os.getenv("SLATE_RESILIENCE_MODE", "wait")

    async def maintain_connection(self):
        """Maintain connection to parent SLATE, handle drops."""
        while True:
            try:
                response = await self.ping_parent()
                if response.ok:
                    self.connected = True
                    await self.sync_with_parent()
                else:
                    await self.handle_disconnect()
            except ConnectionError:
                await self.handle_disconnect()

            await asyncio.sleep(5)

    async def handle_disconnect(self):
        """Handle parent SLATE disconnection."""
        self.connected = False

        if self.mode == "wait":
            # Queue operations, wait for reconnect
            logger.info("Parent SLATE offline. Queuing operations...")
            await self.queue_pending_operations()

        elif self.mode == "fallback":
            # Use local mini-SLATE
            logger.info("Falling back to local mini-SLATE...")
            await self.activate_local_slate()

        elif self.mode == "standalone":
            # Continue independently
            logger.info("Running in standalone mode...")
```

## User Integration Flow

### When User Wants to Modify SLATE

```
User has [SLATE-USER] installed
    │
    │ wants to modify SLATE
    ▼
Create [SLATE-PROJECT] for their changes
    │
    │ develop in isolation
    ▼
Test changes in project container
    │
    │ if successful
    ▼
Submit PR to SLATE-USER (GitHub)
    │
    │ maintainer review
    ▼
Changes merged into [SLATE] (Dev)
    │
    │ tested, stabilized
    ▼
Promoted to [SLATE-USER] (GitHub)
    │
    │ user updates
    ▼
User's changes now in their [SLATE-USER]
```

### System Requirements Matching

```python
class SystemRequirementsChecker:
    """Check if user system matches GitHub update requirements."""

    MINIMUM_REQUIREMENTS = {
        "python": "3.11",
        "ram_gb": 8,
        "storage_gb": 10,
        "gpu": False,  # Optional but recommended
    }

    RECOMMENDED_REQUIREMENTS = {
        "python": "3.11",
        "ram_gb": 16,
        "storage_gb": 50,
        "gpu": True,
        "gpu_vram_gb": 8,
    }

    def check_update_compatibility(self, user_system: SystemProfile,
                                    update: UpdateManifest) -> UpdatePlan:
        """Determine how to apply update based on user's system."""

        if user_system.meets(update.requirements):
            # Normal patch - full update
            return UpdatePlan(
                type="full",
                components=update.all_components
            )
        else:
            # Adaptive update
            missing = update.requirements.diff(user_system)

            return UpdatePlan(
                type="adaptive",
                components=update.compatible_components(user_system),
                projects=self.create_projects_for_missing(missing),
                excluded=update.incompatible_components(user_system)
            )

    def create_projects_for_missing(self, missing: list) -> list:
        """Create project containers for services user can't run natively."""
        projects = []

        for requirement in missing:
            if requirement.can_be_containerized:
                projects.append(ProjectSpec(
                    name=f"slate-{requirement.name}",
                    image=requirement.container_image,
                    resources=requirement.minimal_resources
                ))

        return projects
```

## File Structure Changes

### What Goes to GitHub (SLATE-USER)

```
S.L.A.T.E/
├── slate/                     # Core SLATE modules (stable)
├── slate_core/                # Shared infrastructure
├── agents/                    # Dashboard and services
├── specs/                     # Specifications
├── docs/                      # Documentation
├── k8s/                       # Kubernetes manifests
├── docker/                    # Docker configurations
│   ├── slate-user/           # SLATE-USER image
│   └── slate-project/        # SLATE-PROJECT template
├── install_slate_user.py      # User-focused installer
├── requirements.txt           # Dependencies
└── README.md                  # User documentation
```

### What Stays Local (SLATE Dev)

```
.slate_dev/                    # Development configs (gitignored)
├── dev_config.json
├── experimental/
├── debug/
└── scratch/

slate_dev_only/                # Dev-only modules (gitignored)
├── experimental_agents/
├── test_harnesses/
└── profilers/

.dev_tasks.json                # Development task queue (gitignored)
.dev_notes/                    # Development notes (gitignored)
```

### New .gitignore Additions

```gitignore
# SLATE Development (Local Only)
.slate_dev/
slate_dev_only/
.dev_tasks.json
.dev_notes/
*.dev.json
*.dev.yaml
dev_*.py
experimental_*.py

# Development cruft
*.prof
*.pstats
debug_*.log
trace_*.log
```

## Implementation Plan

### Phase 1: Separation (Week 1)
1. Create `.slate_dev/` structure
2. Move development-specific files
3. Update `.gitignore`
4. Create `slate_dev_only/` for dev modules

### Phase 2: SLATE-PROJECT Docker (Week 2)
1. Create `docker/slate-project/` image
2. Implement `SlateProjectResilience`
3. Create docker-compose template
4. Test isolation and reconnection

### Phase 3: Adaptive Installer (Week 3)
1. Create `install_slate_user.py`
2. Implement system requirements detection
3. Implement adaptive installation
4. Test on various system configurations

### Phase 4: Update Workflow (Week 4)
1. Implement `SystemRequirementsChecker`
2. Create update manifest format
3. Implement adaptive update patching
4. Test update scenarios

## Success Criteria

1. **Separation**: Development files never appear in GitHub releases
2. **Stability**: Users experience 99%+ uptime with SLATE-USER
3. **Isolation**: Project containers survive SLATE-USER restarts
4. **Adaptability**: Install works on systems from 8GB RAM to workstations
5. **Recovery**: Projects automatically reconnect when SLATE-USER returns
6. **Updates**: Users can update without losing project data

## Commands

```powershell
# Create a new SLATE project
python slate/slate_project_manager.py --create "my-project"

# List running projects
python slate/slate_project_manager.py --list

# Check project health
python slate/slate_project_manager.py --health "my-project"

# Promote dev changes to SLATE-USER
python slate/slate_promote.py --to user

# Install as SLATE-USER (for end users)
python install_slate_user.py
```
