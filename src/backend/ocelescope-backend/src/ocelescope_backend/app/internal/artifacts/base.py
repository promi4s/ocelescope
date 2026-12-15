from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class Artifact(BaseModel):
    """An OCEL, resource or file a session holds in the file at ``path``."""

    id: str
    kind: Literal["ocel", "resource", "file"] = Field(frozen=True)
    name: str
    created_at: str = Field(default_factory=lambda: datetime.now(tz=UTC).isoformat())
    path: Path
    source_id: str | None = None
    hidden: bool = False

    def delete(self) -> None:
        self.path.unlink(missing_ok=True)
