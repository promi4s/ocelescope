from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from ocelescope_backend.app.internal.model.ocel import SessionOCEL
    from ocelescope_backend.app.internal.model.resource import ResourceStore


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


class ArtifactFormat(BaseModel):
    suffix: str
    label: str


class ArtifactApi(BaseModel):
    id: str
    name: str
    created_at: str
    kind: Literal["ocel", "resource"]
    types: list[str]
    formats: list[ArtifactFormat]

    @classmethod
    def from_artifact(cls, artifact: SessionOCEL | ResourceStore) -> ArtifactApi:
        return cls(
            id=artifact.id,
            name=artifact.name,
            created_at=artifact.created_at,
            kind=artifact.kind,
            types=artifact.types,
            formats=artifact.formats,
        )
