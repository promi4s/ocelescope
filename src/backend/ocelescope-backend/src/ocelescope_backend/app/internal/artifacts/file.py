from typing import Literal

from ocelescope_backend.app.internal.artifacts.base import Artifact


class FileArtifact(Artifact):
    kind: Literal["file"] = "file"
