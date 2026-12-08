# HollowForge Schemas

Versioned JSON Schema Draft 2020-12 contracts for HollowForge asset briefs and job execution results.

## Bundled Schemas (`0.1.0`)

| File | Contract | Purpose |
| :--- | :--- | :--- |
| `asset_request.schema.json` | `AssetRequest` | Machine-readable creative brief, dimensions, behaviour, parts, output spec, and 16 GB VRAM budgets |
| `job_result.schema.json` | `JobResult` | Run ID, route, status, workspace-relative artifacts, provenance metadata, and typed errors |

## Profile & Rigging Compatibility

Gameplay requirements drive construction routing and rigging validation:

| `profile` | Allowed `behaviour.rigging_mode` | Movable parts / animations / `output.include_rig` |
| :--- | :--- | :--- |
| `static` | `none` | Must be empty / `false` (static bypass; e.g. doorframe, stone border) |
| `articulated` | `hinge_pivot` | Permitted for hinged/swinging props (e.g. cottage door, hanging lantern) |
| `organic` | `procedural_botanical` | Permitted for botanical families with sockets & growth clips (e.g. garden daisy) |
| `creature` | `skeleton_auto` | Permitted for rigged woodland creatures |

Any mismatch raises `IncompatibleRiggingError`.

## Workspace Path Confinement

`output.relative_path` (in `AssetRequest`) and `artifacts[*].relative_path` (in `JobResult`) must be clean relative paths confined inside the local workspace boundary (`WorkspaceBoundary`). Absolute paths, drive letters, UNC paths, null bytes, or `..` traversal segments raise `UnsafeOutputPathError`.

## Schema Evolution Policy

Contracts use semantic versioning (`MAJOR.MINOR.PATCH`) via `schema_version`:

1. **Patch (`0.1.x`):** Documentation or non-breaking constraint clarifications only.
2. **Minor (`0.x.0`):** Backward-compatible additive optional fields with explicit defaults. Readers may support multiple minor versions simultaneously in `SUPPORTED_SCHEMA_VERSIONS`.
3. **Major (`x.0.0`):** Breaking renames, removals, or semantic changes; requires a migration helper or parallel parser.
4. **Unknown versions:** Parsers **must fail fast** with `UnsupportedSchemaVersionError` rather than silently ignoring unknown `schema_version` values.
