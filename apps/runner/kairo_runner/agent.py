"""Runner agent: coordinates sandbox lifecycle and executes dynamic test driver (M3-04, TRD Section 9)."""

import logging
from pathlib import Path
from typing import Dict, List, Optional
from kairo_analysis.models import RouteInventoryRecord
from kairo_findings.models import FindingBase
from kairo_runner.config import runner_settings
from kairo_runner.runtime.base import SandboxRuntime
from kairo_runner.runtime.dev_runtime import DevSandboxRuntime
from kairo_runner.runtime.docker_runtime import DockerSandboxRuntime, is_docker_available
from kairo_tester.driver import DynamicTestDriver
from kairo_tester.models import DynamicTestConfig, DynamicTestResult

logger = logging.getLogger("kairo.runner.agent")


class RunnerAgent:
    """Orchestrates sandbox lifecycle (build, run, test, teardown) for dynamic audit scans."""

    def __init__(self, runtime: Optional[SandboxRuntime] = None):
        self._explicit_runtime = runtime
        self.runtime: SandboxRuntime = runtime or DevSandboxRuntime()

    async def _resolve_runtime(self) -> SandboxRuntime:
        if self._explicit_runtime is not None:
            return self._explicit_runtime
        mode = runner_settings.SANDBOX_MODE.lower()
        if mode == "docker":
            return DockerSandboxRuntime(enable_gvisor=runner_settings.ENABLE_GVISOR)
        if mode == "auto" and await is_docker_available():
            logger.info("Docker daemon detected; using isolated DockerSandboxRuntime.")
            return DockerSandboxRuntime(enable_gvisor=runner_settings.ENABLE_GVISOR)
        logger.warning("Docker daemon unavailable or SANDBOX_MODE=dev; falling back to DevSandboxRuntime.")
        return DevSandboxRuntime()

    async def execute_job(
        self,
        workspace_dir: Path,
        routes: List[RouteInventoryRecord],
        test_config: DynamicTestConfig,
        start_command: Optional[str] = None,
        install_command: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
        port: int = 3000,
        health_path: str = "/api/health",
        startup_timeout_s: float = 120.0,
    ) -> DynamicTestResult:
        """Execute full dynamic sandbox testing lifecycle (build -> run -> test -> teardown)."""
        env = env or {}
        result = DynamicTestResult()
        self.runtime = await self._resolve_runtime()

        try:
            # 1. Build stage
            logger.info("Executing sandbox build for workspace %s", workspace_dir)
            built = await self.runtime.build(workspace_dir, install_command)
            if not built:
                result.errors.append("Sandbox build step failed.")
                return result

            # 2. Run stage (if start command provided)
            if start_command:
                logger.info("Starting application in sandbox (command='%s', port=%d)", start_command, port)
                base_url = await self.runtime.start(
                    workspace_dir=workspace_dir,
                    start_command=start_command,
                    env=env,
                    port=port,
                    health_path=health_path,
                    startup_timeout_s=startup_timeout_s,
                )
                test_config.base_url = base_url

            # 3. Test stage: Execute dynamic test driver
            logger.info("Driving dynamic tests against target at %s", test_config.base_url)
            driver = DynamicTestDriver(test_config)
            result = await driver.execute(routes=routes)

        except Exception as e:
            logger.exception("Dynamic test execution error: %s", e)
            result.errors.append(str(e))
        finally:
            # 4. Teardown stage: Guaranteed cleanup (FR-D1)
            logger.info("Tearing down sandbox containers and processes.")
            await self.runtime.stop()

        return result
