from __future__ import annotations

import json
import shutil
import tempfile
from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any, ClassVar, Literal, Self, overload
from uuid import uuid4

from typing_extensions import deprecated

from ocelescope import OCEL, ResourceBase
from ocelescope_backend.app.internal.artifacts import (
    Artifact,
    ArtifactKind,
    FileArtifact,
    OcelArtifact,
    ResourceArtifact,
)
from ocelescope_backend.app.internal.artifacts.resource import R
from ocelescope_backend.app.internal.exceptions import NotFound
from ocelescope_backend.app.internal.model.resource import ResourceApi
from ocelescope_backend.app.internal.model.state import StateStore
from ocelescope_backend.app.sse_manager import InvalidationRequest, Route, sse_manager

ROUTES: dict[ArtifactKind, Route] = {"ocel": "ocels", "resource": "resources"}


class Session:
    sessions: ClassVar[dict[str, Self]] = {}

    def __init__(
        self,
        id: str | None = None,
    ):
        self.id = id or str(uuid4())

        self.module_states = StateStore()

        self._artifacts: dict[str, Artifact] = {}
        self._dir = Path(tempfile.mkdtemp(prefix=f"ocelescope_{self.id}_"))

        self.response_cache: dict[str, Any] = {}
        self.update_state()

        Session.sessions[self.id] = self

    @staticmethod
    def get(session_id: str) -> Session | None:
        return Session.sessions.get(session_id, None)

    @staticmethod
    def info() -> str:
        return (
            "[\n  " + ",\n  ".join([str(s) for s in Session.sessions.values()]) + "\n]"
        )

    def update_state(self):
        self.state = str(uuid4())

    def close(self) -> None:
        """Forget the session and delete the files of its artifacts."""
        from ocelescope_backend.app.internal.tasks.runner import task_runner

        Session.sessions.pop(self.id, None)
        task_runner.cancel_session(self.id)
        for artifact in list(self._artifacts.values()):
            artifact.delete()
        shutil.rmtree(self._dir, ignore_errors=True)

    def get_artifact(self, id: str) -> Artifact:
        artifact = self._artifacts.get(id)
        if artifact is None:
            raise NotFound(f"Artifact with id {id} not found")
        return artifact

    @overload
    def list_artifacts(
        self,
        kind: Literal["ocel"],
        *,
        source_id: str | None = None,
        include_hidden: bool = False,
    ) -> list[OcelArtifact]: ...
    @overload
    def list_artifacts(
        self,
        kind: Literal["resource"],
        *,
        source_id: str | None = None,
        include_hidden: bool = False,
    ) -> list[ResourceArtifact]: ...
    @overload
    def list_artifacts(
        self,
        kind: Literal["file"],
        *,
        source_id: str | None = None,
        include_hidden: bool = False,
    ) -> list[FileArtifact]: ...
    @overload
    def list_artifacts(
        self,
        kind: None = None,
        *,
        source_id: str | None = None,
        include_hidden: bool = False,
    ) -> list[Artifact]: ...
    def list_artifacts(
        self,
        kind: ArtifactKind | None = None,
        *,
        source_id: str | None = None,
        include_hidden: bool = False,
    ) -> Sequence[Artifact]:
        return [
            artifact
            for artifact in list(self._artifacts.values())
            if (kind is None or artifact.kind == kind)
            and (include_hidden or not artifact.hidden)
            and (source_id is None or artifact.source_id == source_id)
        ]

    def rename_artifact(self, id: str, name: str) -> None:
        artifact = self.get_artifact(id)
        artifact.name = name
        self._invalidate_artifact(artifact)

    def delete_artifact(self, id: str) -> None:
        artifact = self._artifacts.pop(id, None)
        if artifact is None:
            return

        if artifact.kind == "ocel":
            self.module_states.drop_ocel(id)
        artifact.delete()
        self._invalidate_artifact(artifact)

    def add_ocel(
        self,
        ocel: OCEL | Path,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> str:
        """Add an OCEL, or the DuckDB file of one, to the session.

        A file is linked into the session, so it must not be written to afterwards.
        A ``hidden`` OCEL is left out of :meth:`list_artifacts` but can still be
        looked up by id.
        """
        id = str(uuid4())
        if isinstance(ocel, OCEL):
            path = self._dir / f"{id}.duckdb"
            self._write(path, ocel.to_duckdb)
        else:
            path = self._link(ocel, f"{id}.duckdb")

        return self._add(
            OcelArtifact(
                id=id,
                path=path,
                name=name,
                notify=self._invalidate,
                source_id=source_id,
                hidden=hidden,
            )
        )

    def get_ocel(self, id: str) -> OcelArtifact:
        artifact = self._artifacts.get(id)
        if artifact is None or artifact.kind != "ocel":
            raise NotFound(f"OCEL with id {id} not found")
        return artifact

    @deprecated("Use session.get_ocel(id).task_input(use_original) instead.")
    def ocel_input(self, ocel_id: str, use_original: bool = False) -> OCEL:
        return self.get_ocel(ocel_id).task_input(use_original)

    def add_resource(
        self,
        resource: ResourceBase | tuple[Path, str],
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> str:
        """Add a resource, or a file written by its ``dump`` with its schema hash.

        A file is linked into the session, so it must not be written to afterwards.
        A ``hidden`` resource is left out of :meth:`list_artifacts` but can still be
        looked up by id.
        """
        id = str(uuid4())
        if isinstance(resource, ResourceBase):
            path = self._dir / id
            self._write(path, resource.dump)
            schema_hash = resource.get_schema_hash()
        else:
            source, schema_hash = resource
            path = self._link(source, id)

        return self._add(
            ResourceArtifact(
                id=id,
                path=path,
                name=name,
                schema_hash=schema_hash,
                source_id=source_id,
                hidden=hidden,
            )
        )

    def get_resource(self, id: str) -> ResourceArtifact:
        artifact = self._artifacts.get(id)
        if artifact is None or artifact.kind != "resource":
            raise NotFound(f"Resource with id {id} not found")
        return artifact

    @deprecated("Use ResourceApi.from_artifacts(session.list_artifacts(...)) instead.")
    def list_resources(
        self, source_id: str | None = None, include_hidden: bool = False
    ) -> list[ResourceApi]:
        return ResourceApi.from_artifacts(
            self.list_artifacts(
                "resource", source_id=source_id, include_hidden=include_hidden
            )
        )

    @deprecated("Use session.get_resource(id).task_input(resource_class) instead.")
    def resource_input(self, id: str, resource_class: type[R]) -> R:
        return self.get_resource(id).task_input(resource_class)

    @deprecated("Use session.get_resource(id).load(resource_class) instead.")
    def load_resource(self, id: str, resource_class: type[R] | None = None) -> R:
        return self.get_resource(id).load(resource_class)

    @deprecated("Use session.get_resource(id).open(resource_class) instead.")
    def open_resource(
        self, id: str, resource_class: type[R] | None = None
    ) -> AbstractContextManager[R]:
        return self.get_resource(id).open(resource_class)

    def add_file(
        self,
        path: Path,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> str:
        id = str(uuid4())
        return self._add(
            FileArtifact(
                id=id,
                name=name,
                path=self._link(path, id),
                source_id=source_id,
                hidden=hidden,
            )
        )

    def get_file(self, id: str) -> FileArtifact:
        artifact = self._artifacts.get(id)
        if artifact is None or artifact.kind != "file":
            raise NotFound(f"File with id {id} not found")
        return artifact

    def _add(self, artifact: Artifact) -> str:
        self._artifacts[artifact.id] = artifact
        self._invalidate_artifact(artifact)
        return artifact.id

    def _write(self, path: Path, write: Callable[[Path], object]) -> None:
        try:
            write(path)
        except Exception:
            path.unlink(missing_ok=True)
            raise

    def _link(self, source: Path, name: str) -> Path:
        target = self._dir / name
        try:
            target.hardlink_to(source)
        except OSError:
            shutil.copyfile(source, target)
        return target

    def _invalidate(self, routes: list[Route]) -> None:
        sse_manager.send_safe(
            self.id, InvalidationRequest(routes=[*routes, "artifacts"])
        )

    def _invalidate_artifact(self, artifact: Artifact) -> None:
        if artifact.hidden:
            return
        route = ROUTES.get(artifact.kind)
        self._invalidate([route] if route else [])

    def __str__(self):
        d = {
            k: v
            for k, v in {
                "id": self.id,
            }.items()
            if v is not None
        }
        return json.dumps(d, indent=2)

    def __repr__(self):
        return str(self)
