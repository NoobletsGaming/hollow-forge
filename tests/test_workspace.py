"""Tests for local workspace boundary enforcement."""

from __future__ import annotations

from pathlib import Path

import pytest

from hollow_forge.workspace import (
    WorkspaceBoundary,
    WorkspaceBoundaryError,
    default_workspace_root,
)


def test_workspace_init_creates_expected_subdirs(tmp_path: Path) -> None:
    ws = WorkspaceBoundary(tmp_path / "workspace")
    created = ws.init()
    assert created == (tmp_path / "workspace").resolve()
    for sub in WorkspaceBoundary.SUBDIRS:
        assert (created / sub).is_dir()
    assert (created / WorkspaceBoundary.MARKER_NAME).is_file()


def test_workspace_resolve_within_accepts_relative(tmp_path: Path) -> None:
    ws = WorkspaceBoundary(tmp_path / "workspace")
    ws.init()
    target = ws.resolve_within("runs/job_001/manifest.json")
    assert target == ws.root / "runs" / "job_001" / "manifest.json"


def test_workspace_rejects_traversal_and_absolute(tmp_path: Path) -> None:
    ws = WorkspaceBoundary(tmp_path / "workspace")
    ws.init()
    with pytest.raises(WorkspaceBoundaryError):
        ws.resolve_within("../escape.txt")
    with pytest.raises(WorkspaceBoundaryError):
        ws.resolve_within(tmp_path / "outside.txt")


def test_default_workspace_root_respects_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    custom = tmp_path / "custom-ws"
    monkeypatch.setenv("HOLLOW_FORGE_WORKSPACE", str(custom))
    assert default_workspace_root(tmp_path) == custom.resolve()
