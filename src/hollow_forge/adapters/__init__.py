"""Tool adapter protocol and static registry for HollowForge workers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class AdapterDescriptor:
    """Declarative metadata for a local execution adapter."""

    name: str
    kind: str
    implemented: bool
    tracking_issue: int
    description: str


class ToolAdapter(Protocol):
    """Protocol implemented by local worker adapters (Modly, ComfyUI, Blender)."""

    descriptor: AdapterDescriptor

    def is_available(self) -> bool:
        """Return True when the underlying local tool is configured and reachable."""


def list_registered_adapters() -> tuple[AdapterDescriptor, ...]:
    """Return descriptors for all built-in adapter placeholders."""
    from hollow_forge.adapters.blender import DESCRIPTOR as BLENDER
    from hollow_forge.adapters.comfyui import DESCRIPTOR as COMFYUI
    from hollow_forge.adapters.modly import DESCRIPTOR as MODLY

    return (MODLY, COMFYUI, BLENDER)
