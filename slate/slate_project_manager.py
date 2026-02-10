#!/usr/bin/env python3
"""
SLATE Project Manager

Manages isolated SLATE-PROJECT containers for development work.
Projects run in Docker containers with their own mini-SLATE runtime,
isolated from the main SLATE-USER stability.

Modified: 2026-02-10T12:00:00Z | Author: Claude Opus 4.5 | Change: Initial implementation
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

# Add workspace root to path
WORKSPACE_ROOT = Path(__file__).parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))


@dataclass
class ProjectConfig:
    """Configuration for a SLATE project."""
    name: str
    created: str
    path: str
    docker_image: str = "ghcr.io/synchronizedlivingarchitecture/slate-project:latest"
    resilience_mode: str = "wait"  # wait, fallback, standalone
    gpu_enabled: bool = False
    parent_host: str = "host.docker.internal"
    parent_port: int = 8080
    status: str = "stopped"
    container_id: Optional[str] = None


@dataclass
class ProjectState:
    """State of all SLATE projects."""
    projects: dict = field(default_factory=dict)
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())


class SlateProjectManager:
    """
    Manages SLATE-PROJECT containers.

    Projects are isolated Docker environments that:
    - Have their own mini-SLATE runtime
    - Connect back to parent SLATE-USER for services
    - Survive SLATE-USER restarts gracefully
    - Can run in standalone mode if needed
    """

    PROJECTS_DIR = WORKSPACE_ROOT / ".slate_projects"
    STATE_FILE = WORKSPACE_ROOT / ".slate_projects_state.json"
    TEMPLATE_DIR = WORKSPACE_ROOT / "docker" / "slate-project"

    def __init__(self):
        self.projects_dir = self.PROJECTS_DIR
        self.projects_dir.mkdir(exist_ok=True)
        self.state = self._load_state()

    def _load_state(self) -> ProjectState:
        """Load project state from disk."""
        if self.STATE_FILE.exists():
            try:
                data = json.loads(self.STATE_FILE.read_text())
                state = ProjectState()
                state.projects = {
                    name: ProjectConfig(**config)
                    for name, config in data.get("projects", {}).items()
                }
                state.last_updated = data.get("last_updated", datetime.now().isoformat())
                return state
            except Exception as e:
                print(f"Warning: Could not load state: {e}")
        return ProjectState()

    def _save_state(self):
        """Save project state to disk."""
        data = {
            "projects": {
                name: {
                    "name": p.name,
                    "created": p.created,
                    "path": p.path,
                    "docker_image": p.docker_image,
                    "resilience_mode": p.resilience_mode,
                    "gpu_enabled": p.gpu_enabled,
                    "parent_host": p.parent_host,
                    "parent_port": p.parent_port,
                    "status": p.status,
                    "container_id": p.container_id,
                }
                for name, p in self.state.projects.items()
            },
            "last_updated": datetime.now().isoformat()
        }
        self.STATE_FILE.write_text(json.dumps(data, indent=2))

    def create_project(self, name: str, gpu: bool = False,
                       resilience: str = "wait") -> ProjectConfig:
        """Create a new SLATE project."""
        # Validate name
        if not name.replace("-", "").replace("_", "").isalnum():
            raise ValueError("Project name must be alphanumeric with - or _")

        if name in self.state.projects:
            raise ValueError(f"Project '{name}' already exists")

        # Create project directory
        project_dir = self.projects_dir / name
        project_dir.mkdir(exist_ok=True)

        # Create project structure
        (project_dir / "workspace").mkdir(exist_ok=True)
        (project_dir / "data").mkdir(exist_ok=True)
        (project_dir / "logs").mkdir(exist_ok=True)

        # Create docker-compose.yml
        compose_content = self._generate_compose(name, gpu, resilience)
        (project_dir / "docker-compose.yml").write_text(compose_content)

        # Create .env file
        env_content = self._generate_env(name, resilience)
        (project_dir / ".env").write_text(env_content)

        # Create project config
        config = ProjectConfig(
            name=name,
            created=datetime.now().isoformat(),
            path=str(project_dir),
            gpu_enabled=gpu,
            resilience_mode=resilience,
            status="created"
        )

        self.state.projects[name] = config
        self._save_state()

        print(f"✓ Created project: {name}")
        print(f"  Path: {project_dir}")
        print(f"  GPU: {'enabled' if gpu else 'disabled'}")
        print(f"  Resilience: {resilience}")
        print(f"\n  To start: python slate/slate_project_manager.py --start {name}")

        return config

    def _generate_compose(self, name: str, gpu: bool, resilience: str) -> str:
        """Generate docker-compose.yml for project."""
        gpu_section = """
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]""" if gpu else ""

        return f"""# SLATE Project: {name}
