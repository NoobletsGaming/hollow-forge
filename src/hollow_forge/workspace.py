"""Local workspace boundary enforcement for HollowForge runs and artifacts."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from hollow_forge import __version__


class WorkspaceBoundaryError(ValueError):
    """Raised when a path escapes or attempts to leave the local workspace root."""


def default_workspace_root(cwd: Path | None = None) -> Path:
    """Resolve the local workspace root from HOLLOW_FORGE_WORKSPACE or <cwd>/workspace."""
    env_val = os.environ.get("HOLLOW_FORGE_WORKSPACE")
    if env_val:
        return Path(env_val).expanduser().resolve()
    base = cwd if cwd is not None else Path.cwd()
    return (base / "workspace").resolve()


class WorkspaceBoundary:
    """Confines run outputs, caches, and exports inside a single local directory."""

    SUBDIRS = ("runs", "cache", "exports", "tmp")
    MARKER_NAME = ".hollow-forge-workspace"

    def __init__(self, root: Path) -> None:
        self.root = root.expanduser().resolve()

    def init(self) -> Path:
        """Create the workspace root, standard subdirectories, and marker file."""
        self.root.mkdir(parents=True, exist_ok=True)
        for sub in self.SUBDIRS:
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        marker = self.root / self.MARKER_NAME
        if not marker.exists():
            payload = {
                "hollow_forge_version": __version__,
                "created_at": datetime.now(UTC).isoformat(),
                "subdirs": list(self.SUBDIRS),
            }
            marker.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return self.root

    def resolve_within(self, rel: str | Path) -> Path:
        """Resolve a relative path safely inside self.root or raise WorkspaceBoundaryError."""
        candidate = Path(rel)
        if candidate.is_absolute():
            raise WorkspaceBoundaryError(f"Absolute paths are not permitted: {candidate}")
        resolved = (self.root / candidate).resolve()
        try:
            resolved.relative_to(self.root)
        except ValueError as exc:
            raise WorkspaceBoundaryError(
                f"Path escapes workspace boundary ({self.root}): {rel}"
            ) from exc
        return resolved
