from typing import Literal

from ocelescope_backend.app.internal.artifacts.base import Artifact


class ResourceArtifact(Artifact):
    """A resource dumped into its own file at ``path``, e.g. by a session."""

    kind: Literal["resource"] = "resource"
    schema_hash: str