# Generated: {datetime.now().isoformat()}
# Resilience Mode: {resilience}

version: '3.8'

services:
  {name}:
    image: ${{SLATE_PROJECT_IMAGE:-ghcr.io/synchronizedlivingarchitecture/slate-project:latest}}
    container_name: slate-project-{name}
    environment:
      - SLATE_PARENT_HOST=${{SLATE_PARENT_HOST:-host.docker.internal}}
      - SLATE_PARENT_PORT=${{SLATE_PARENT_PORT:-8080}}
      - SLATE_RESILIENCE_MODE=${{SLATE_RESILIENCE_MODE:-{resilience}}}
      - PROJECT_NAME={name}
      - PYTHONUNBUFFERED=1
    volumes:
      - ./workspace:/workspace
      - ./data:/data
      - ./logs:/logs
    networks:
      - slate-network
    healthcheck:
      test: ["CMD", "python", "-c", "print('healthy')"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped{gpu_section}

networks:
  slate-network:
    driver: bridge
    name: slate-{name}-network
"""

    def _generate_env(self, name: str, resilience: str) -> str:
        """Generate .env file for project."""
        return f"""# SLATE Project Environment: {name}
# Generated: {datetime.now().isoformat()}

PROJECT_NAME={name}
SLATE_PARENT_HOST=host.docker.internal
SLATE_PARENT_PORT=8080
SLATE_RESILIENCE_MODE={resilience}
SLATE_PROJECT_IMAGE=ghcr.io/synchronizedlivingarchitecture/slate-project:latest
"""

    def start_project(self, name: str) -> bool:
        """Start a SLATE project container."""
        if name not in self.state.projects:
            print(f"Error: Project '{name}' not found")
            return False

        project = self.state.projects[name]
        project_dir = Path(project.path)

        if not project_dir.exists():
            print(f"Error: Project directory not found: {project_dir}")
            return False

        try:
            # Start with docker-compose
            result = subprocess.run(
                ["docker", "compose", "up", "-d"],
                cwd=project_dir,
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                project.status = "running"
                # Get container ID
                id_result = subprocess.run(
                    ["docker", "compose", "ps", "-q"],
                    cwd=project_dir,
                    capture_output=True,
                    text=True
                )
                if id_result.stdout.strip():
                    project.container_id = id_result.stdout.strip().split("\n")[0]

                self._save_state()
                print(f"✓ Started project: {name}")
                return True
            else:
                print(f"Error starting project: {result.stderr}")
                return False

        except FileNotFoundError:
            print("Error: Docker not found. Please install Docker.")
            return False

    def stop_project(self, name: str) -> bool:
        """Stop a SLATE project container."""
        if name not in self.state.projects:
            print(f"Error: Project '{name}' not found")
            return False

        project = self.state.projects[name]
        project_dir = Path(project.path)

        try:
            result = subprocess.run(
                ["docker", "compose", "down"],
                cwd=project_dir,
                capture_output=True,
                text=True
            )

            project.status = "stopped"
            project.container_id = None
            self._save_state()

            print(f"✓ Stopped project: {name}")
            return True

        except Exception as e:
            print(f"Error stopping project: {e}")
            return False

    def list_projects(self) -> list:
        """List all SLATE projects."""
        projects = []

        for name, config in self.state.projects.items():
            # Check actual container status
            status = self._check_container_status(name)
            config.status = status
            projects.append(config)

        self._save_state()
        return projects

    def _check_container_status(self, name: str) -> str:
        """Check if container is actually running."""
        try:
            result = subprocess.run(
                ["docker", "ps", "-q", "-f", f"name=slate-project-{name}"],
                capture_output=True,
                text=True
            )
            if result.stdout.strip():
                return "running"
            return "stopped"
        except Exception:
            return "unknown"

    def get_project_health(self, name: str) -> dict:
        """Get health status of a project."""
        if name not in self.state.projects:
            return {"error": f"Project '{name}' not found"}

        project = self.state.projects[name]
        project_dir = Path(project.path)

        health = {
            "name": name,
            "status": self._check_container_status(name),
            "path": str(project_dir),
            "gpu_enabled": project.gpu_enabled,
            "resilience_mode": project.resilience_mode,
            "parent_connection": "unknown",
            "logs_available": (project_dir / "logs").exists(),
        }

        # Check parent connection
        if health["status"] == "running":
            try:
                result = subprocess.run(
                    ["docker", "exec", f"slate-project-{name}",
                     "python", "-c",
                     "import urllib.request; urllib.request.urlopen('http://host.docker.internal:8080/api/health', timeout=2)"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                health["parent_connection"] = "connected" if result.returncode == 0 else "disconnected"
            except Exception:
                health["parent_connection"] = "unknown"

        return health

    def delete_project(self, name: str, force: bool = False) -> bool:
        """Delete a SLATE project."""
        if name not in self.state.projects:
            print(f"Error: Project '{name}' not found")
            return False

        project = self.state.projects[name]

        # Stop if running
        if self._check_container_status(name) == "running":
            if not force:
                print(f"Project '{name}' is running. Use --force to delete anyway.")
                return False
            self.stop_project(name)

        # Remove directory
        project_dir = Path(project.path)
        if project_dir.exists():
            shutil.rmtree(project_dir)

        # Remove from state
        del self.state.projects[name]
        self._save_state()

        print(f"✓ Deleted project: {name}")
        return True


def main():
    parser = argparse.ArgumentParser(
        description="SLATE Project Manager - Manage isolated project containers"
    )

    parser.add_argument(
        "--create", "-c",
        metavar="NAME",
        help="Create a new SLATE project"
    )
    parser.add_argument(
        "--start", "-s",
        metavar="NAME",
        help="Start a project container"
    )
    parser.add_argument(
        "--stop", "-x",
        metavar="NAME",
        help="Stop a project container"
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="List all projects"
    )
    parser.add_argument(
        "--health", "-H",
        metavar="NAME",
        help="Check project health"
    )
    parser.add_argument(
        "--delete", "-d",
        metavar="NAME",
        help="Delete a project"
    )
    parser.add_argument(
        "--gpu",
        action="store_true",
        help="Enable GPU for project (with --create)"
    )
    parser.add_argument(
        "--resilience",
        choices=["wait", "fallback", "standalone"],
        default="wait",
        help="Resilience mode (with --create)"
    )
    parser.add_argument(
        "--force", "-f",
        action="store_true",
        help="Force operation"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON"
    )

    args = parser.parse_args()
    manager = SlateProjectManager()

    if args.create:
        manager.create_project(args.create, gpu=args.gpu, resilience=args.resilience)

    elif args.start:
        manager.start_project(args.start)

    elif args.stop:
        manager.stop_project(args.stop)

    elif args.list:
        projects = manager.list_projects()
        if args.json:
            print(json.dumps([{
                "name": p.name,
                "status": p.status,
                "path": p.path,
                "gpu": p.gpu_enabled,
                "resilience": p.resilience_mode
            } for p in projects], indent=2))
        else:
            if not projects:
                print("No projects found.")
            else:
                print("\nSLATE Projects:")
                print("-" * 60)
                for p in projects:
                    status_icon = "🟢" if p.status == "running" else "⚪"
                    gpu_icon = "🎮" if p.gpu_enabled else ""
                    print(f"  {status_icon} {p.name} [{p.resilience_mode}] {gpu_icon}")
                    print(f"     Path: {p.path}")
                print("-" * 60)

    elif args.health:
        health = manager.get_project_health(args.health)
        if args.json:
            print(json.dumps(health, indent=2))
        else:
            print(f"\nProject Health: {args.health}")
            print("-" * 40)
            for key, value in health.items():
                print(f"  {key}: {value}")

    elif args.delete:
        manager.delete_project(args.delete, force=args.force)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
