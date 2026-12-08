"""ComfyUI 2D concept adapter placeholder (implemented in M01-B / #6).

Pinned Strawberry Hollow LoRA snapshots and API workflows are distributed in
NoobletsGaming/lora-adapter via releases/active.json.
"""

from __future__ import annotations

from hollow_forge.adapters import AdapterDescriptor

DESCRIPTOR = AdapterDescriptor(
    name="comfyui",
    kind="image-generation",
    implemented=False,
    tracking_issue=6,
    description="Local ComfyUI API worker consuming NoobletsGaming/lora-adapter snapshots; wired in #6.",
)


class ComfyUIAdapter:
    """Stub adapter for local ComfyUI workflows."""

    descriptor = DESCRIPTOR

    def is_available(self) -> bool:
        return False
