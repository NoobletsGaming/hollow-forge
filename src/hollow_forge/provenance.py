"""Workspace run layout, provenance manifests, and fail-closed rights policy (M00-C / #3)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from hollow_forge import SCHEMA_VERSION, __version__
from hollow_forge.contracts import (
    SHA256_RE,
    AssetRequest,
    ContractValidationError,
    validate_safe_relative_path,
    validate_schema_version,
)
from hollow_forge.workspace import WorkspaceBoundary

ALLOWED_ORIGIN_TYPES: frozenset[str] = frozenset({"project_original", "generated", "third_party"})
ALLOWED_RIGHTS_STATUSES: frozenset[str] = frozenset(
    {"cleared_owned", "cleared_permissive", "non_commercial_only", "restricted", "unknown"}
)
ALLOWED_APPROVAL_STATUSES: frozenset[str] = frozenset({"pending", "approved", "rejected", "revoked"})
ALLOWED_ARTIFACT_TIERS: frozenset[str] = frozenset({"generated", "third_party", "redistributable"})

REDISTRIBUTABLE_RIGHTS: frozenset[str] = frozenset({"cleared_owned", "cleared_permissive"})
TRAINABLE_RIGHTS: frozenset[str] = frozenset({"cleared_owned", "cleared_permissive"})


class RightsPolicyError(ValueError):
    """Raised when an operation violates HollowForge rights or approval guardrails."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True, slots=True)
class RunLayout:
    """Stable workspace-confined directory structure for a single HollowForge run."""

    run_id: str
    run_dir: Path
    request_path: Path
    manifest_path: Path
    inputs_dir: Path
    generated_dir: Path
    third_party_dir: Path
    redistributable_dir: Path
    logs_dir: Path

    @classmethod
    def create(cls, boundary: WorkspaceBoundary, run_id: str) -> RunLayout:
        if not run_id or "/" in run_id or "\\" in run_id or ".." in run_id:
            raise ContractValidationError(f"Unsafe run_id: '{run_id}'")
        boundary.init()
        run_dir = boundary.resolve_within(f"runs/{run_id}")
        inputs_dir = boundary.resolve_within(f"runs/{run_id}/inputs")
        generated_dir = boundary.resolve_within(f"runs/{run_id}/artifacts/generated")
        third_party_dir = boundary.resolve_within(f"runs/{run_id}/artifacts/third_party")
        redistributable_dir = boundary.resolve_within(f"runs/{run_id}/artifacts/redistributable")
        logs_dir = boundary.resolve_within(f"runs/{run_id}/logs")

        for d in (run_dir, inputs_dir, generated_dir, third_party_dir, redistributable_dir, logs_dir):
            d.mkdir(parents=True, exist_ok=True)

        return cls(
            run_id=run_id,
            run_dir=run_dir,
            request_path=boundary.resolve_within(f"runs/{run_id}/request.json"),
            manifest_path=boundary.resolve_within(f"runs/{run_id}/manifest.json"),
            inputs_dir=inputs_dir,
            generated_dir=generated_dir,
            third_party_dir=third_party_dir,
            redistributable_dir=redistributable_dir,
            logs_dir=logs_dir,
        )


