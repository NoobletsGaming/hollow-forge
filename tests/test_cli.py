"""Tests for the HollowForge CLI entrypoint."""

from __future__ import annotations

import json
import subprocess
import sys

from hollow_forge import __version__
from hollow_forge.cli import main


def test_cli_help_exits_zero() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "hollow_forge", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "hollow-forge" in proc.stdout
    assert "smoke" in proc.stdout


def test_cli_version_exits_zero() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "hollow_forge", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert __version__ in proc.stdout


def test_cli_info_json(capsys) -> None:
    rc = main(["info", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["version"] == __version__
    names = [a["name"] for a in payload["adapters"]]
    assert names == ["modly", "comfyui", "blender"]


def test_cli_smoke_command(tmp_path, capsys) -> None:
    ws = tmp_path / "ws"
    rc = main(["smoke", "--workspace", str(ws)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "PASSED" in out
    assert (ws / "runs").is_dir()
