from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Literal, cast

from typing_extensions import TypeVar

from ocelescope import ResourceBase
from ocelescope_backend.app.internal.artifacts.base import ArtifactBase
from ocelescope_backend.app.internal.exceptions import BadRequest, NotFound
from ocelescope_backend.app.internal.registry import resource_registry
from ocelescope_backend.app.internal.registry.resource import ResourceNotRegistered
from ocelescope_backend.app.internal.tasks.inputs import ResourceInput

R = TypeVar("R", bound=ResourceBase, default=ResourceBase)


@dataclass(kw_only=True)
class ResourceArtifact(ArtifactBase):
    """A resource dumped into its own file at ``path``, e.g. by a session."""

    schema_hash: str
    kind: Literal["resource"] = field(default="resource", init=False)

    def resource_class(self, expected: type[R] | None = None) -> type[R]:
        if expected is None:
            try:
                return cast(
                    type[R], resource_registry.get_resource_class(self.schema_hash)
                )
            except ResourceNotRegistered as error:
                raise NotFound(
                    f"The type of resource {self.name} is not registered."
                ) from error
        if self.schema_hash != expected.get_schema_hash():
            raise BadRequest(f"Resource is not a {expected.__name__}.")
        return expected

    @property
    def types(self) -> list[str]:
        return [self.resource_class().get_label()]

    @property
    def formats(self) -> dict[str, str]:
        return {
            method.suffix: method.label
            for method in self.resource_class().export_methods().values()
        }

    def load(self, expected: type[R] | None = None) -> R:
        """An in-memory copy of the resource the caller may modify."""
        return self.resource_class(expected).load(
            self.path, resolve=resource_registry.get_resource_class
        )

    @contextmanager
    def open(self, expected: type[R] | None = None) -> Generator[R]:
        """A read-only view on the resource, valid for the block."""
        with self.resource_class(expected).open(
            self.path, resolve=resource_registry.get_resource_class
        ) as resource:
            yield resource

    def task_input(self, expected: type[R]) -> R:
        return cast(R, ResourceInput(self.path, self.resource_class(expected)))