@dataclass(frozen=True, slots=True)
class SourceRecord:
    """Provenance and rights record for a single input asset, reference, or checkpoint."""

    source_id: str
    origin_type: str
    relative_path: str
    sha256: str
    license: str
    rights_status: str
    approval_status: str
    notes: str = ""

    @classmethod
    def from_dict(cls, raw: Any, ctx: str = "SourceRecord") -> SourceRecord:
        if not isinstance(raw, dict):
            raise ContractValidationError(f"{ctx} must be an object")
        for key in ("source_id", "origin_type", "relative_path", "sha256", "license", "rights_status", "approval_status"):
            if not isinstance(raw.get(key), str) or not raw[key].strip():
                raise ContractValidationError(f"{ctx}.{key} must be a non-empty string")
        origin = raw["origin_type"]
        if origin not in ALLOWED_ORIGIN_TYPES:
            raise ContractValidationError(f"{ctx}.origin_type '{origin}' not in {sorted(ALLOWED_ORIGIN_TYPES)}")
        rights = raw["rights_status"]
        if rights not in ALLOWED_RIGHTS_STATUSES:
            raise ContractValidationError(f"{ctx}.rights_status '{rights}' not in {sorted(ALLOWED_RIGHTS_STATUSES)}")
        approval = raw["approval_status"]
        if approval not in ALLOWED_APPROVAL_STATUSES:
            raise ContractValidationError(f"{ctx}.approval_status '{approval}' not in {sorted(ALLOWED_APPROVAL_STATUSES)}")
        sha = raw["sha256"]
        if not SHA256_RE.match(sha):
            raise ContractValidationError(f"{ctx}.sha256 must be 64 lowercase hex characters")
        notes = raw.get("notes", "")
        if not isinstance(notes, str):
            raise ContractValidationError(f"{ctx}.notes must be a string")
        return cls(
            source_id=raw["source_id"],
            origin_type=origin,
            relative_path=validate_safe_relative_path(raw["relative_path"], f"{ctx}.relative_path"),
            sha256=sha,
            license=raw["license"],
            rights_status=rights,
            approval_status=approval,
            notes=notes,
        )


@dataclass(frozen=True, slots=True)
class ClassifiedArtifact:
    """Output artifact classified strictly as generated, third_party, or redistributable."""

    artifact_id: str
    tier: str
    relative_path: str
    sha256: str
    size_bytes: int
    rights_status: str
    approval_status: str

    @classmethod
    def from_dict(cls, raw: Any, idx: int = 0) -> ClassifiedArtifact:
        ctx = f"artifacts[{idx}]"
        if not isinstance(raw, dict):
            raise ContractValidationError(f"{ctx} must be an object")
        tier = raw.get("tier")
        if tier not in ALLOWED_ARTIFACT_TIERS:
            raise ContractValidationError(f"{ctx}.tier '{tier}' not in {sorted(ALLOWED_ARTIFACT_TIERS)}")
        rights = raw.get("rights_status")
        if rights not in ALLOWED_RIGHTS_STATUSES:
            raise ContractValidationError(f"{ctx}.rights_status '{rights}' invalid")
        approval = raw.get("approval_status")
        if approval not in ALLOWED_APPROVAL_STATUSES:
            raise ContractValidationError(f"{ctx}.approval_status '{approval}' invalid")
        sha = raw.get("sha256", "")
        if not isinstance(sha, str) or not SHA256_RE.match(sha):
            raise ContractValidationError(f"{ctx}.sha256 must be 64 lowercase hex characters")
        size = raw.get("size_bytes")
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ContractValidationError(f"{ctx}.size_bytes must be a non-negative integer")
        art_id = raw.get("artifact_id")
        if not isinstance(art_id, str) or not art_id.strip():
            raise ContractValidationError(f"{ctx}.artifact_id must be a non-empty string")
        return cls(
            artifact_id=art_id,
            tier=tier,
            relative_path=validate_safe_relative_path(raw.get("relative_path"), f"{ctx}.relative_path"),
            sha256=sha,
            size_bytes=size,
            rights_status=rights,
            approval_status=approval,
        )


@dataclass(frozen=True, slots=True)
class RightsDecision:
    """Evaluated fail-closed redistribution and training eligibility for a run."""

    redistribution_allowed: bool
    training_allowed: bool
    hold_reasons: tuple[str, ...]


