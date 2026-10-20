"""Base class and context model for audit pipeline stages."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_analysis.models import RouteInventoryRecord
from kairo_findings.models import FindingBase


class StageError(Exception):
    """Raised when a pipeline stage encounters a fatal error."""
    pass


@dataclass
class StageContext:
    """State shared and mutated across stages in a single scan execution."""

    scan_id: str
    project_id: str
    user_id: str
    layers: List[str]
    commit_hash: Optional[str] = None
    rule_set_version: str = "2026.10.0"

    # Filesystem
    source_dir: Optional[Path] = None
    scanned_files_count: int = 0

    # Intermediate outputs
    routes: List[RouteInventoryRecord] = field(default_factory=list)
    raw_findings: List[FindingBase] = field(default_factory=list)
    merged_findings: List[FindingBase] = field(default_factory=list)

    # Status tracking
    is_cancelled: bool = False
    warnings: List[str] = field(default_factory=list)


class BaseStage:
    """Interface for a pipeline stage."""

    name: str = "base"

    async def execute(self, ctx: StageContext, db: AsyncSession) -> None:
        """Run the stage logic, mutating ctx and updating DB records."""
        raise NotImplementedError
