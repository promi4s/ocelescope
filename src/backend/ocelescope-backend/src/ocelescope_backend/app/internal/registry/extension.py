from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ocelescope_backend.app.ocel_extension import OCELExtension


class ExtensionRegistry:
    def __init__(self) -> None:
        self.extensions: defaultdict[str, dict[str, type[OCELExtension]]] = defaultdict(
            dict
        )

    def register_extension(self, source_id: str, extension: type[OCELExtension]):
        self.extensions[extension.name][source_id] = extension

    def unload_module(self, source_id: str):
        for name, entry in list(self.extensions.items()):
            entry.pop(source_id, None)

            if not entry:
                del self.extensions[name]

    def extension_types(self) -> dict[str, type[OCELExtension]]:
        return {
            name: next(iter(entry.values())) for name, entry in self.extensions.items()
        }


extension_registry = ExtensionRegistry()
