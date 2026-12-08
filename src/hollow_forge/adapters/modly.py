"""Modly 3D reconstruction adapter placeholder (implemented in M01-A / #5)."""

from __future__ import annotations

from hollow_forge.adapters import AdapterDescriptor

DESCRIPTOR = AdapterDescriptor(
    name="modly",
    kind="3d-reconstruction",
    implemented=False,
    tracking_issue=5,
    description="Local Modly worker (TRELLIS.2, Hunyuan3D, PartCrafter); wired in #5.",
)


class ModlyAdapter:
    """Stub adapter for local Modly workflows."""

    descriptor = DESCRIPTOR

    def is_available(self) -> bool:
        return False
