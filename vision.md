# HollowForge vision

![A chibi fairy traces a golden cottage with her wand beneath a pink flower lantern in the HollowForge Design Atelier](docs/assets/hollow-forge-hero.png)

Ask for a daisy beside the cottage in **Strawberry Hollow**. By the time it reaches the game, it can push up from a seed, unfurl its leaves, open in the morning, and offer a landing spot to a bee. Pick a petal and the flower can show what's been harvested. When the next garden needs a different daisy, the forge remembers the stem, leaves, and sockets that already work.

That's the studio we want to build. HollowForge will turn a creative brief into an asset that belongs in the scene and does what the game needs. Every approved asset will give the next brief more to build with.

## A local director with a plan you can inspect

The local LLM director will turn a brief into a structured request with art direction, scene context, scale, required behaviours, and delivery constraints. A deterministic workflow planner will resolve that request against the catalogue and a versioned capability registry. Given the same request, catalogue, registry, and policy, it should select the same route. The registry will describe supported inputs and outputs, asset classes, versions, memory budgets, benchmark results, and allowed fallbacks. The director will explain which route was selected and surface choices that need approval. Validated plans will run through registered tools with explicit inputs and outputs.

The planner will consider **reuse → adapt → assemble → extend → generate**, in that order. Place an approved asset if it fits. Adapt a palette or scale within its constraints. Assemble compatible parts at named sockets. Extend an existing family with a missing component or behaviour. Generate a new asset when the earlier routes cannot satisfy the brief. The plan will record why it moved past each applicable option.

The persistent, scene-aware catalogue will use SQLite and local text and image embeddings to find candidates, then check explicit compatibility data such as pivots, sockets, dimensions, licences, and motion profiles. It will track asset and part versions, scene instances and transforms, source identities, approvals, and dependencies. An approved placement or edit will produce a new scene version so a creator can compare it with the original.

## Keep the look as the world grows

Stable Diffusion workflows in ComfyUI will use pinned checkpoints and a curated, versioned Strawberry Hollow LoRA to carry the game's palette, silhouettes, and material language across asset families. IP-Adapter can guide appearance from approved references, while ControlNet can constrain structure or composition. Creators will review concepts before 3D handoff. Rights-cleared examples can be opted into the training set, and candidate LoRAs will be evaluated on a fixed reference set before promotion. Earlier approved versions will remain available for reproducible runs and rollback.

Modly will provide the local 3D handoff. TRELLIS.2 and Hunyuan3D will be benchmarked on shared references for reconstruction quality, material fidelity, runtime, and peak memory. PartCrafter will be evaluated where preserving separable pieces matters. The planner will select a backend against the brief and measured capabilities. Mesh and material QA will inspect scale, orientation, topology, triangle budgets, normals, UVs, and texture and PBR map integrity. Standardized previews will show whether the result fits Strawberry Hollow alongside assets already in the scene.

## Build for the motion the player will see

| Asset profile | Planned production path |
| --- | --- |
| Static | A stone border or doorframe bypasses rigging. It still gets alignment, pivot, mesh, materials, and collision checks where applicable. |
| Articulated | A cottage door gets a hinge pivot and travel limits. A hanging flower lantern gets an attachment point and a swing setup. Headless Blender prepares the part hierarchy and checks the motion. |
| Organic | A flower family shares stems, leaf sockets, heads, and petals. Headless Blender builds procedural rigs, assigns weights where needed, and prepares growth and blooming clips. |
| Creature | Route by body plan and motion needs. Benchmark UniRig and SkinTokens for skeletons and skin weights, and AnyTop for motion compatibility across skeleton topologies. Check deformation and retargeting on representative creatures before promoting a backend. |

A botanical brief should be able to ask for a seed, a sapling, a bloom, and a harvested state as one asset family. Growth stages can share components, while named sockets let leaves move independently, petals detach, and bees land at stable points. Blender will prepare pivots, rigs, bind poses, weights, and clips for offline inspection. Godot will handle the game rules, such as when growth advances, when an interaction can fire, and what a harvest yields.

