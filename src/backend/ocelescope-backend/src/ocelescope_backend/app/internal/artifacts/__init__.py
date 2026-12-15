from typing import TypeAlias

from ocelescope_backend.app.internal.artifacts.base import ArtifactBase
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
    "FileArtifact",
    "OcelArtifact",
    "OcelArtifactView",
    "ResourceArtifact",
]
