"""Tests for workspace run layout, provenance tracing, and fail-closed rights policy (M00-C / #3)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hollow_forge.cli import main as cli_main
from hollow_forge.contracts import AssetRequest
from hollow_forge.fixtures import fixtures_dir, load_fixture
from hollow_forge.provenance import (
    ClassifiedArtifact,
    RightsPolicyError,
    RunManifest,
    SourceRecord,
    assert_eligible_for_redistribution,
    assert_eligible_for_training,
    create_run_manifest,
    evaluate_rights,
    sha256_file,
    trace_lineage,
)
from hollow_forge.workspace import WorkspaceBoundary


def test_source_record_template_fails_closed_by_default() -> None:
    tpl = SourceRecord.from_dict(load_fixture("source_record_template.json"))
    assert tpl.rights_status == "unknown"
    assert tpl.approval_status == "pending"

    decision = evaluate_rights((tpl,))
    assert decision.redistribution_allowed is False
    assert decision.training_allowed is False
    assert any("unknown" in r for r in decision.hold_reasons)


def test_example_run_manifest_parses_and_traces() -> None:
    manifest = RunManifest.from_dict(load_fixture("example_run_manifest.json"))
    assert manifest.redistribution_allowed is True
    assert manifest.training_allowed is True
    assert manifest.hold_reasons == ()

    lineage = trace_lineage(manifest)
    assert lineage["asset_id"] == "garden-daisy"
    assert lineage["workflow_id"] == "comfyui-klein4b-trellis2-v1"
    assert len(lineage["artifact_tiers"]["generated"]) == 1
    assert len(lineage["artifact_tiers"]["redistributable"]) == 1
    assert RunManifest.from_json(manifest.to_json()) == manifest


def test_trace_fixture_request_to_inputs_and_workflow_hash(tmp_path: Path) -> None:
    req = AssetRequest.from_dict(load_fixture("daisy_request.json"))
    boundary = WorkspaceBoundary(tmp_path / "workspace")
    layout, manifest = create_run_manifest(
        boundary,
        req,
        run_id="run_trace_daisy_001",
        workflow_id="comfyui-klein4b-trellis2-v1",
    )

    assert layout.request_path.is_file()
    assert layout.manifest_path.is_file()
    assert layout.generated_dir.is_dir()
    assert layout.third_party_dir.is_dir()
    assert layout.redistributable_dir.is_dir()
    assert layout.logs_dir.is_dir()

    # Stored request SHA-256 matches the actual frozen file on disk
    disk_sha = sha256_file(layout.request_path)
    assert manifest.request_sha256 == disk_sha
    assert manifest.inputs[0].sha256 == disk_sha
    assert len(manifest.workflow_sha256) == 64

    # Reload from disk and confirm lineage trace matches
    reloaded = RunManifest.from_json(layout.manifest_path.read_text(encoding="utf-8"))
    assert reloaded == manifest
    assert_eligible_for_redistribution(reloaded)
    assert_eligible_for_training(reloaded)


def test_unknown_rights_sample_is_held_from_redistribution_and_training(tmp_path: Path) -> None:
    req = AssetRequest.from_dict(load_fixture("doorframe_request.json"))
    boundary = WorkspaceBoundary(tmp_path / "workspace")
    unknown_src = SourceRecord(
        source_id="unverified-wood-ref",
        origin_type="third_party",
        relative_path="runs/run_unknown_001/inputs/wood_ref.png",
        sha256="c" * 64,
        license="UNKNOWN",
        rights_status="unknown",
        approval_status="pending",
        notes="Scraped reference without documented rights.",
    )
    attempted_export = ClassifiedArtifact(
        artifact_id="doorframe-glb",
        tier="redistributable",
        relative_path="runs/run_unknown_001/artifacts/redistributable/doorframe.glb",
        sha256="d" * 64,
        size_bytes=102400,
        rights_status="unknown",
        approval_status="pending",
    )
    _, manifest = create_run_manifest(
        boundary,
        req,
        run_id="run_unknown_001",
        inputs=(unknown_src,),
        artifacts=(attempted_export,),
    )

    assert manifest.redistribution_allowed is False
    assert manifest.training_allowed is False
    assert len(manifest.hold_reasons) >= 2

    with pytest.raises(RightsPolicyError):
        assert_eligible_for_redistribution(manifest)
    with pytest.raises(RightsPolicyError):
        assert_eligible_for_training(manifest)


def test_cli_provenance_init_and_inspect(tmp_path: Path, capsys) -> None:
    ws = tmp_path / "workspace"
    daisy_path = fixtures_dir() / "daisy_request.json"
    rc_init = cli_main(
        ["provenance", "init", str(daisy_path), "--workspace", str(ws), "--run-id", "run_cli_001"]
    )
    assert rc_init == 0
    out = capsys.readouterr().out
    assert "run_cli_001" in out

    manifest_file = ws / "runs" / "run_cli_001" / "manifest.json"
    assert manifest_file.is_file()

    rc_insp = cli_main(["provenance", "inspect", str(manifest_file), "--json"])
    assert rc_insp == 0
    traced = json.loads(capsys.readouterr().out)
    assert traced["run_id"] == "run_cli_001"
    assert traced["redistribution_allowed"] is True
    assert traced["training_allowed"] is True
