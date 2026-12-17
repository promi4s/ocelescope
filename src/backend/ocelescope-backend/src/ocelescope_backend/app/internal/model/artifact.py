from __future__ import annotations

from pydantic import BaseModel

from ocelescope_backend.app.internal.artifacts import Artifact, ArtifactKind


class ArtifactFormat(BaseModel):
    suffix: str
    label: str


class ArtifactApi(BaseModel):
    id: str
    name: str
    created_at: str
    kind: ArtifactKind
    types: list[str]
    formats: list[ArtifactFormat]

    @classmethod
    def from_artifact(cls, artifact: Artifact) -> ArtifactApi:
        return cls(
            id=artifact.id,
            name=artifact.name,
            created_at=artifact.created_at,
            kind=artifact.kind,
            types=artifact.types,
            formats=[
                ArtifactFormat(suffix=suffix, label=label)
                for suffix, label in artifact.formats.items()
            ],
        )
