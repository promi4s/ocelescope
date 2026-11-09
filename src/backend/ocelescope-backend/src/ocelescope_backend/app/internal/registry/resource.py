from typing import ClassVar

from ocelescope import DirectlyFollowsGraph, OCELMapping, PetriNet, ResourceBase
from ocelescope_backend.app.internal.registry.base import Registry


class ResourceRegistry(Registry[ResourceBase]):
    kind = "resource"
    entry_type = ResourceBase

    CORE_SOURCE_ID: ClassVar[str] = "core"
    CORE_RESOURCES: ClassVar[list[type[ResourceBase]]] = [
        DirectlyFollowsGraph,
        OCELMapping,
        PetriNet,
    ]

    def __init__(self) -> None:
        super().__init__()

        for resource_class in self.CORE_RESOURCES:
            self.register(self.CORE_SOURCE_ID, resource_class)

    @classmethod
    def key(cls, entry: type[ResourceBase]) -> str:
        return entry.get_schema_hash()


resource_registry = ResourceRegistry()
