from typing import TypeAlias

from ocelescope_backend.app.internal.artifacts.base import ArtifactBase, ArtifactKind
from ocelescope_backend.app.internal.artifacts.file import FileArtifact
from ocelescope_backend.app.internal.artifacts.ocel import (
    OcelArtifact,
    OcelArtifactView,
)
from ocelescope_backend.app.internal.artifacts.resource import ResourceArtifact

Artifact: TypeAlias = OcelArtifact | ResourceArtifact | FileArtifact

__all__ = [
    "Artifact",
    "ArtifactBase",
    "ArtifactKind",
    "FileArtifact",
    "OcelArtifact",
    "OcelArtifactView",
    "ResourceArtifact",
]
