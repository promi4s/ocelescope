from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from ocelescope_backend.app.internal.artifacts import OcelArtifact, ResourceArtifact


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
    def from_artifact(cls, artifact: OcelArtifact | ResourceArtifact) -> ArtifactApi:
        return cls(
            id=artifact.id,
            name=artifact.name,
            created_at=artifact.created_at,
            kind=artifact.kind,
            types=[artifact.type_label],
            formats=[
                ArtifactFormat(suffix=suffix, label=label)
                for suffix, label in artifact.formats.items()
            ],
        )
