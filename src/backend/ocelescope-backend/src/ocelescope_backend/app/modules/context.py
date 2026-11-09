from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ocelescope_backend.app.internal.registry.base import Registry


class ModuleRegistry:
    """Loads and unloads the classes a single module provides, e.g. resources and logs.

    Each class goes to the registry whose ``entry_type`` it subclasses. Classes are
    registered under the module's source id, or under a namespace of it
    (``<source_id>:<namespace>``) so a module can manage independent groups, e.g.
    one per plugin.
    """

    def __init__(self, source_id: str, *, registries: Sequence[Registry]) -> None:
        self._source_id = source_id
        self._registries = registries

    def get_source_id(self, namespace: str | None = None) -> str:
        return f"{self._source_id}:{namespace}" if namespace else self._source_id

    def _registry_for(self, entry: type) -> Registry:
        matches = [registry for registry in self._registries if registry.accepts(entry)]
        if len(matches) != 1:
            kinds = ", ".join(registry.kind for registry in matches) or "none"
            raise TypeError(
                f"{entry.__name__} must belong to exactly one registry (matches: {kinds})"
            )
        return matches[0]

    def load(
        self, namespace: str | None = None, *, entries: Sequence[type] = ()
    ) -> None:
        source_id = self.get_source_id(namespace)
        # Resolve all first, so a class no registry takes loads nothing.
        targets = [(self._registry_for(entry), entry) for entry in entries]
        for registry, entry in targets:
            registry.register(source_id, entry)

    def unload(self, namespace: str | None = None) -> None:
        source_id = self.get_source_id(namespace)
        for registry in self._registries:
            registry.unload_module(source_id)


@dataclass(frozen=True)
class ModuleContext:
    """Everything the host provides to a module.

    New fields must have a default so existing modules keep working.
    """

    logger: logging.Logger
    registry: ModuleRegistry
    source_id: str
    mount_path: str
