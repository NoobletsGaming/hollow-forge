![A chibi fairy traces a golden cottage with her wand beneath a pink flower lantern in the HollowForge Design Atelier](docs/assets/hollow-forge-hero.png)

**[Read the HollowForge vision](vision.md)** for the full plan, from the first concept to assets that grow, move, and respond in Godot.

HollowForge is the planned local-first 3D asset pipeline for **Strawberry Hollow**. Its goal is to turn an asset brief into a game-ready asset that fits the game's art direction and behaves as intended. A local AI director will search the existing library and scene, explain what it can reuse, and coordinate the tools needed to fill the gaps.

An asset brief describes what the player should see and what the asset should do. A garden daisy might need independently moving leaves, a bloom animation, and a landing point for bees. A doorframe might need accurate scale, a useful pivot, and collision geometry. Those requirements guide how HollowForge selects, builds, and verifies each asset.

## Intended workflow

1. **Describe the asset or scene change.** Give the local director a brief in plain language. Include any constraints on scale, style, materials, interaction, and the target scene.
2. **Review the proposed work.** The director checks the scene and asset library in this order: **reuse → adapt → assemble → extend → generate**. It can place an existing daisy, adapt its palette, assemble a variant from shared parts, or create only the missing component. It explains why each action is needed.
3. **Build locally.** Approved concepts and references guide image and 3D workflows. When a job needs assembly, pivots, rigging, or animation, the plan can call headless Blender. GPU-heavy steps take turns on the target 16 GB VRAM workstation.
4. **Inspect and approve.** Asset Inspector is the intended review surface for previews, parts, behaviours, job history, and QA results. Checks cover geometry, materials, scale, and any required movement. Failed checks can trigger a targeted retry within a fixed budget or prompt human review.
5. **Export and reuse.** Export approved assets as GLB for Godot, with provenance and relevant rig or behaviour metadata. Catalog the approved asset and reusable parts for future briefs. Approved scene changes produce a new scene version so the original can be reopened.

For example, “Add flowers for bees to land on near the cottage” could lead to a plan that reuses daisies already in the garden, assembles a wider flower head from compatible parts, and previews the proposed placement before applying it to a new scene version.

## Planned local stack

| Part of the workflow | Planned tools |
| --- | --- |
| Briefs and planning | A local LLM that turns briefs into validated plans and runs approved operations through a controlled tool interface |
| Concepts and art direction | ComfyUI with SDXL, approved reference conditioning, and a versioned Strawberry Hollow LoRA trained on curated, rights-cleared images |
| 3D generation | Modly with TRELLIS.2 and Hunyuan3D as reconstruction candidates, plus PartCrafter for multipart assets |
| Asset library | SQLite for asset versions, approvals, provenance, and dependencies, with local text and image embeddings for search |
| Assembly and rigging | Headless Blender for jobs that need reusable components, pivots, rigging, animation, or scene edits |
| Review and delivery | Asset Inspector for reviewing assets and runs, and Godot for import and in-game verification |

The target is to run inference and asset processing offline after dependencies and model weights are installed. Runs will record the inputs, tool and model versions, and approvals needed to trace an asset and reproduce its workflow. Licensing and redistribution decisions are part of the asset record.

## Quickstart (clean checkout)

Install and verify the repository skeleton on **Python 3.12** with **[`uv`](https://docs.astral.sh/uv/)** — no model weights or GPU are required for the foundation checks:

```bash
git clone https://github.com/NoobletsGaming/hollow-forge.git
cd hollow-forge
uv sync

# Inspect CLI and package metadata
uv run hollow-forge --help
uv run hollow-forge --version
uv run hollow-forge info

# Run offline CPU-only smoke checks and tests
uv run --offline hollow-forge smoke
uv run --offline pytest
```

`hollow-forge smoke` initializes a local `./workspace` directory (`runs/`, `cache/`, `exports/`, `tmp/`). Local workspaces, generated artifacts, model weights, and secrets are ignored by [`.gitignore`](.gitignore) so they stay out of Git.

## Current status

HollowForge is in the foundation stage. The GitHub roadmap, contribution rules, and installable Python package/CLI skeleton are available now. Worker integrations, schemas, and Asset Inspector workflows are planned work. The first asset pipeline demo will take a reference image through local generation to a viewable GLB.

- **[Start with the repository scaffold](https://github.com/NoobletsGaming/hollow-forge/issues/1)** for the first implementation task.
- **[Track the first image-to-GLB demo](https://github.com/NoobletsGaming/hollow-forge/issues/13)** for the first asset pipeline checkpoint.
- **[Follow the milestones](https://github.com/NoobletsGaming/hollow-forge/milestones)** for demos and feedback checkpoints, or open the **[development roadmap](https://github.com/orgs/NoobletsGaming/projects/1)** if you have project access.
- **[Read AGENTS.md](AGENTS.md)** before contributing. Work from a GitHub issue and record progress and verification there.
