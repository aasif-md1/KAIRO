"""SandboxRuntime interface for container and process isolation (M3-01, TRD Section 9)."""

from pathlib import Path
from typing import Dict, Optional, Protocol, runtime_checkable


@runtime_checkable
class SandboxRuntime(Protocol):
    """Abstraction for building, running, and isolating scanned web applications."""

    async def build(self, workspace_dir: Path, install_command: Optional[str] = None) -> bool:
        """Run install command inside build container / sandbox."""
        ...

    async def start(
        self,
        workspace_dir: Path,
        start_command: str,
        env: Dict[str, str],
        port: int = 3000,
        health_path: str = "/api/health",
        startup_timeout_s: float = 120.0,
    ) -> str:
        """Start application in isolated sandbox and poll health endpoint until ready. Returns base URL."""
        ...

    async def stop(self) -> None:
        """Tear down containers, processes, networks, and scratch volumes."""
        ...
