from __future__ import annotations

from pydantic import BaseModel

from ocelescope_backend.app.internal.artifacts import FileArtifact


class TaskFileApi(BaseModel):
    id: str
    name: str
    created_at: str

    @classmethod
    def from_store(cls, store: FileArtifact) -> TaskFileApi:
        return cls(id=store.id, name=store.name, created_at=store.created_at)
