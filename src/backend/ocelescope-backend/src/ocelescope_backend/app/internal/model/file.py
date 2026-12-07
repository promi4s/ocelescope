from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, Field


class FileStore(BaseModel):
    name: str
    path: Path
    source_id: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.now(tz=UTC).isoformat())


class TaskFileApi(BaseModel):
    id: str
    name: str
    created_at: str

    @classmethod
    def from_store(cls, id: str, store: FileStore) -> TaskFileApi:
        return cls(id=id, name=store.name, created_at=store.created_at)
