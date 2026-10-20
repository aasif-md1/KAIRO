"""Route candidate selection and context assembly (FR-L1, TRD Section 8, M2-05)."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set
from kairo_analysis.models import RouteInventoryRecord, ThreeValuedSignal


@dataclass
class AssembledFileBlock:
    file_path: str
    start_line: int
    end_line: int
    content: str
    valid_lines: Set[int] = field(default_factory=set)


@dataclass
class RouteReviewContext:
    route_id: str
    method: str
    path: str
    handler_file: str
    files: List[AssembledFileBlock]
    full_context_text: str
    all_valid_lines: Dict[str, Set[int]]


def is_route_review_candidate(route: RouteInventoryRecord) -> bool:
    """Check if route qualifies for AI logic review (FR-L1).

    A route qualifies when:
    1. Inventory shows no detected ownership or role check (ThreeValuedSignal != DETECTED)
    2. AND the route either writes data (POST, PUT, PATCH, DELETE) or takes an identifier parameter.
    """
    if route.ownership_check == ThreeValuedSignal.DETECTED or route.role_check == ThreeValuedSignal.DETECTED:
        return False

    is_write = route.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}
    has_id_param = any(p in route.path.lower() for p in [":id", "{id}", "<id>", "<int:id>", "<uuid:id>", "/:"])

    return is_write or has_id_param


class ContextAssembler:
    """Collects bounded context (handler, middleware, models) with line numbering."""

    def __init__(self, project_root: Path, max_lines_per_file: int = 150):
        self.project_root = project_root
        self.max_lines_per_file = max_lines_per_file

    def assemble_context(self, route: RouteInventoryRecord) -> Optional[RouteReviewContext]:
        """Assemble line-numbered context for a qualified route."""
        route_id = f"{route.method} {route.path}"
        blocks: List[AssembledFileBlock] = []
        all_valid_lines: Dict[str, Set[int]] = {}

        # 1. Handler file block
        handler_path = self.project_root / route.handler_file if route.handler_file else None
        if handler_path and handler_path.is_file():
            rel_path = str(handler_path.relative_to(self.project_root)).replace("\\", "/")
            try:
                lines = handler_path.read_text(encoding="utf-8", errors="replace").splitlines()
                total_lines = len(lines)

                # Focus slice around handler start_line
                start = max(1, route.start_line - 5)
                end = min(total_lines, start + self.max_lines_per_file)

                numbered_lines: List[str] = []
                valid_set: Set[int] = set()
                for line_no in range(start, end + 1):
                    valid_set.add(line_no)
                    numbered_lines.append(f"{line_no:4d}: {lines[line_no - 1]}")

                content_str = f"--- File: {rel_path} (Lines {start}-{end}) ---\n" + "\n".join(numbered_lines)
                block = AssembledFileBlock(
                    file_path=rel_path,
                    start_line=start,
                    end_line=end,
                    content=content_str,
                    valid_lines=valid_set,
                )
                blocks.append(block)
                all_valid_lines[rel_path] = valid_set
            except Exception:
                pass

        if not blocks:
            return None

        full_text = "\n\n".join(b.content for b in blocks)
        return RouteReviewContext(
            route_id=route_id,
            method=route.method,
            path=route.path,
            handler_file=route.handler_file,
            files=blocks,
            full_context_text=full_text,
            all_valid_lines=all_valid_lines,
        )