## Give every asset a route into the game

Approved deliveries will pair a validated GLB with behaviour and provenance metadata. GLB carries the geometry, materials, node hierarchy, skeletons, and animation clips where applicable. Godot integration will pair those exports with the appropriate scenes and scripts, using stable identifiers for sockets, collisions, animation events, and interactions. A round-trip check will confirm the import, and representative in-game tests will check that the door swings from its hinge and the harvested petal disappears while its item enters the player's inventory.

Asset Inspector will show previews, parts, route choices, QA findings, and run history. Geometry, material, and rig checks will identify defects and allow targeted retries within a fixed budget. The creator will review exceptions and approve art direction and deliveries. Feedback and approvals will be recorded against the asset and workflow versions so they can guide future routing and dataset curation.

## Run locally and keep the evidence

The target workstation has **16 GB of VRAM**. A local resource manager will queue GPU-heavy work, reserve measured memory budgets, unload models between stages as needed, and checkpoint intermediate outputs so a failed step can resume. Workers will report peak memory, duration, retry outcomes, and failure causes. Inference and processing are intended to run offline once dependencies and model weights are installed.

Each run will record inputs and hashes, seeds, workflow versions, model and LoRA versions, backend choices, and approvals. Asset records will retain the lineage and licence terms for source art, models, training references, and reusable parts. Dataset eligibility and redistribution will depend on documented rights. The release audit will check those rights before assets or weights are packaged for sharing.

## What exists today and what comes next

The repository currently contains project documentation and contribution rules. The GitHub roadmap defines the work. The CLI, worker integrations, catalogue, rigging, inspection, and Godot behaviour workflows described here are planned. The first end-to-end asset checkpoint is an approved reference image that becomes a viewable GLB through the local pipeline. Later demos add reuse, a functioning daisy family, scene placement, and a Godot behaviour round trip.

