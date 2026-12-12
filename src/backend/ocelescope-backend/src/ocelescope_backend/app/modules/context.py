from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ocelescope import ResourceBase

if TYPE_CHECKING:
    from ocelescope_backend.app.internal.registry.extension import ExtensionRegistry
    from ocelescope_backend.app.internal.registry.resource import ResourceRegistry
    from ocelescope_backend.app.ocel_extension import OCELExtension


class ModuleRegistry:
    """Loads and unloads registrations on behalf of a single module.

    Resources and OCEL extensions are registered under the module's source id
    or under a namespace of it (``<source_id>:<namespace>``).
    """

    def __init__(
        self,
        resource_registry: ResourceRegistry,
        extension_registry: ExtensionRegistry,
        source_id: str,
    ) -> None:
        self._resource_registry = resource_registry
        self._extension_registry = extension_registry
        self._source_id = source_id

    def get_source_id(self, namespace: str | None = None) -> str:
        return f"{self._source_id}:{namespace}" if namespace else self._source_id

    def load(
        self,
        resources: Sequence[type[ResourceBase]],
        namespace: str | None = None,
        *,
        extensions: Sequence[type[OCELExtension]] = (),
    ) -> None:
        source_id = self.get_source_id(namespace)
        for resource in resources:
            self._resource_registry.register_resource(source_id, resource)
        for extension in extensions:
            self._extension_registry.register_extension(source_id, extension)

    def unload(self, namespace: str | None = None) -> None:
        source_id = self.get_source_id(namespace)
        self._resource_registry.unload_module(source_id)
        self._extension_registry.unload_module(source_id)


@dataclass(frozen=True)
class ModuleContext:
    """Everything the host provides to a module.

    New fields must have a default so existing modules keep working.
    """

    logger: logging.Logger
    registry: ModuleRegistry
    source_id: str
    mount_path: str
