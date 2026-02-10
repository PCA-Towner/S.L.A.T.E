#!/usr/bin/env python3
"""
SLATE Project Runtime

Minimal runtime for SLATE-PROJECT containers.
Maintains connection to parent SLATE-USER and handles resilience.

Modified: 2026-02-10T12:00:00Z | Author: Claude Opus 4.5 | Change: Initial implementation
"""

import asyncio
import json
import os
import signal
import sys
from datetime import datetime
from pathlib import Path

import httpx


class SlateProjectRuntime:
    """Runtime for SLATE-PROJECT containers."""

    def __init__(self):
        self.project_name = os.getenv("PROJECT_NAME", "unnamed")
        self.parent_host = os.getenv("SLATE_PARENT_HOST", "host.docker.internal")
        self.parent_port = int(os.getenv("SLATE_PARENT_PORT", "8080"))
        self.resilience_mode = os.getenv("SLATE_RESILIENCE_MODE", "wait")

        self.parent_url = f"http://{self.parent_host}:{self.parent_port}"
        self.connected = False
        self.running = True
        self.pending_operations = []

        self.workspace = Path("/workspace")
        self.data = Path("/data")
        self.logs = Path("/logs")

    async def start(self):
        """Start the project runtime."""
        print(f"[SLATE-PROJECT] Starting: {self.project_name}")
        print(f"[SLATE-PROJECT] Parent: {self.parent_url}")
        print(f"[SLATE-PROJECT] Resilience: {self.resilience_mode}")

        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT, self._handle_shutdown)

        # Start connection maintenance
        await self.maintain_connection()

    def _handle_shutdown(self, signum, frame):
        """Handle shutdown signals."""
        print(f"[SLATE-PROJECT] Shutdown signal received")
        self.running = False

    async def maintain_connection(self):
        """Maintain connection to parent SLATE-USER."""
        while self.running:
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    response = await client.get(f"{self.parent_url}/api/health")

                    if response.status_code == 200:
                        if not self.connected:
                            print(f"[SLATE-PROJECT] Connected to parent SLATE")
                            self.connected = True
                            await self.process_pending_operations()
                    else:
                        await self.handle_disconnect()

            except Exception as e:
                await self.handle_disconnect()

            await asyncio.sleep(5)

    async def handle_disconnect(self):
        """Handle parent SLATE disconnection."""
        if self.connected:
            print(f"[SLATE-PROJECT] Parent SLATE offline")
            self.connected = False

        if self.resilience_mode == "wait":
            # Queue operations, wait for reconnect
            self.log("Waiting for parent SLATE to come back online...")

        elif self.resilience_mode == "fallback":
            # Use local capabilities
            self.log("Operating in fallback mode...")

        elif self.resilience_mode == "standalone":
            # Continue independently
            self.log("Operating in standalone mode...")

    async def process_pending_operations(self):
        """Process any operations that were queued during disconnect."""
        if self.pending_operations:
            print(f"[SLATE-PROJECT] Processing {len(self.pending_operations)} pending operations")
            for op in self.pending_operations:
                await self.execute_operation(op)
            self.pending_operations.clear()

    async def execute_operation(self, operation: dict):
        """Execute an operation against parent SLATE."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.parent_url}/api/task",
                    json=operation
                )
                return response.json()
        except Exception as e:
            self.log(f"Operation failed: {e}")
            if self.resilience_mode != "standalone":
                self.pending_operations.append(operation)
            return None

    def log(self, message: str):
        """Log a message."""
        timestamp = datetime.now().isoformat()
        log_line = f"[{timestamp}] {message}"
        print(log_line)

        # Also write to log file
        log_file = self.logs / f"{self.project_name}.log"
        with open(log_file, "a") as f:
            f.write(log_line + "\n")

    def get_status(self) -> dict:
        """Get runtime status."""
        return {
            "project": self.project_name,
            "connected": self.connected,
            "resilience_mode": self.resilience_mode,
            "parent_url": self.parent_url,
            "pending_operations": len(self.pending_operations),
            "timestamp": datetime.now().isoformat()
        }


def health_check():
    """Health check for container."""
    # Simple check that runtime can be imported
    print("healthy")
    return True


async def main():
    runtime = SlateProjectRuntime()
    await runtime.start()


if __name__ == "__main__":
    asyncio.run(main())