def evaluate_rights(
    inputs: tuple[SourceRecord, ...],
    artifacts: tuple[ClassifiedArtifact, ...] = (),
) -> RightsDecision:
    """Fail-closed policy: unknown, restricted, or unapproved items are held."""
    reasons: list[str] = []
    redist_ok = True
    train_ok = True

    if not inputs:
        redist_ok = False
        train_ok = False
        reasons.append("No input source records declared; provenance is incomplete.")

    for src in inputs:
        if src.rights_status not in REDISTRIBUTABLE_RIGHTS:
            redist_ok = False
            reasons.append(
                f"Input '{src.source_id}' held from redistribution: rights_status='{src.rights_status}'."
            )
        if src.rights_status not in TRAINABLE_RIGHTS:
            train_ok = False
            reasons.append(
                f"Input '{src.source_id}' held from training: rights_status='{src.rights_status}'."
            )
        if src.approval_status != "approved":
            redist_ok = False
            train_ok = False
            reasons.append(
                f"Input '{src.source_id}' held: approval_status='{src.approval_status}' (must be 'approved')."
            )

    for art in artifacts:
        if art.tier == "redistributable" and (
            art.rights_status not in REDISTRIBUTABLE_RIGHTS or art.approval_status != "approved"
        ):
            redist_ok = False
            reasons.append(
                f"Redistributable artifact '{art.artifact_id}' lacks cleared rights/approval "
                f"(rights='{art.rights_status}', approval='{art.approval_status}')."
            )
        if art.tier == "third_party" and art.rights_status not in REDISTRIBUTABLE_RIGHTS:
            redist_ok = False
            reasons.append(
                f"Third-party artifact '{art.artifact_id}' held from redistribution (rights='{art.rights_status}')."
            )

    return RightsDecision(
        redistribution_allowed=redist_ok,
        training_allowed=train_ok,
        hold_reasons=tuple(reasons),
    )


@dataclass(frozen=True, slots=True)
class RunManifest:
    """Complete attributable provenance and rights manifest for a HollowForge run."""

    schema_version: str
    run_id: str
    asset_id: str
    profile: str
    engine: str
    created_at: str
    tool_versions: dict[str, str]
    model_versions: dict[str, str]
    workflow_id: str
    workflow_sha256: str
    request_relpath: str
    request_sha256: str
    inputs: tuple[SourceRecord, ...]
    artifacts: tuple[ClassifiedArtifact, ...]
    redistribution_allowed: bool
    training_allowed: bool
    hold_reasons: tuple[str, ...]

    @classmethod
    def from_dict(cls, raw: Any) -> RunManifest:
        if not isinstance(raw, dict):
            raise ContractValidationError("RunManifest must be an object")
        sv = validate_schema_version(raw.get("schema_version"), "RunManifest")
        for key in ("run_id", "asset_id", "profile", "engine", "created_at", "workflow_id"):
            if not isinstance(raw.get(key), str) or not raw[key].strip():
                raise ContractValidationError(f"RunManifest.{key} must be a non-empty string")
        for hash_key in ("workflow_sha256", "request_sha256"):
            hv = raw.get(hash_key, "")
            if not isinstance(hv, str) or not SHA256_RE.match(hv):
                raise ContractValidationError(f"RunManifest.{hash_key} must be 64 lowercase hex characters")
        req_rel = validate_safe_relative_path(raw.get("request_relpath"), "RunManifest.request_relpath")

        raw_inputs = raw.get("inputs", [])
        if not isinstance(raw_inputs, list):
            raise ContractValidationError("RunManifest.inputs must be a list")
        inputs = tuple(SourceRecord.from_dict(s, f"inputs[{i}]") for i, s in enumerate(raw_inputs))

        raw_arts = raw.get("artifacts", [])
        if not isinstance(raw_arts, list):
            raise ContractValidationError("RunManifest.artifacts must be a list")
        artifacts = tuple(ClassifiedArtifact.from_dict(a, i) for i, a in enumerate(raw_arts))

        decision = evaluate_rights(inputs, artifacts)
        return cls(
            schema_version=sv,
            run_id=raw["run_id"],
            asset_id=raw["asset_id"],
            profile=raw["profile"],
            engine=raw["engine"],
            created_at=raw["created_at"],
            tool_versions=dict(raw.get("tool_versions", {})),
            model_versions=dict(raw.get("model_versions", {})),
            workflow_id=raw["workflow_id"],
            workflow_sha256=raw["workflow_sha256"],
            request_relpath=req_rel,
            request_sha256=raw["request_sha256"],
            inputs=inputs,
            artifacts=artifacts,
            redistribution_allowed=decision.redistribution_allowed,
            training_allowed=decision.training_allowed,
            hold_reasons=decision.hold_reasons,
        )

    def to_dict(self) -> dict[str, Any]:
        return _tuples_to_lists(asdict(self))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2) + "\n"

    @classmethod
    def from_json(cls, payload: str) -> RunManifest:
        return cls.from_dict(json.loads(payload))


