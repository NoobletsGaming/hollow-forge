"""Versioned asset request and job result contracts with strict validation."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any

from hollow_forge.schemas import SUPPORTED_SCHEMA_VERSIONS

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHA256_RE = re.compile(r"^[a-f0-9]{64}$")
DRIVE_RE = re.compile(r"^[A-Za-z]:")

ALLOWED_CATEGORIES: frozenset[str] = frozenset(
    {"flora", "architecture", "prop", "furniture", "terrain", "creature"}
)
ALLOWED_PROFILES: frozenset[str] = frozenset({"static", "articulated", "organic", "creature"})
ALLOWED_PIVOTS: frozenset[str] = frozenset({"bottom_center", "origin", "hinge_edge", "custom"})
ALLOWED_COLLISIONS: frozenset[str] = frozenset({"none", "box", "convex", "trimesh"})
ALLOWED_RIGGING_MODES: frozenset[str] = frozenset(
    {"none", "hinge_pivot", "procedural_botanical", "skeleton_auto"}
)
ALLOWED_RIGGING_BY_PROFILE: dict[str, frozenset[str]] = {
    "static": frozenset({"none"}),
    "articulated": frozenset({"hinge_pivot"}),
    "organic": frozenset({"procedural_botanical"}),
    "creature": frozenset({"skeleton_auto"}),
}
ALLOWED_OUTPUT_FORMATS: frozenset[str] = frozenset({"glb"})
ALLOWED_ENGINES: frozenset[str] = frozenset({"godot"})
ALLOWED_TEXTURE_SIZES: frozenset[int] = frozenset({512, 1024, 2048, 4096})

ALLOWED_STATUSES: frozenset[str] = frozenset(
    {"queued", "running", "succeeded", "failed", "needs_review", "cancelled"}
)
ALLOWED_ROUTES: frozenset[str] = frozenset({"reuse", "adapt", "assemble", "extend", "generate"})
ALLOWED_ERROR_CODES: frozenset[str] = frozenset(
    {
        "VALIDATION_ERROR",
        "UNSUPPORTED_SCHEMA_VERSION",
        "INCOMPATIBLE_RIGGING",
        "UNSAFE_OUTPUT_PATH",
        "DEPENDENCY_MISSING",
        "WORKER_FAILED",
        "VRAM_EXCEEDED",
        "TIMEOUT",
        "QA_FAILED",
    }
)


class ContractError(ValueError):
    """Base error for HollowForge contract validation failures."""


class UnsupportedSchemaVersionError(ContractError):
    """Raised when a contract carries an unknown or unsupported schema_version."""


class IncompatibleRiggingError(ContractError):
    """Raised when rigging, animation, or movable-part settings conflict with asset profile."""


class UnsafeOutputPathError(ContractError):
    """Raised when an output or artifact path is absolute or escapes the workspace boundary."""


class ContractValidationError(ContractError):
    """Raised for structural, type, or enum contract validation failures."""


def _require_mapping(obj: Any, ctx: str) -> dict[str, Any]:
    if not isinstance(obj, dict):
        raise ContractValidationError(f"{ctx} must be an object")
    return obj


def _require_str(data: dict[str, Any], key: str, ctx: str) -> str:
    val = data.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ContractValidationError(f"{ctx}.{key} must be a non-empty string")
    return val


def _require_bool(data: dict[str, Any], key: str, ctx: str) -> bool:
    val = data.get(key)
    if not isinstance(val, bool):
        raise ContractValidationError(f"{ctx}.{key} must be a boolean")
    return val


def _require_positive_number(data: dict[str, Any], key: str, ctx: str) -> float:
    val = data.get(key)
    if isinstance(val, bool) or not isinstance(val, (int, float)) or val <= 0:
        raise ContractValidationError(f"{ctx}.{key} must be a positive number")
    return float(val)


def _require_str_list(data: dict[str, Any], key: str, ctx: str) -> tuple[str, ...]:
    val = data.get(key)
    if not isinstance(val, list) or not all(isinstance(x, str) and x.strip() for x in val):
        raise ContractValidationError(f"{ctx}.{key} must be a list of non-empty strings")
    return tuple(val)


def validate_schema_version(raw: Any, ctx: str = "contract") -> str:
    """Ensure schema_version is a supported semver string."""
    if not isinstance(raw, str) or not raw.strip():
        raise UnsupportedSchemaVersionError(f"{ctx}.schema_version must be a non-empty string")
    if raw not in SUPPORTED_SCHEMA_VERSIONS:
        supported = ", ".join(sorted(SUPPORTED_SCHEMA_VERSIONS))
        raise UnsupportedSchemaVersionError(
            f"Unsupported {ctx} schema_version '{raw}'. Supported: {supported}"
        )
    return raw


def validate_safe_relative_path(raw: Any, ctx: str = "relative_path") -> str:
    """Ensure a workspace-relative path cannot escape the local workspace boundary."""
    if not isinstance(raw, str) or not raw.strip():
        raise UnsafeOutputPathError(f"{ctx} must be a non-empty relative path string")
    if "\x00" in raw:
        raise UnsafeOutputPathError(f"{ctx} contains null byte")
    if raw.startswith(("/", "\\")) or DRIVE_RE.match(raw):
        raise UnsafeOutputPathError(f"{ctx} must be relative (got absolute path '{raw}')")

    parts = [p for p in re.split(r"[/\\]+", raw) if p != ""]
    if not parts:
        raise UnsafeOutputPathError(f"{ctx} resolves to an empty path")
    for seg in parts:
        if seg in (".", ".."):
            raise UnsafeOutputPathError(
                f"{ctx} contains disallowed traversal segment '{seg}' in '{raw}'"
            )
    return "/".join(parts)


@dataclass(frozen=True, slots=True)
class AssetIdentity:
    asset_id: str
    family_id: str
    display_name: str
    category: str
    tags: tuple[str, ...]

    @classmethod
    def from_dict(cls, raw: Any) -> AssetIdentity:
        d = _require_mapping(raw, "identity")
        asset_id = _require_str(d, "asset_id", "identity")
        family_id = _require_str(d, "family_id", "identity")
        if not SLUG_RE.match(asset_id):
            raise ContractValidationError(f"identity.asset_id must be kebab-case: '{asset_id}'")
        if not SLUG_RE.match(family_id):
            raise ContractValidationError(f"identity.family_id must be kebab-case: '{family_id}'")
        category = _require_str(d, "category", "identity")
        if category not in ALLOWED_CATEGORIES:
            raise ContractValidationError(f"identity.category '{category}' not in {sorted(ALLOWED_CATEGORIES)}")
        return cls(
            asset_id=asset_id,
            family_id=family_id,
            display_name=_require_str(d, "display_name", "identity"),
            category=category,
            tags=_require_str_list(d, "tags", "identity"),
        )


@dataclass(frozen=True, slots=True)
class AssetDimensions:
    width_m: float
    depth_m: float
    height_m: float
    unit: str
    pivot: str

    @classmethod
    def from_dict(cls, raw: Any) -> AssetDimensions:
        d = _require_mapping(raw, "dimensions")
        unit = _require_str(d, "unit", "dimensions")
        if unit != "meters":
            raise ContractValidationError(f"dimensions.unit must be 'meters', got '{unit}'")
        pivot = _require_str(d, "pivot", "dimensions")
        if pivot not in ALLOWED_PIVOTS:
            raise ContractValidationError(f"dimensions.pivot '{pivot}' not in {sorted(ALLOWED_PIVOTS)}")
        return cls(
            width_m=_require_positive_number(d, "width_m", "dimensions"),
            depth_m=_require_positive_number(d, "depth_m", "dimensions"),
            height_m=_require_positive_number(d, "height_m", "dimensions"),
            unit=unit,
            pivot=pivot,
        )


@dataclass(frozen=True, slots=True)
class AssetBehaviour:
    rigging_mode: str
    movable_parts: tuple[str, ...]
    animations: tuple[str, ...]
    sockets: tuple[str, ...]
    collision: str

    @classmethod
    def from_dict(cls, raw: Any) -> AssetBehaviour:
        d = _require_mapping(raw, "behaviour")
        rigging_mode = _require_str(d, "rigging_mode", "behaviour")
        if rigging_mode not in ALLOWED_RIGGING_MODES:
            raise IncompatibleRiggingError(
                f"behaviour.rigging_mode '{rigging_mode}' not in {sorted(ALLOWED_RIGGING_MODES)}"
            )
        collision = _require_str(d, "collision", "behaviour")
        if collision not in ALLOWED_COLLISIONS:
            raise ContractValidationError(f"behaviour.collision '{collision}' not in {sorted(ALLOWED_COLLISIONS)}")
        return cls(
            rigging_mode=rigging_mode,
            movable_parts=_require_str_list(d, "movable_parts", "behaviour"),
            animations=_require_str_list(d, "animations", "behaviour"),
            sockets=_require_str_list(d, "sockets", "behaviour"),
            collision=collision,
        )


@dataclass(frozen=True, slots=True)
class AssetPart:
    part_id: str
    role: str
    movable: bool
    detachable: bool
    parent_socket: str | None

    @classmethod
    def from_dict(cls, raw: Any, idx: int) -> AssetPart:
        ctx = f"parts[{idx}]"
        d = _require_mapping(raw, ctx)
        parent_socket = d.get("parent_socket")
        if parent_socket is not None and (not isinstance(parent_socket, str) or not parent_socket.strip()):
            raise ContractValidationError(f"{ctx}.parent_socket must be null or a non-empty string")
        return cls(
            part_id=_require_str(d, "part_id", ctx),
            role=_require_str(d, "role", ctx),
            movable=_require_bool(d, "movable", ctx),
            detachable=_require_bool(d, "detachable", ctx),
            parent_socket=parent_socket,
        )


@dataclass(frozen=True, slots=True)
class OutputSpec:
    format: str
    relative_path: str
    target_engine: str
    include_collision: bool
    include_rig: bool

    @classmethod
    def from_dict(cls, raw: Any) -> OutputSpec:
        d = _require_mapping(raw, "output")
        fmt = _require_str(d, "format", "output")
        if fmt not in ALLOWED_OUTPUT_FORMATS:
            raise ContractValidationError(f"output.format '{fmt}' not in {sorted(ALLOWED_OUTPUT_FORMATS)}")
        engine = _require_str(d, "target_engine", "output")
        if engine not in ALLOWED_ENGINES:
            raise ContractValidationError(f"output.target_engine '{engine}' not in {sorted(ALLOWED_ENGINES)}")
        rel_path = validate_safe_relative_path(d.get("relative_path"), "output.relative_path")
        return cls(
            format=fmt,
            relative_path=rel_path,
            target_engine=engine,
            include_collision=_require_bool(d, "include_collision", "output"),
            include_rig=_require_bool(d, "include_rig", "output"),
        )


@dataclass(frozen=True, slots=True)
class ResourceBudgets:
    max_triangles: int
    max_texture_size: int
    max_vram_gb: float
    max_runtime_seconds: int
    max_retries: int

    @classmethod
    def from_dict(cls, raw: Any) -> ResourceBudgets:
        d = _require_mapping(raw, "budgets")
        max_tris = d.get("max_triangles")
        if isinstance(max_tris, bool) or not isinstance(max_tris, int) or max_tris < 1:
            raise ContractValidationError("budgets.max_triangles must be a positive integer")
        tex = d.get("max_texture_size")
        if isinstance(tex, bool) or tex not in ALLOWED_TEXTURE_SIZES:
            raise ContractValidationError(f"budgets.max_texture_size must be in {sorted(ALLOWED_TEXTURE_SIZES)}")
        vram = _require_positive_number(d, "max_vram_gb", "budgets")
        if vram > 16.0:
            raise ContractValidationError(f"budgets.max_vram_gb ({vram}) exceeds 16.0 GB workstation cap")
        rt = d.get("max_runtime_seconds")
        if isinstance(rt, bool) or not isinstance(rt, int) or rt < 1:
            raise ContractValidationError("budgets.max_runtime_seconds must be a positive integer")
        retries = d.get("max_retries")
        if isinstance(retries, bool) or not isinstance(retries, int) or not (0 <= retries <= 5):
            raise ContractValidationError("budgets.max_retries must be an integer between 0 and 5")
        return cls(
            max_triangles=max_tris,
            max_texture_size=tex,
            max_vram_gb=vram,
            max_runtime_seconds=rt,
            max_retries=retries,
        )


@dataclass(frozen=True, slots=True)
class AssetBrief:
    prompt: str
    style_lora_release: str | None = None

    @classmethod
    def from_dict(cls, raw: Any) -> AssetBrief:
        d = _require_mapping(raw, "brief")
        lora = d.get("style_lora_release")
        if lora is not None and (not isinstance(lora, str) or not lora.strip()):
            raise ContractValidationError("brief.style_lora_release must be null or a non-empty string")
        return cls(prompt=_require_str(d, "prompt", "brief"), style_lora_release=lora)


@dataclass(frozen=True, slots=True)
class AssetRequest:
    schema_version: str
    identity: AssetIdentity
    profile: str
    dimensions: AssetDimensions
    behaviour: AssetBehaviour
    parts: tuple[AssetPart, ...]
    output: OutputSpec
    budgets: ResourceBudgets
    brief: AssetBrief

    @classmethod
    def from_dict(cls, raw: Any) -> AssetRequest:
        d = _require_mapping(raw, "AssetRequest")
        schema_version = validate_schema_version(d.get("schema_version"), "AssetRequest")
        profile = _require_str(d, "profile", "AssetRequest")
        if profile not in ALLOWED_PROFILES:
            raise ContractValidationError(f"profile '{profile}' not in {sorted(ALLOWED_PROFILES)}")

        identity = AssetIdentity.from_dict(d.get("identity"))
        dimensions = AssetDimensions.from_dict(d.get("dimensions"))
        behaviour = AssetBehaviour.from_dict(d.get("behaviour"))
        output = OutputSpec.from_dict(d.get("output"))
        budgets = ResourceBudgets.from_dict(d.get("budgets"))
        brief = AssetBrief.from_dict(d.get("brief"))

        raw_parts = d.get("parts")
        if not isinstance(raw_parts, list) or not raw_parts:
            raise ContractValidationError("AssetRequest.parts must be a non-empty list")
        parts = tuple(AssetPart.from_dict(item, i) for i, item in enumerate(raw_parts))
        part_ids = [p.part_id for p in parts]
        if len(part_ids) != len(set(part_ids)):
            raise ContractValidationError("AssetRequest.parts contains duplicate part_id values")

        # Profile <-> rigging semantic compatibility
        allowed_rigs = ALLOWED_RIGGING_BY_PROFILE[profile]
        if behaviour.rigging_mode not in allowed_rigs:
            raise IncompatibleRiggingError(
                f"Profile '{profile}' is incompatible with rigging_mode '{behaviour.rigging_mode}' "
                f"(allowed: {sorted(allowed_rigs)})"
            )
        if profile == "static":
            if behaviour.movable_parts or behaviour.animations or output.include_rig:
                raise IncompatibleRiggingError(
                    "Static profile cannot request movable_parts, animations, or output.include_rig=true"
                )
            if any(p.movable for p in parts):
                raise IncompatibleRiggingError("Static profile cannot contain parts with movable=true")
        elif output.include_rig and behaviour.rigging_mode == "none":
            raise IncompatibleRiggingError("output.include_rig=true requires rigging_mode != 'none'")

        return cls(
            schema_version=schema_version,
            identity=identity,
            profile=profile,
            dimensions=dimensions,
            behaviour=behaviour,
            parts=parts,
            output=output,
            budgets=budgets,
            brief=brief,
        )

    def to_dict(self) -> dict[str, Any]:
        return _tuples_to_lists(asdict(self))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2) + "\n"

    @classmethod
    def from_json(cls, payload: str) -> AssetRequest:
        return cls.from_dict(json.loads(payload))


@dataclass(frozen=True, slots=True)
class ArtifactRecord:
    kind: str
    relative_path: str
    sha256: str
    size_bytes: int
    mime_type: str

    @classmethod
    def from_dict(cls, raw: Any, idx: int) -> ArtifactRecord:
        ctx = f"artifacts[{idx}]"
        d = _require_mapping(raw, ctx)
        sha = _require_str(d, "sha256", ctx)
        if not SHA256_RE.match(sha):
            raise ContractValidationError(f"{ctx}.sha256 must be 64 lowercase hex characters")
        size = d.get("size_bytes")
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ContractValidationError(f"{ctx}.size_bytes must be a non-negative integer")
        return cls(
            kind=_require_str(d, "kind", ctx),
            relative_path=validate_safe_relative_path(d.get("relative_path"), f"{ctx}.relative_path"),
            sha256=sha,
            size_bytes=size,
            mime_type=_require_str(d, "mime_type", ctx),
        )


@dataclass(frozen=True, slots=True)
class RunProvenance:
    request_sha256: str
    schema_version: str
    tool_versions: dict[str, str]
    model_versions: dict[str, str]
    seed: int | None
    started_at: str
    finished_at: str | None
    duration_seconds: float | None
    peak_vram_gb: float | None

    @classmethod
    def from_dict(cls, raw: Any) -> RunProvenance:
        d = _require_mapping(raw, "provenance")
        req_sha = _require_str(d, "request_sha256", "provenance")
        if not SHA256_RE.match(req_sha):
            raise ContractValidationError("provenance.request_sha256 must be 64 lowercase hex chars")
        sv = validate_schema_version(d.get("schema_version"), "provenance")

        def _str_map(key: str) -> dict[str, str]:
            val = d.get(key)
            if not isinstance(val, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in val.items()
            ):
                raise ContractValidationError(f"provenance.{key} must be a dict[str, str]")
            return dict(val)

        seed = d.get("seed")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
            raise ContractValidationError("provenance.seed must be null or an integer")
        finished = d.get("finished_at")
        if finished is not None and (not isinstance(finished, str) or not finished.strip()):
            raise ContractValidationError("provenance.finished_at must be null or a non-empty string")

        def _opt_nonneg(key: str) -> float | None:
            v = d.get(key)
            if v is None:
                return None
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                raise ContractValidationError(f"provenance.{key} must be null or non-negative number")
            return float(v)

        return cls(
            request_sha256=req_sha,
            schema_version=sv,
            tool_versions=_str_map("tool_versions"),
            model_versions=_str_map("model_versions"),
            seed=seed,
            started_at=_require_str(d, "started_at", "provenance"),
            finished_at=finished,
            duration_seconds=_opt_nonneg("duration_seconds"),
            peak_vram_gb=_opt_nonneg("peak_vram_gb"),
        )


@dataclass(frozen=True, slots=True)
class TypedError:
    code: str
    message: str
    stage: str
    retryable: bool
    details: dict[str, Any]

    @classmethod
    def from_dict(cls, raw: Any) -> TypedError:
        d = _require_mapping(raw, "error")
        code = _require_str(d, "code", "error")
        if code not in ALLOWED_ERROR_CODES:
            raise ContractValidationError(f"error.code '{code}' not in {sorted(ALLOWED_ERROR_CODES)}")
        details = d.get("details")
        if not isinstance(details, dict):
            raise ContractValidationError("error.details must be an object")
        return cls(
            code=code,
            message=_require_str(d, "message", "error"),
            stage=_require_str(d, "stage", "error"),
            retryable=_require_bool(d, "retryable", "error"),
            details=dict(details),
        )


@dataclass(frozen=True, slots=True)
class JobResult:
    schema_version: str
    run_id: str
    asset_id: str
    status: str
    route: str
    profile: str
    artifacts: tuple[ArtifactRecord, ...]
    provenance: RunProvenance
    error: TypedError | None

    @classmethod
    def from_dict(cls, raw: Any) -> JobResult:
        d = _require_mapping(raw, "JobResult")
        sv = validate_schema_version(d.get("schema_version"), "JobResult")
        run_id = _require_str(d, "run_id", "JobResult")
        asset_id = _require_str(d, "asset_id", "JobResult")
        if not SLUG_RE.match(asset_id):
            raise ContractValidationError(f"JobResult.asset_id must be kebab-case: '{asset_id}'")
        status = _require_str(d, "status", "JobResult")
        if status not in ALLOWED_STATUSES:
            raise ContractValidationError(f"JobResult.status '{status}' not in {sorted(ALLOWED_STATUSES)}")
        route = _require_str(d, "route", "JobResult")
        if route not in ALLOWED_ROUTES:
            raise ContractValidationError(f"JobResult.route '{route}' not in {sorted(ALLOWED_ROUTES)}")
        profile = _require_str(d, "profile", "JobResult")
        if profile not in ALLOWED_PROFILES:
            raise ContractValidationError(f"JobResult.profile '{profile}' not in {sorted(ALLOWED_PROFILES)}")

        raw_artifacts = d.get("artifacts")
        if not isinstance(raw_artifacts, list):
            raise ContractValidationError("JobResult.artifacts must be a list")
        artifacts = tuple(ArtifactRecord.from_dict(a, i) for i, a in enumerate(raw_artifacts))
        provenance = RunProvenance.from_dict(d.get("provenance"))

        raw_error = d.get("error")
        err = None if raw_error is None else TypedError.from_dict(raw_error)
        if status == "failed" and err is None:
            raise ContractValidationError("JobResult with status='failed' must include a typed error")
        if status == "succeeded" and err is not None:
            raise ContractValidationError("JobResult with status='succeeded' must have error=null")

        return cls(
            schema_version=sv,
            run_id=run_id,
            asset_id=asset_id,
            status=status,
            route=route,
            profile=profile,
            artifacts=artifacts,
            provenance=provenance,
            error=err,
        )

    def to_dict(self) -> dict[str, Any]:
        return _tuples_to_lists(asdict(self))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2) + "\n"

    @classmethod
    def from_json(cls, payload: str) -> JobResult:
        return cls.from_dict(json.loads(payload))


def _tuples_to_lists(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _tuples_to_lists(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_tuples_to_lists(v) for v in obj]
    return obj
