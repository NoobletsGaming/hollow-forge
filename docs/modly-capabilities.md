# Modly Capability Report (`M01-A` / `#5`)

Captured live against the installed local Modly FastAPI backend on the target 16 GB VRAM workstation (RTX 4070 Ti SUPER).

---

## 1. Pinned Surface & Adapter Choice

| Property | Measured Value |
| :--- | :--- |
| **Modly API Version** | `0.5.2` (`Modly API`, 61 OpenAPI routes) |
| **Chosen Interface** | Local FastAPI HTTP API (`http://127.0.0.1:8765`, stdlib `urllib` client) |
| **Extension Load Errors** | `{}` (zero errors on live startup) |

**Why HTTP FastAPI over GUI/MCP:** The local FastAPI backend exposes deterministic headless lifecycle control, multipart image submission (`POST /generate/from-image`), polling (`GET /generate/status/{job_id}`), explicit job cancellation (`POST /generate/cancel/{job_id}`), explicit VRAM release (`POST /model/unload-all`), mesh optimization ops (`POST /optimize/op/{op_name}`), and direct artifact retrieval (`GET /workspace/{path}`).

---

## 2. Discovered 3D Model Backends (`GET /model/all`)

| Model ID | Version | Repo | Est. VRAM | Downloaded Locally | Support & Gaps |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `trellis2/generate` | `1.0.9` | `Aero-Ex/Trellis2-GGUF` | ~6–10 GB | **Yes** | Ready for shape reconstruction; pair with `smooth` + `decimate` before texture bake |
| `trellis2/refine` | `1.0.9` | `Aero-Ex/Trellis2-GGUF` | ~8 GB | **Yes** | Ready for 1024/2048 PBR texture baking onto an optimized mesh |
| `hunyuan3d-2-1-shape/generate` | `1.7.1` | `tencent/Hunyuan3D-2.1` | ~10 GB shape / ~13 GB reduced-VRAM paint | **Yes** | Ready for M02-B benchmark; full-GPU texture pass (~20 GB) exceeds 16 GB so reduced-VRAM mode is required |
| `partcrafter/object` | `1.0.0` | `wgsxm/PartCrafter` | ~8 GB | **No** (extension installed, ~3.7 GB weights pending) | Outputs untextured multi-part composite + `part_XX.glb` sidecars; verify Tencent HunyuanDiT-derived license terms before redistribution |
| `partcrafter/scene` | `1.0.0` | `wgsxm/PartCrafter-Scene` | ~8 GB | **No** | Multi-object scene decomposition (not yet downloaded) |
| `partcrafter/rmbg` | `1.0.0` | `briaai/RMBG-1.4` | ~8 GB | **No** | **Hold:** `briaai/RMBG-1.4` is non-commercial; keep disabled for Strawberry Hollow commercial assets |

*(Note: `comfyui` is also installed as a Modly `type: "process"` extension for visual workflows; HollowForge talks to ComfyUI directly in `#6` `[M01-B]` to enforce strict 16 GB VRAM sequencing.)*

---

## 3. Discovered Mesh Optimization Ops (`GET /optimize/ops`)

All 14 built-in operations are available locally:
- **Repair:** `repair`, `repair_mesh`
- **Optimization:** `decimate`, `smooth`
- **Analysis:** `inspect_mesh`, `suggest_fixes`
- **Transform:** `recenter`, `drop_to_ground`, `auto_orient`, `normalize_scale`, `set_real_scale`
- **Presets:** `prepare_for_game`, `prepare_for_web`, `prepare_for_printing`

---

## 4. Reproducing Discovery

```bash
# Offline fixture replay (zero GPU / no running Modly required)
uv run --offline hollow-forge modly discover --fixture

# Live discovery against a running local Modly backend
uv run --offline hollow-forge modly discover --url http://127.0.0.1:8765
```