def assert_eligible_for_redistribution(manifest: RunManifest) -> None:
    if not manifest.redistribution_allowed:
        raise RightsPolicyError(
            f"Run '{manifest.run_id}' is held from redistribution: {'; '.join(manifest.hold_reasons)}"
        )


def assert_eligible_for_training(manifest: RunManifest) -> None:
    if not manifest.training_allowed:
        raise RightsPolicyError(
            f"Run '{manifest.run_id}' is held from training: {'; '.join(manifest.hold_reasons)}"
        )


def create_run_manifest(
    boundary: WorkspaceBoundary,
    request: AssetRequest,
    *,
    run_id: str | None = None,
    workflow_id: str = "scaffold-v0.1",
    workflow_sha256: str | None = None,
    inputs: tuple[SourceRecord, ...] | None = None,
    artifacts: tuple[ClassifiedArtifact, ...] = (),
    model_versions: dict[str, str] | None = None,
) -> tuple[RunLayout, RunManifest]:
    """Initialize a local run directory, freeze request.json, and write manifest.json."""
    now = datetime.now(UTC)
    resolved_run_id = run_id or f"run_{now.strftime('%Y%m%dT%H%M%SZ')}_{request.identity.asset_id}"
    layout = RunLayout.create(boundary, resolved_run_id)

    req_json = request.to_json()
    layout.request_path.write_text(req_json, encoding="utf-8", newline="\n")
    req_sha = sha256_file(layout.request_path)
    wf_sha = workflow_sha256 or sha256_bytes(f"{workflow_id}:{SCHEMA_VERSION}".encode())

    if inputs is None:
        inputs = (
            SourceRecord(
                source_id=f"brief-{request.identity.asset_id}",
                origin_type="project_original",
                relative_path=f"runs/{resolved_run_id}/request.json",
                sha256=req_sha,
                license="Project-Owned (NoobletsGaming)",
                rights_status="cleared_owned",
                approval_status="approved",
                notes="Structured creative brief authored for Strawberry Hollow.",
            ),
        )

    models = dict(model_versions or {})
    if request.brief.style_lora_release and "style_lora" not in models:
        models["style_lora"] = request.brief.style_lora_release

    decision = evaluate_rights(inputs, artifacts)
    manifest = RunManifest(
        schema_version=SCHEMA_VERSION,
        run_id=resolved_run_id,
        asset_id=request.identity.asset_id,
        profile=request.profile,
        engine=request.output.target_engine,
        created_at=now.isoformat(),
        tool_versions={"hollow_forge": __version__},
        model_versions=models,
        workflow_id=workflow_id,
        workflow_sha256=wf_sha,
        request_relpath=f"runs/{resolved_run_id}/request.json",
        request_sha256=req_sha,
        inputs=inputs,
        artifacts=artifacts,
        redistribution_allowed=decision.redistribution_allowed,
        training_allowed=decision.training_allowed,
        hold_reasons=decision.hold_reasons,
    )
    layout.manifest_path.write_text(manifest.to_json(), encoding="utf-8", newline="\n")
    return layout, manifest


def trace_lineage(manifest: RunManifest) -> dict[str, Any]:
    """Return a concise lineage and rights summary for inspection and demos."""
    return {
        "run_id": manifest.run_id,
        "asset_id": manifest.asset_id,
        "profile": manifest.profile,
        "engine": manifest.engine,
        "workflow_id": manifest.workflow_id,
        "workflow_sha256": manifest.workflow_sha256,
        "request_sha256": manifest.request_sha256,
        "inputs": [
            {
                "source_id": s.source_id,
                "origin_type": s.origin_type,
                "sha256": s.sha256,
                "rights_status": s.rights_status,
                "approval_status": s.approval_status,
            }
            for s in manifest.inputs
        ],
        "artifact_tiers": {
            tier: [a.relative_path for a in manifest.artifacts if a.tier == tier]
            for tier in ("generated", "third_party", "redistributable")
        },
        "redistribution_allowed": manifest.redistribution_allowed,
        "training_allowed": manifest.training_allowed,
        "hold_reasons": list(manifest.hold_reasons),
    }


def _tuples_to_lists(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _tuples_to_lists(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_tuples_to_lists(v) for v in obj]
    return obj
