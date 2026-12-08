"""Versioned JSON schema registry for HollowForge contracts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from hollow_forge import SCHEMA_VERSION

SUPPORTED_SCHEMA_VERSIONS: frozenset[str] = frozenset({SCHEMA_VERSION})

__all__ = [
    "SCHEMA_VERSION",
    "SUPPORTED_SCHEMA_VERSIONS",
    "list_schema_files",
    "load_schema",
    "schemas_dir",
]


def schemas_dir() -> Path:
    """Return the package directory containing versioned JSON schemas."""
    return Path(__file__).resolve().parent


def list_schema_files() -> list[Path]:
    """Return sorted JSON schema files bundled in hollow_forge.schemas."""
    return sorted(schemas_dir().glob("*.json"))


def load_schema(name: str) -> dict[str, Any]:
    """Load a bundled JSON schema by filename (e.g. 'asset_request.schema.json')."""
    path = schemas_dir() / name
    if not path.exists():
        raise FileNotFoundError(f"Schema not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))
