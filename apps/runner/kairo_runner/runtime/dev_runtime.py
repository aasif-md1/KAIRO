"""Development and test sandbox runtime implementation with health polling and safety bounds (M3-03)."""

import asyncio
import os
import subprocess
import time
from pathlib import Path
from typing import Dict, Optional
import httpx


class DevSandboxRuntime:
    """Local development and test sandbox runtime with health polling and teardown guarantees."""

    def __init__(self):
        self.process: Optional[subprocess.Popen] = None
        self.base_url: Optional[str] = None

    async def build(self, workspace_dir: Path, install_command: Optional[str] = None) -> bool:
        """Run install command if specified."""
        if not install_command:
            return True
        try:
            proc = await asyncio.create_subprocess_shell(
                install_command,
                cwd=str(workspace_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()
            return proc.returncode == 0
        except Exception:
            return False

    async def start(
        self,
        workspace_dir: Path,
        start_command: str,
        env: Dict[str, str],
        port: int = 3000,
        health_path: str = "/api/health",
        startup_timeout_s: float = 30.0,
    ) -> str:
        """Start application process and poll health check until ready (FR-D3)."""
        merged_env = os.environ.copy()
        merged_env.update(env)
        merged_env["PORT"] = str(port)

        self.base_url = f"http://127.0.0.1:{port}"

        try:
            self.process = subprocess.Popen(
                start_command,
                shell=True,
                cwd=str(workspace_dir),
                env=merged_env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as e:
            raise RuntimeError(f"Failed to launch application process: {e}") from e

        # Health check polling (FR-D3)
        health_url = f"{self.base_url}{health_path}" if health_path.startswith("/") else f"{self.base_url}/{health_path}"
        start_time = time.monotonic()

        async with httpx.AsyncClient(timeout=2.0) as client:
            while time.monotonic() - start_time < startup_timeout_s:
                if self.process.poll() is not None:
                    raise RuntimeError(f"Application exited prematurely with code {self.process.returncode}")

                try:
                    resp = await client.get(health_url)
                    if resp.status_code in (200, 204):
                        return self.base_url
                except Exception:
                    pass

                await asyncio.sleep(0.5)

        # Timeout reached
        await self.stop()
        raise TimeoutError(f"Application health check at {health_url} timed out after {startup_timeout_s}s (FR-D3)")

    async def stop(self) -> None:
        """Terminate process tree and clean up."""
        if self.process:
            try:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(self.process.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=5,
                    )
                else:
                    self.process.terminate()
                    self.process.wait(timeout=3)
            except Exception:
                try:
                    self.process.kill()
                except Exception:
                    pass
            finally:
                self.process = None
