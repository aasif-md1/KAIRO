"""Isolated Docker container sandbox runtime with resource limits and gVisor support (M3-02, Gate 3)."""

import asyncio
import logging
import os
import secrets
import socket
import time
from pathlib import Path
from typing import Dict, List, Optional

import httpx

logger = logging.getLogger("kairo.runner.docker")


def _find_free_port() -> int:
    """Bind an ephemeral localhost port and return it."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def detect_runtime_image(workspace_dir: Path) -> str:
    """Select an appropriate base Docker image for the target application."""
    node_candidates = [
        workspace_dir / "package.json",
        workspace_dir / "server" / "package.json",
        workspace_dir / "backend" / "package.json",
        workspace_dir / "api" / "package.json",
        workspace_dir / "client" / "package.json",
    ]
    if any(p.exists() for p in node_candidates):
        return "node:20-alpine"
    py_candidates = [
        workspace_dir / "pyproject.toml",
        workspace_dir / "requirements.txt",
        workspace_dir / "server" / "requirements.txt",
        workspace_dir / "backend" / "requirements.txt",
        workspace_dir / "api" / "requirements.txt",
    ]
    if any(p.exists() for p in py_candidates):
        return "python:3.12-slim"
    return "alpine:3.20"


async def is_docker_available() -> bool:
    """Check whether the Docker CLI and daemon are reachable."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "docker",
            "info",
            "--format",
            "{{.ServerVersion}}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await asyncio.wait_for(proc.communicate(), timeout=5.0)
        return proc.returncode == 0
    except Exception:
        return False


