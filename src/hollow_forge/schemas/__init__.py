"""Schema registry helpers (versioned request/job contracts arrive in M00-B / #2)."""

from __future__ import annotations

from pathlib import Path

from hollow_forge import SCHEMA_VERSION

__all__ = ["SCHEMA_VERSION", "list_schema_files", "schemas_dir"]


def schemas_dir() -> Path:
    """Return the package directory reserved for versioned JSON schemas."""
    return Path(__file__).resolve().parent


def list_schema_files() -> list[Path]:
    """Return sorted JSON schema files currently bundled in hollow_forge.schemas."""
    return sorted(schemas_dir().glob("*.json"))
