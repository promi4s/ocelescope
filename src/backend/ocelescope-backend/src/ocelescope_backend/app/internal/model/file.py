from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from ocelescope_backend.app.internal.model.artifact import Artifact


class FileStore(Artifact):
    kind: Literal["file"] = "file"


class TaskFileApi(BaseModel):
    id: str
    name: str
    created_at: str

    @classmethod
    def from_store(cls, store: FileStore) -> TaskFileApi:
        return cls(id=store.id, name=store.name, created_at=store.created_at)
