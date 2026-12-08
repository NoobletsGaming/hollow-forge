# Workspace Provenance and License Policy

HollowForge keeps all run inputs, generated intermediates, third-party references, and final exports locally contained under the ignored `workspace/` directory and attributable through SHA-256 manifests.

---

## 1. Run Directory Layout

Every execution run receives a stable, isolated directory inside `WorkspaceBoundary`:

```text
workspace/
└── runs/
    └── <run_id>/
        ├── request.json                # Frozen copy of validated AssetRequest (SHA-256 recorded)
        ├── manifest.json               # RunManifest: engine, tools, models, inputs, rights & artifacts
        ├── inputs/                     # Local copies or staged references for this run
        ├── artifacts/
        │   ├── generated/              # Locally generated intermediates (PNGs, raw meshes)
        │   ├── third_party/            # Third-party references or model outputs under external terms
        │   └── redistributable/        # Rights-cleared, approved exports eligible for delivery
        └── logs/                       # Worker logs & peak VRAM measurements
```

All relative paths stored in `manifest.json` are validated with `validate_safe_relative_path()` and resolved through `WorkspaceBoundary.resolve_within()` so runs cannot write outside `workspace/`.

---

## 2. Artifact Separation Tiers

| Tier | Folder | Purpose | Eligible for Packaging / Sharing? |
| :--- | :--- | :--- | :--- |
| `generated` | `artifacts/generated/` | Intermediate concepts, raw 3D meshes, unreviewed renders | No — staging only |
| `third_party` | `artifacts/third_party/` | External reference assets or outputs tied to non-permissive terms (e.g., `non_commercial_only`) | Held unless explicitly cleared |
| `redistributable` | `artifacts/redistributable/` | Approved, rights-cleared GLB/metadata deliveries for Strawberry Hollow | Only when `redistribution_allowed == true` |

---

## 3. Handling Unknown or Restricted Source Terms (Fail-Closed Policy)

Every input recorded in `manifest.json` uses a `SourceRecord` (see [`source_record_template.json`](../src/hollow_forge/fixtures/source_record_template.json)):

- `origin_type`: `project_original` | `generated` | `third_party`
- `rights_status`: `cleared_owned` | `cleared_permissive` | `non_commercial_only` | `restricted` | `unknown`
- `approval_status`: `pending` | `approved` | `rejected` | `revoked`

**Hard Guardrails (`hollow_forge.provenance.evaluate_rights`):**

1. **Unknown terms are held by default:** Any input with `rights_status = "unknown"` (the default in `source_record_template.json`) sets **`redistribution_allowed = false`** and **`training_allowed = false`**, recording explicit `hold_reasons`.
2. **Unapproved or revoked inputs are held:** Any input whose `approval_status != "approved"` blocks both redistribution and LoRA dataset training.
3. **Non-commercial / restricted components stay isolated:** Optional non-commercial tools (such as `briaai/RMBG-1.4`) or CC BY-NC weights must be marked `non_commercial_only` or `restricted` and never promoted into `redistributable/` or commercial training sets without documented rights clearance.
4. **No personal paths or secrets in public records:** Manifests store only workspace-relative paths and SHA-256 digests, never machine-specific user paths or tokens.

---

## 4. Inspecting and Initializing Provenance Locally

```bash
# Initialize a local run directory and manifest for a validated request
uv run --offline hollow-forge provenance init src/hollow_forge/fixtures/daisy_request.json

# Inspect lineage hashes and rights eligibility on any manifest
uv run --offline hollow-forge provenance inspect src/hollow_forge/fixtures/example_run_manifest.json
```
