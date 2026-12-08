"""Command-line interface for HollowForge."""

from __future__ import annotations

import argparse
import json
import platform
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from hollow_forge import SCHEMA_VERSION, __version__
from hollow_forge.adapters import list_registered_adapters
from hollow_forge.contracts import AssetRequest, ContractError, JobResult
from hollow_forge.fixtures import load_fixture
from hollow_forge.schemas import load_schema, schemas_dir
from hollow_forge.workspace import (
    WorkspaceBoundary,
    WorkspaceBoundaryError,
    default_workspace_root,
)


def run_smoke_check(workspace_root: Path | None = None, keep_workspace: bool = True) -> dict:
    """Execute the CPU-only offline scaffold and contract verification checks."""
    probe = load_fixture("smoke_probe.json")
    if probe.get("requires_gpu") or probe.get("requires_weights"):
        raise AssertionError("Smoke probe fixture must stay CPU-only with zero weights")

    registered = {a.name: a for a in list_registered_adapters()}
    missing = [name for name in probe["expected_adapters"] if name not in registered]
    if missing:
        raise AssertionError(f"Missing registered adapter stubs: {missing}")

    s_dir = schemas_dir()
    if not s_dir.is_dir():
        raise FileNotFoundError(f"Missing schemas directory: {s_dir}")
    for schema_name in ("asset_request.schema.json", "job_result.schema.json"):
        load_schema(schema_name)

    for fixture_name in ("daisy_request.json", "doorframe_request.json"):
        AssetRequest.from_dict(load_fixture(fixture_name))

    root = workspace_root if workspace_root is not None else default_workspace_root()
    boundary = WorkspaceBoundary(root)
    boundary.init()

    probe_file = boundary.resolve_within("runs/smoke_check.json")
    probe_file.write_text(json.dumps({"probe": probe["fixture_id"]}, indent=2), encoding="utf-8")
    loaded = json.loads(probe_file.read_text(encoding="utf-8"))
    if loaded.get("probe") != probe["fixture_id"]:
        raise AssertionError("Workspace round-trip readback mismatch")
    probe_file.unlink()

    blocked = False
    try:
        boundary.resolve_within("../outside.txt")
    except WorkspaceBoundaryError:
        blocked = True
    if not blocked:
        raise AssertionError("WorkspaceBoundary failed to block path traversal")

    if not keep_workspace:
        marker = boundary.root / boundary.MARKER_NAME
        if marker.exists():
            marker.unlink()

    return {
        "version": __version__,
        "schema_version": SCHEMA_VERSION,
        "python": platform.python_version(),
        "adapters": list(registered.keys()),
        "workspace_root": str(boundary.root),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hollow-forge",
        description="HollowForge local-first 3D asset pipeline CLI",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    p_info = sub.add_parser("info", help="Show version, registered adapter stubs, and workspace path")
    p_info.add_argument("--json", action="store_true", help="Output environment summary as JSON")

    p_ws = sub.add_parser("workspace", help="Manage the local ignored workspace directory")
    ws_sub = p_ws.add_subparsers(dest="ws_command", required=True)
    p_ws_init = ws_sub.add_parser("init", help="Initialize workspace directories locally")
    p_ws_init.add_argument("--path", type=Path, default=None, help="Target workspace root (default: ./workspace)")

    p_val = sub.add_parser("validate", help="Validate an AssetRequest or JobResult JSON file")
    p_val.add_argument("path", type=Path, help="Path to JSON contract file")
    p_val.add_argument("--kind", choices=("request", "result"), default="request", help="Contract kind (default: request)")

    p_smoke = sub.add_parser("smoke", help="Run CPU-only offline scaffold verification checks")
    p_smoke.add_argument("--workspace", type=Path, default=None, help="Workspace path for local boundary check")
    p_smoke.add_argument("--no-keep-workspace", action="store_true", help="Do not retain marker after smoke check")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "info":
        adapters = [asdict(a) for a in list_registered_adapters()]
        payload = {
            "version": __version__,
            "schema_version": SCHEMA_VERSION,
            "python": platform.python_version(),
            "default_workspace": str(default_workspace_root()),
            "adapters": adapters,
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"hollow-forge {__version__} (schema {SCHEMA_VERSION}, Python {payload['python']})")
            print(f"Default workspace: {payload['default_workspace']}")
            print("Adapter stubs:")
            for a in adapters:
                print(f"  - {a['name']} [{a['kind']}] (#{a['tracking_issue']}, implemented={a['implemented']})")
        return 0

    if args.command == "workspace" and args.ws_command == "init":
        root = args.path if args.path is not None else default_workspace_root()
        created = WorkspaceBoundary(root).init()
        print(f"Initialized local workspace: {created}")
        return 0

    if args.command == "validate":
        if not args.path.exists():
            print(f"[FAIL] File not found: {args.path}", file=sys.stderr)
            return 1
        try:
            raw_text = args.path.read_text(encoding="utf-8")
            if args.kind == "request":
                req = AssetRequest.from_json(raw_text)
                print(
                    f"[OK] Valid AssetRequest ({req.schema_version}): "
                    f"{req.identity.asset_id} [profile={req.profile}, rigging={req.behaviour.rigging_mode}, "
                    f"out={req.output.relative_path}]"
                )
            else:
                res = JobResult.from_json(raw_text)
                print(
                    f"[OK] Valid JobResult ({res.schema_version}): "
                    f"{res.run_id} [{res.asset_id}, status={res.status}, route={res.route}, "
                    f"artifacts={len(res.artifacts)}]"
                )
            return 0
        except (ContractError, json.JSONDecodeError) as exc:
            print(f"[FAIL] {type(exc).__name__}: {exc}", file=sys.stderr)
            return 1

    if args.command == "smoke":
        summary = run_smoke_check(
            workspace_root=args.workspace,
            keep_workspace=not args.no_keep_workspace,
        )
        print("[OK] Fixture probe valid (CPU-only, zero weights)")
        print(f"[OK] Registered adapters: {', '.join(summary['adapters'])}")
        print(f"[OK] Schemas & example requests valid (version {summary['schema_version']})")
        print(f"[OK] Workspace boundary verified at {summary['workspace_root']}")
        print("\nHollowForge offline smoke test PASSED.")
        return 0

    parser.print_help()
    return 1
