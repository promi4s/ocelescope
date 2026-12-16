from fastapi.routing import APIRouter

from ocelescope_backend.app.dependencies import ApiSession
from ocelescope_backend.app.internal.artifacts import OcelArtifact, ResourceArtifact
from ocelescope_backend.app.internal.exceptions import BadRequest, NotFound
from ocelescope_backend.app.internal.model.artifact import ArtifactApi
from ocelescope_backend.app.internal.registry import resource_registry
from ocelescope_backend.app.internal.session import Session
from ocelescope_backend.app.internal.tasks.system_tasks import (
    export_ocel,
    export_resource,
)

artifact_router = APIRouter(prefix="/artifacts", tags=["artifacts"])


def _get_artifact(session: Session, id: str) -> OcelArtifact | ResourceArtifact:
    artifact = session.get_artifact(id)
    if artifact.kind == "file":
        raise NotFound(f"Artifact with id {id} not found")
    return artifact


@artifact_router.get(path="", operation_id="getArtifacts")
def get_artifacts(session: ApiSession) -> list[ArtifactApi]:
    resource_types = resource_registry.resource_types()
    return [
        *map(ArtifactApi.from_artifact, session.list_artifacts("ocel")),
        *(
            ArtifactApi.from_artifact(artifact)
            for artifact in session.list_artifacts("resource")
            if artifact.schema_hash in resource_types
        ),
    ]


@artifact_router.post(path="/{artifact_id}/rename", operation_id="renameArtifact")
def rename_artifact(session: ApiSession, artifact_id: str, new_name: str):
    _get_artifact(session, artifact_id)
    session.rename_artifact(artifact_id, new_name)


@artifact_router.delete(path="/{artifact_id}", operation_id="deleteArtifact")
def delete_artifact(session: ApiSession, artifact_id: str):
    _get_artifact(session, artifact_id)
    session.delete_artifact(artifact_id)


@artifact_router.post(path="/{artifact_id}/download", operation_id="downloadArtifact")
def download_artifact(session: ApiSession, artifact_id: str, format: str) -> str:
    artifact = _get_artifact(session, artifact_id)
    if format not in artifact.formats:
        raise BadRequest(f"{artifact.name} cannot be downloaded as {format!r}.")

    file_name = artifact.name + format
    if artifact.kind == "ocel":
        return export_ocel.submit(
            session, ocel=artifact.task_input(), file_name=file_name
        )
    return export_resource.submit(
        session,
        resource=artifact.task_input(artifact.resource_class()),
        file_name=file_name,
        format=format,
    )
