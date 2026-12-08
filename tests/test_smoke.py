"""CPU-only offline smoke verification tests."""

from __future__ import annotations

from pathlib import Path

from hollow_forge.adapters import list_registered_adapters
from hollow_forge.cli import run_smoke_check
from hollow_forge.fixtures import load_fixture
from hollow_forge.schemas import list_schema_files, schemas_dir


def test_smoke_probe_fixture_is_cpu_only() -> None:
    probe = load_fixture("smoke_probe.json")
    assert probe["requires_gpu"] is False
    assert probe["requires_weights"] is False
    assert probe["expected_adapters"] == ["modly", "comfyui", "blender"]


def test_registered_adapters_are_available_stubs() -> None:
    adapters = {a.name: a for a in list_registered_adapters()}
    assert list(adapters.keys()) == ["modly", "comfyui", "blender"]
    assert adapters["modly"].implemented is True
    assert adapters["comfyui"].implemented is False
    assert adapters["blender"].implemented is False


def test_schemas_dir_exists() -> None:
    assert schemas_dir().is_dir()
    assert isinstance(list_schema_files(), list)


def test_run_smoke_check_offline(tmp_path: Path) -> None:
    summary = run_smoke_check(workspace_root=tmp_path / "workspace")
    assert summary["adapters"] == ["modly", "comfyui", "blender"]
    assert (tmp_path / "workspace" / "runs").is_dir()
