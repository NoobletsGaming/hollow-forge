"""Fixture-backed Modly adapter tests covering discovery, replay, errors, timeout & cancel (M01-A / #5)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hollow_forge.adapters.modly import (
    FixtureModlyTransport,
    ModlyAdapter,
    ModlyCancelledError,
    ModlyCapabilityError,
    ModlyTimeoutError,
)
from hollow_forge.cli import main as cli_main
from hollow_forge.workspace import WorkspaceBoundary


def test_modly_discover_from_fixture_snapshot() -> None:
    adapter = ModlyAdapter(transport=FixtureModlyTransport())
    assert adapter.is_available() is True

    report = adapter.discover()
    assert report.api_version == "0.5.2"
    assert report.route_count == 61
    assert report.extension_errors == {}

    model_ids = {m.id: m for m in report.models}
    assert model_ids["trellis2/generate"].downloaded is True
    assert model_ids["trellis2/refine"].downloaded is True
    assert model_ids["hunyuan3d-2-1-shape/generate"].downloaded is True
    assert model_ids["partcrafter/object"].downloaded is False
    assert "prepare_for_game" in report.optimize_ops
    assert len(report.optimize_ops) == 14


def test_modly_fixture_replay_smoke_job(tmp_path: Path) -> None:
    transport = FixtureModlyTransport()
    adapter = ModlyAdapter(transport=transport)
    img = tmp_path / "mossy-mailbox.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\nfake-png")

    ws = WorkspaceBoundary(tmp_path / "workspace")
    ws.init()
    artifact = adapter.run_image_job(
        img,
        boundary=ws,
        dest_relpath="runs/smoke_001/artifacts/generated/mossy-mailbox.glb",
        model_id="trellis2/generate",
        params={"seed": 127},
        poll_interval=0.0,
    )

    assert artifact.job_id == "fixture_job_001"
    assert artifact.local_path.is_file()
    assert artifact.size_bytes > 0
    assert len(artifact.sha256) == 64
    assert len(transport.submitted_jobs) == 1
    assert adapter.unload_all() == {"unloaded": True}


def test_modly_missing_and_undownloaded_capability_errors(tmp_path: Path) -> None:
    adapter = ModlyAdapter(transport=FixtureModlyTransport())
    img = tmp_path / "input.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")

    with pytest.raises(ModlyCapabilityError, match="not installed"):
        adapter.submit_image(img, model_id="nonexistent/model")

    with pytest.raises(ModlyCapabilityError, match="not downloaded"):
        adapter.submit_image(img, model_id="partcrafter/object")


def test_modly_timeout_triggers_cancel_and_raises(tmp_path: Path) -> None:
    transport = FixtureModlyTransport(
        job_statuses=[{"status": "running", "progress": 0.1, "message": "Still working..."}]
    )
    adapter = ModlyAdapter(transport=transport)
    img = tmp_path / "input.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")

    job_id = adapter.submit_image(img, model_id="trellis2/generate")
    with pytest.raises(ModlyTimeoutError):
        adapter.poll(job_id, timeout_seconds=0.01, poll_interval=0.005, cancel_on_timeout=True)
    assert job_id in transport.cancelled_jobs


def test_modly_explicit_cancellation_raises(tmp_path: Path) -> None:
    transport = FixtureModlyTransport(
        job_statuses=[{"status": "running", "progress": 0.2, "message": "Running"}]
    )
    adapter = ModlyAdapter(transport=transport)
    img = tmp_path / "input.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")

    job_id = adapter.submit_image(img, model_id="trellis2/generate")
    cancel_res = adapter.cancel(job_id)
    assert cancel_res["cancelled"] is True
    with pytest.raises(ModlyCancelledError):
        adapter.poll(job_id, timeout_seconds=1.0, poll_interval=0.0)


def test_cli_modly_discover_fixture(capsys) -> None:
    rc = cli_main(["modly", "discover", "--fixture", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["api_version"] == "0.5.2"
    assert len(payload["models"]) == 6