class DockerSandboxRuntime:
    """Isolated Docker container runtime for executing untrusted target applications."""

    def __init__(
        self,
        enable_gvisor: bool = False,
        memory_limit: str = "1024m",
        cpu_limit: str = "1.0",
        pids_limit: int = 128,
        read_only_rootfs: bool = False,
    ):
        self.enable_gvisor = enable_gvisor
        self.memory_limit = memory_limit
        self.cpu_limit = cpu_limit
        self.pids_limit = pids_limit
        self.read_only_rootfs = read_only_rootfs
        self.container_name: Optional[str] = None
        self.custom_image_tag: Optional[str] = None
        self.image_name: Optional[str] = None
        self.base_url: Optional[str] = None

    def build_run_args(
        self,
        workspace_dir: Path,
        image: str,
        start_command: str,
        env: Dict[str, str],
        container_port: int,
        host_port: int,
        container_name: str,
    ) -> List[str]:
        """Construct hardened `docker run` arguments for container isolation."""
        args: List[str] = [
            "docker",
            "run",
            "-d",
            "--rm",
            "--name",
            container_name,
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges:true",
            f"--pids-limit={self.pids_limit}",
            f"--memory={self.memory_limit}",
            f"--cpus={self.cpu_limit}",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=512m",
            "-p",
            f"127.0.0.1:{host_port}:{container_port}",
            "-v",
            f"{workspace_dir.resolve()}:/workspace",
            "-w",
            "/workspace",
        ]

        if self.enable_gvisor:
            args.extend(["--runtime=runsc"])

        if self.read_only_rootfs:
            args.append("--read-only")

        merged_env = dict(env)
        merged_env["PORT"] = str(container_port)
        for k, v in merged_env.items():
            args.extend(["-e", f"{k}={v}"])

        args.append(image)
        args.extend(["sh", "-lc", start_command])
        return args

    async def build(self, workspace_dir: Path, install_command: Optional[str] = None) -> bool:
        """Prepare container image and run optional install command inside an ephemeral container."""
        dockerfile = workspace_dir / "Dockerfile"
        if dockerfile.exists():
            tag = f"kairo-target-{secrets.token_hex(6)}"
            proc = await asyncio.create_subprocess_exec(
                "docker",
                "build",
                "-t",
                tag,
                str(workspace_dir.resolve()),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await proc.communicate()
            if proc.returncode != 0:
                logger.error("Docker build failed: %s", stderr.decode(errors="replace"))
                return False
            self.custom_image_tag = tag
            self.image_name = tag
        else:
            self.image_name = detect_runtime_image(workspace_dir)

        if not install_command:
            return True

        build_container = f"kairo-build-{secrets.token_hex(6)}"
        cmd = [
            "docker",
            "run",
            "--rm",
            "--name",
            build_container,
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges:true",
            f"--pids-limit={self.pids_limit}",
            f"--memory={self.memory_limit}",
            f"--cpus={self.cpu_limit}",
            "-v",
            f"{workspace_dir.resolve()}:/workspace",
            "-w",
            "/workspace",
            self.image_name,
            "sh",
            "-lc",
            install_command,
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        if proc.returncode != 0:
            logger.error("Container install command failed: %s", stderr.decode(errors="replace"))
            return False
        return True

    async def start(
        self,
        workspace_dir: Path,
        start_command: str,
        env: Dict[str, str],
        port: int = 3000,
        health_path: str = "/api/health",
        startup_timeout_s: float = 120.0,
    ) -> str:
        """Start the target application inside an isolated Docker container and poll health."""
        image = self.image_name or detect_runtime_image(workspace_dir)
        host_port = _find_free_port()
        self.container_name = f"kairo-sandbox-{secrets.token_hex(6)}"
        self.base_url = f"http://127.0.0.1:{host_port}"

        run_args = self.build_run_args(
            workspace_dir=workspace_dir,
            image=image,
            start_command=start_command,
            env=env,
            container_port=port,
            host_port=host_port,
            container_name=self.container_name,
        )

        proc = await asyncio.create_subprocess_exec(
            *run_args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        if proc.returncode != 0:
            err_msg = stderr.decode(errors="replace").strip()
            raise RuntimeError(f"Failed to start Docker sandbox container: {err_msg}")

        health_url = (
            f"{self.base_url}{health_path}"
            if health_path.startswith("/")
            else f"{self.base_url}/{health_path}"
        )
        start_time = time.monotonic()

        async with httpx.AsyncClient(timeout=2.0) as client:
            while time.monotonic() - start_time < startup_timeout_s:
                # Check if container exited prematurely
                inspect_proc = await asyncio.create_subprocess_exec(
                    "docker",
                    "inspect",
                    "-f",
                    "{{.State.Running}}",
                    self.container_name,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                out, _ = await inspect_proc.communicate()
                if inspect_proc.returncode != 0 or out.decode().strip() != "true":
                    logs_proc = await asyncio.create_subprocess_exec(
                        "docker",
                        "logs",
                        "--tail",
                        "30",
                        self.container_name,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.STDOUT,
                    )
                    log_out, _ = await logs_proc.communicate()
                    await self.stop()
                    raise RuntimeError(
                        f"Sandbox container exited prematurely: {log_out.decode(errors='replace').strip()}"
                    )

                try:
                    resp = await client.get(health_url)
                    if resp.status_code < 500:
                        return self.base_url
                except Exception:
                    pass

                try:
                    root_resp = await client.get(f"{self.base_url}/")
                    if root_resp.status_code < 500:
                        return self.base_url
                except Exception:
                    pass

                await asyncio.sleep(0.5)

        await self.stop()
        raise TimeoutError(
            f"Container health check at {health_url} timed out after {startup_timeout_s}s"
        )

    async def stop(self) -> None:
        """Force-remove the sandbox container and any ephemeral built image."""
        if self.container_name:
            try:
                proc = await asyncio.create_subprocess_exec(
                    "docker",
                    "rm",
                    "-f",
                    self.container_name,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                )
                await proc.communicate()
            except Exception:
                pass
            finally:
                self.container_name = None

        if self.custom_image_tag:
            try:
                proc = await asyncio.create_subprocess_exec(
                    "docker",
                    "rmi",
                    "-f",
                    self.custom_image_tag,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                )
                await proc.communicate()
            except Exception:
                pass
            finally:
                self.custom_image_tag = None
