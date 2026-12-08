"""Offline CPU-only test fixtures for HollowForge."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

__all__ = ["fixtures_dir", "load_fixture"]


def fixtures_dir() -> Path:
    """Return the package directory containing static JSON fixtures."""
    return Path(__file__).resolve().parent


def load_fixture(name: str) -> dict[str, Any]:
    """Load a bundled JSON fixture by filename (e.g. 'smoke_probe.json')."""
    path = fixtures_dir() / name
    if not path.exists():
        raise FileNotFoundError(f"Fixture not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))
