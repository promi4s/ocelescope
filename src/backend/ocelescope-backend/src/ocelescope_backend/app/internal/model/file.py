from __future__ import annotations

from pydantic import BaseModel

from ocelescope_backend.app.internal.artifacts import FileArtifact


class TaskFileApi(BaseModel):
    id: str
    name: str
    created_at: str

    @classmethod
    def from_artifact(cls, artifact: FileArtifact) -> TaskFileApi:
        return cls(id=artifact.id, name=artifact.name, created_at=artifact.created_at)
