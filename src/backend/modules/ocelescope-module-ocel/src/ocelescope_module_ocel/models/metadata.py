from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from ocelescope_backend.app.internal.artifacts import OcelArtifact


class OcelMetadata(BaseModel):
    id: str
    name: str
    created_at: str
    filter_applied: bool | None

    @classmethod
    def from_artifact(
        cls, artifact: "OcelArtifact", filter_applied: bool | None = None
    ):
        return cls(
            id=artifact.id,
            created_at=artifact.created_at,
            name=artifact.name,
            filter_applied=filter_applied,
        )