Milestone demos will capture maintainer feedback and link follow-up issues. The [GitHub milestones](https://github.com/NoobletsGaming/hollow-forge/milestones) track delivery, and the [development project](https://github.com/orgs/NoobletsGaming/projects/1) tracks work for contributors with access.

| Milestone | Roadmap issues |
| --- | --- |
| M00 · Foundation and job contracts | [#1](https://github.com/NoobletsGaming/hollow-forge/issues/1), [#2](https://github.com/NoobletsGaming/hollow-forge/issues/2), [#3](https://github.com/NoobletsGaming/hollow-forge/issues/3), [#4](https://github.com/NoobletsGaming/hollow-forge/issues/4) |
| M01 · Local workers and GPU scheduling | [#5](https://github.com/NoobletsGaming/hollow-forge/issues/5), [#6](https://github.com/NoobletsGaming/hollow-forge/issues/6), [#7](https://github.com/NoobletsGaming/hollow-forge/issues/7), [#8](https://github.com/NoobletsGaming/hollow-forge/issues/8), [#9](https://github.com/NoobletsGaming/hollow-forge/issues/9) |
| M02 · Reference image to GLB | [#10](https://github.com/NoobletsGaming/hollow-forge/issues/10), [#11](https://github.com/NoobletsGaming/hollow-forge/issues/11), [#12](https://github.com/NoobletsGaming/hollow-forge/issues/12), [#13](https://github.com/NoobletsGaming/hollow-forge/issues/13) |
| M03 · Catalogue and reuse | [#14](https://github.com/NoobletsGaming/hollow-forge/issues/14), [#15](https://github.com/NoobletsGaming/hollow-forge/issues/15), [#16](https://github.com/NoobletsGaming/hollow-forge/issues/16), [#17](https://github.com/NoobletsGaming/hollow-forge/issues/17) |
| M04 · Art direction and concept approval | [#18](https://github.com/NoobletsGaming/hollow-forge/issues/18), [#19](https://github.com/NoobletsGaming/hollow-forge/issues/19), [#20](https://github.com/NoobletsGaming/hollow-forge/issues/20), [#21](https://github.com/NoobletsGaming/hollow-forge/issues/21) |
| M05 · Multipart reconstruction and botanical assembly | [#22](https://github.com/NoobletsGaming/hollow-forge/issues/22), [#23](https://github.com/NoobletsGaming/hollow-forge/issues/23), [#24](https://github.com/NoobletsGaming/hollow-forge/issues/24), [#25](https://github.com/NoobletsGaming/hollow-forge/issues/25) |
| M06 · Rigging, creature benchmarks and motion | [#26](https://github.com/NoobletsGaming/hollow-forge/issues/26), [#27](https://github.com/NoobletsGaming/hollow-forge/issues/27), [#28](https://github.com/NoobletsGaming/hollow-forge/issues/28), [#29](https://github.com/NoobletsGaming/hollow-forge/issues/29), [#55](https://github.com/NoobletsGaming/hollow-forge/issues/55), [#56](https://github.com/NoobletsGaming/hollow-forge/issues/56), [#57](https://github.com/NoobletsGaming/hollow-forge/issues/57), [#58](https://github.com/NoobletsGaming/hollow-forge/issues/58) |
| M07 · Local director and capability registry | [#30](https://github.com/NoobletsGaming/hollow-forge/issues/30), [#31](https://github.com/NoobletsGaming/hollow-forge/issues/31), [#32](https://github.com/NoobletsGaming/hollow-forge/issues/32), [#33](https://github.com/NoobletsGaming/hollow-forge/issues/33), [#59](https://github.com/NoobletsGaming/hollow-forge/issues/59), [#60](https://github.com/NoobletsGaming/hollow-forge/issues/60) |
| M08 · Quality checks and bounded retries | [#34](https://github.com/NoobletsGaming/hollow-forge/issues/34), [#35](https://github.com/NoobletsGaming/hollow-forge/issues/35), [#36](https://github.com/NoobletsGaming/hollow-forge/issues/36), [#37](https://github.com/NoobletsGaming/hollow-forge/issues/37), [#61](https://github.com/NoobletsGaming/hollow-forge/issues/61) |
| M09 · Scene-aware editing | [#38](https://github.com/NoobletsGaming/hollow-forge/issues/38), [#39](https://github.com/NoobletsGaming/hollow-forge/issues/39), [#40](https://github.com/NoobletsGaming/hollow-forge/issues/40), [#41](https://github.com/NoobletsGaming/hollow-forge/issues/41) |
| M10 · Curated LoRA training and promotion | [#42](https://github.com/NoobletsGaming/hollow-forge/issues/42), [#43](https://github.com/NoobletsGaming/hollow-forge/issues/43), [#44](https://github.com/NoobletsGaming/hollow-forge/issues/44), [#45](https://github.com/NoobletsGaming/hollow-forge/issues/45) |
| M11 · Asset Inspector and operator workflow | [#46](https://github.com/NoobletsGaming/hollow-forge/issues/46), [#47](https://github.com/NoobletsGaming/hollow-forge/issues/47), [#48](https://github.com/NoobletsGaming/hollow-forge/issues/48), [#49](https://github.com/NoobletsGaming/hollow-forge/issues/49) |
| M12 · Godot integration and production readiness | [#50](https://github.com/NoobletsGaming/hollow-forge/issues/50), [#51](https://github.com/NoobletsGaming/hollow-forge/issues/51), [#52](https://github.com/NoobletsGaming/hollow-forge/issues/52), [#53](https://github.com/NoobletsGaming/hollow-forge/issues/53) |

The [original project README](https://github.com/NoobletsGaming/hollow-forge/issues/54) is the completed documentation checkpoint. Read the [README](README.md) for the project overview and [AGENTS.md](AGENTS.md) for the issue workflow.
