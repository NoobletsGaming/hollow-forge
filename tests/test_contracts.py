"""Contract schema, fixture, validation, and round-trip tests (M00-B / #2)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from hollow_forge.cli import main as cli_main
from hollow_forge.contracts import (
    ArtifactRecord,
    AssetRequest,
    ContractValidationError,
    IncompatibleRiggingError,
    JobResult,
    RunProvenance,
    TypedError,
    UnsafeOutputPathError,
    UnsupportedSchemaVersionError,
)
from hollow_forge.fixtures import fixtures_dir, load_fixture
from hollow_forge.schemas import load_schema

SAMPLE_SHA = "a" * 64
SAMPLE_REQ_SHA = "b" * 64


def _make_success_result() -> JobResult:
    return JobResult(
        schema_version="0.1.0",
        run_id="run_20261208_daisy_001",
        asset_id="garden-daisy",
        status="succeeded",
        route="generate",
        profile="organic",
        artifacts=(
            ArtifactRecord(
                kind="glb",
                relative_path="exports/flora/garden-daisy.glb",
                sha256=SAMPLE_SHA,
                size_bytes=482190,
                mime_type="model/gltf-binary",
            ),
        ),
        provenance=RunProvenance(
            request_sha256=SAMPLE_REQ_SHA,
            schema_version="0.1.0",
            tool_versions={"hollow_forge": "0.1.0", "modly": "0.1.0"},
            model_versions={"lora": "strawberry-hollow-v1.1", "3d": "trellis2"},
            seed=127,
            started_at="2026-12-08T10:00:00Z",
            finished_at="2026-12-08T10:01:53Z",
            duration_seconds=113.0,
            peak_vram_gb=13.4,
        ),
        error=None,
    )


def test_bundled_json_schemas_load() -> None:
    req_schema = load_schema("asset_request.schema.json")
    res_schema = load_schema("job_result.schema.json")
    assert req_schema["properties"]["schema_version"]["const"] == "0.1.0"
    assert res_schema["properties"]["schema_version"]["const"] == "0.1.0"


def test_parse_and_roundtrip_daisy_and_doorframe_fixtures() -> None:
    daisy_raw = load_fixture("daisy_request.json")
    daisy = AssetRequest.from_dict(daisy_raw)
    assert daisy.profile == "organic"
    assert daisy.behaviour.rigging_mode == "procedural_botanical"
    assert daisy.output.include_rig is True
    assert "bee_landing" in daisy.behaviour.sockets
    assert AssetRequest.from_json(daisy.to_json()) == daisy

    door_raw = load_fixture("doorframe_request.json")
    door = AssetRequest.from_dict(door_raw)
    assert door.profile == "static"
    assert door.behaviour.rigging_mode == "none"
    assert door.output.include_rig is False
    assert door.behaviour.movable_parts == ()
    assert AssetRequest.from_json(door.to_json()) == door


@pytest.mark.parametrize(
    "fixture_name,mutator",
    [
        ("doorframe_request.json", lambda d: d["behaviour"].__setitem__("rigging_mode", "hinge_pivot")),
        ("doorframe_request.json", lambda d: d["output"].__setitem__("include_rig", True)),
        ("doorframe_request.json", lambda d: d["behaviour"].__setitem__("movable_parts", ["frame_body"])),
        ("doorframe_request.json", lambda d: d["parts"][0].__setitem__("movable", True)),
        ("daisy_request.json", lambda d: d["behaviour"].__setitem__("rigging_mode", "none")),
        ("daisy_request.json", lambda d: d["behaviour"].__setitem__("rigging_mode", "skeleton_auto")),
    ],
)
def test_reject_incompatible_rigging(fixture_name: str, mutator) -> None:
    raw = copy.deepcopy(load_fixture(fixture_name))
    mutator(raw)
    with pytest.raises(IncompatibleRiggingError):
        AssetRequest.from_dict(raw)


@pytest.mark.parametrize(
    "bad_path",
    [
        "../escape.glb",
        "exports/../../escape.glb",
        "/etc/passwd",
        r"C:\outside\evil.glb",
        "C:/outside/evil.glb",
        r"\\server\share\evil.glb",
    ],
)
def test_reject_unsafe_output_paths_on_request_and_result(bad_path: str) -> None:
    req_raw = copy.deepcopy(load_fixture("doorframe_request.json"))
    req_raw["output"]["relative_path"] = bad_path
    with pytest.raises(UnsafeOutputPathError):
        AssetRequest.from_dict(req_raw)

    res_raw = _make_success_result().to_dict()
    res_raw["artifacts"][0]["relative_path"] = bad_path
    with pytest.raises(UnsafeOutputPathError):
        JobResult.from_dict(res_raw)


def test_job_result_roundtrip_success_and_typed_error() -> None:
    ok_res = _make_success_result()
    assert JobResult.from_json(ok_res.to_json()) == ok_res

    fail_res = JobResult(
        schema_version="0.1.0",
        run_id="run_20261208_daisy_002",
        asset_id="garden-daisy",
        status="failed",
        route="generate",
        profile="organic",
        artifacts=(),
        provenance=ok_res.provenance,
        error=TypedError(
            code="VRAM_EXCEEDED",
            message="Peak VRAM exceeded 16.0 GB budget",
            stage="trellis2_generate",
            retryable=True,
            details={"peak_vram_gb": 16.4},
        ),
    )
    assert JobResult.from_json(fail_res.to_json()) == fail_res

    # Status/error consistency checks
    bad_fail = fail_res.to_dict()
    bad_fail["error"] = None
    with pytest.raises(ContractValidationError):
        JobResult.from_dict(bad_fail)


@pytest.mark.parametrize("unknown_version", ["0.2.0", "2.0.0", "9.9.9"])
def test_reject_unknown_schema_version(unknown_version: str) -> None:
    req_raw = copy.deepcopy(load_fixture("daisy_request.json"))
    req_raw["schema_version"] = unknown_version
    with pytest.raises(UnsupportedSchemaVersionError):
        AssetRequest.from_dict(req_raw)

    res_raw = _make_success_result().to_dict()
    res_raw["schema_version"] = unknown_version
    with pytest.raises(UnsupportedSchemaVersionError):
        JobResult.from_dict(res_raw)


def test_cli_validate_command(tmp_path: Path, capsys) -> None:
    daisy_path = fixtures_dir() / "daisy_request.json"
    door_path = fixtures_dir() / "doorframe_request.json"
    assert cli_main(["validate", str(daisy_path)]) == 0
    assert "garden-daisy" in capsys.readouterr().out
    assert cli_main(["validate", str(door_path)]) == 0
    assert "cottage-doorframe" in capsys.readouterr().out

    bad_file = tmp_path / "bad_request.json"
    bad_raw = copy.deepcopy(load_fixture("doorframe_request.json"))
    bad_raw["schema_version"] = "9.9.9"
    bad_file.write_text(json.dumps(bad_raw), encoding="utf-8")
    assert cli_main(["validate", str(bad_file)]) == 1
    assert "UnsupportedSchemaVersionError" in capsys.readouterr().err
