from dataclasses import dataclass, field
from typing import Literal

from ocelescope_backend.app.internal.artifacts.base import ArtifactBase


@dataclass(kw_only=True)
class FileArtifact(ArtifactBase):
    kind: Literal["file"] = field(default="file", init=False)

    @property
    def types(self) -> list[str]:
        return ["File"]

    @property
    def formats(self) -> dict[str, str]:
        return {}
