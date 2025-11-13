"""
Registry for meme source adapters.
"""

from __future__ import annotations

from typing import Dict, List, Type

from .base import BaseMemeSource


class MemeSourceRegistry:
    """Simple registry so we can instantiate sources by id."""

    def __init__(self):
        self._registry: Dict[str, Type[BaseMemeSource]] = {}

    def register(self, source_id: str, cls: Type[BaseMemeSource]) -> None:
        if source_id in self._registry:
            raise ValueError(f"Source '{source_id}' already registered")
        self._registry[source_id] = cls

    def create(self, source_id: str, **kwargs) -> BaseMemeSource:
        if source_id not in self._registry:
            raise KeyError(f"Source '{source_id}' is not registered")
        cls = self._registry[source_id]
        return cls(source_id=source_id, **kwargs)

    def available_sources(self) -> List[str]:
        return sorted(self._registry.keys())
