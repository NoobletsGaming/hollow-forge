"""Headless Blender worker placeholder (implemented in M01-C / #7)."""

from __future__ import annotations

from hollow_forge.adapters import AdapterDescriptor

DESCRIPTOR = AdapterDescriptor(
    name="blender",
    kind="mesh-rigging-scene",
    implemented=False,
    tracking_issue=7,
    description="Headless Blender worker for pivots, rigging, animation, and scene ops; wired in #7.",
)


class BlenderAdapter:
    """Stub adapter for headless Blender jobs."""

    descriptor = DESCRIPTOR

    def is_available(self) -> bool:
        return False
