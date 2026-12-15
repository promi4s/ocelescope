from __future__ import annotations

import json
import shutil
import tempfile
from collections.abc import Generator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import Any, ClassVar, Self, TypeVar, cast, overload
from uuid import uuid4

from ocelescope import OCEL, ResourceBase
from ocelescope_backend.app.internal.exceptions import BadRequest, NotFound
from ocelescope_backend.app.internal.model.artifact import Artifact
from ocelescope_backend.app.internal.model.file import FileStore
from ocelescope_backend.app.internal.model.ocel import SessionOCEL
from ocelescope_backend.app.internal.model.resource import ResourceStore
from ocelescope_backend.app.internal.model.state import StateStore
from ocelescope_backend.app.internal.registry import resource_registry
from ocelescope_backend.app.internal.tasks.inputs import OcelInput, ResourceInput
from ocelescope_backend.app.sse_manager import InvalidationRequest, Route, sse_manager

A = TypeVar("A", bound=Artifact)
R = TypeVar("R", bound=ResourceBase)

ROUTES: dict[str, Route] = {"ocel": "ocels", "resource": "resources"}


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

    def _add(self, artifact: Artifact) -> str:
        self._artifacts[artifact.id] = artifact
        if not artifact.hidden:
            self._invalidate_artifact(artifact)
        return artifact.id

    def _get(self, id: str, artifact_type: type[A], label: str) -> A:
        artifact = self._artifacts.get(id)
        if not isinstance(artifact, artifact_type):
            raise NotFound(f"{label} with id {id} not found")
        return artifact

    def get_artifact(self, id: str) -> Artifact:
        return self._get(id, Artifact, "Artifact")

    def list_artifacts(
        self,
        artifact_type: type[A],
        *,
        source_id: str | None = None,
        include_hidden: bool = False,
    ) -> list[A]:
        """The artifacts of ``artifact_type``; hidden ones only if ``include_hidden``."""
        return [
            artifact
            for artifact in list(self._artifacts.values())
            if isinstance(artifact, artifact_type)
            and (include_hidden or not artifact.hidden)
            and (source_id is None or artifact.source_id == source_id)
        ]

    def rename_artifact(self, id: str, name: str) -> None:
        artifact = self.get_artifact(id)
        artifact.name = name
        self._invalidate_artifact(artifact)

    def delete_artifact(self, id: str) -> None:
        """Delete an artifact and its file. An unknown ``id`` is ignored."""
        artifact = self._artifacts.pop(id, None)
        if artifact is None:
            return

        if isinstance(artifact, SessionOCEL):
            self.module_states.drop_ocel(id)
        artifact.delete()
        self._invalidate_artifact(artifact)

    def dump_ocel(self, ocel: OCEL) -> Path:
        """Persist an OCEL to its own DuckDB file without adding it to the session."""
        path = self._dir / f"{uuid4()}.duckdb"
        ocel.to_duckdb(path)
        return path

    def add_ocel(
        self,
        ocel: OCEL | Path,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> str:
        """Add an OCEL to the session.

        ``ocel`` is either an OCEL, which is dumped, or a DuckDB file written by
        :meth:`dump_ocel` (e.g. a plugin result), which is copied. A ``hidden`` OCEL
        is left out of :meth:`list_artifacts` but can still be looked up by id.
        """
        if isinstance(ocel, OCEL):
            path = self.dump_ocel(ocel)
        else:
            path = self._dir / f"{uuid4()}.duckdb"
            shutil.copyfile(ocel, path)

        return self._add(
            SessionOCEL(
                id=str(uuid4()),
                path=path,
                name=name,
                notify=self._invalidate,
                source_id=source_id,
                hidden=hidden,
            )
        )

    def register_ocel(
        self,
        id: str,
        path: Path,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> None:
        target = self._dir / f"{id}.duckdb"
        shutil.move(path, target)
        self._add(
            SessionOCEL(
                id=id,
                path=target,
                name=name,
                notify=self._invalidate,
                source_id=source_id,
                hidden=hidden,
            )
        )

    def ocel_input(self, ocel_id: str, use_original: bool = False) -> OCEL:
        handle = self.get_ocel(ocel_id)
        view = None if use_original else handle.active_view
        if view is None:
            placeholder = OcelInput(handle.path, "duckdb")
        else:
            placeholder = OcelInput(
                view.path, "duckdb" if view.materialized else "view"
            )
        return cast(OCEL, placeholder)

    def _invalidate(self, routes: list[Route]) -> None:
        sse_manager.send_safe(
            self.id, InvalidationRequest(routes=[*routes, "artifacts"])
        )

    def _invalidate_artifact(self, artifact: Artifact) -> None:
        if route := ROUTES.get(artifact.kind):
            self._invalidate([route])

    def get_ocel(self, ocel_id: str) -> SessionOCEL:
        return self._get(ocel_id, SessionOCEL, "OCEL")

    def dump_resource(
        self,
        resource: ResourceBase,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> ResourceStore:
        """Dump a resource into its own file without adding it to the session."""
        id = str(uuid4())
        path = self._dir / id
        try:
            resource.dump(path)
        except Exception:
            path.unlink(missing_ok=True)
            raise

        return ResourceStore(
            id=id,
            path=path,
            name=name,
            schema_hash=resource.get_schema_hash(),
            source_id=source_id,
            hidden=hidden,
        )

    def add_resource(
        self,
        resource: ResourceBase | ResourceStore,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> str:
        """Add a resource to the session.

        ``resource`` is either a resource, which is dumped, or a store written by
        :meth:`dump_resource` (e.g. a plugin result), whose file is copied. A
        ``hidden`` resource is left out of :meth:`list_artifacts` but can still be
        looked up by id.
        """
        if isinstance(resource, ResourceBase):
            store = self.dump_resource(resource, name, source_id, hidden)
        else:
            id = str(uuid4())
            path = self._dir / id
            shutil.copyfile(resource.path, path)
            store = ResourceStore(
                id=id,
                path=path,
                name=name,
                schema_hash=resource.schema_hash,
                source_id=source_id or resource.source_id,
                hidden=hidden,
            )

        return self._add(store)

    def register_resource(
        self,
        id: str,
        path: Path,
        name: str,
        schema_hash: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> None:
        target = self._dir / id
        shutil.move(path, target)
        self._add(
            ResourceStore(
                id=id,
                path=target,
                name=name,
                schema_hash=schema_hash,
                source_id=source_id,
                hidden=hidden,
            )
        )

    def resource_input(self, id: str, resource_class: type[R]) -> R:
        store = self.get_resource(id)
        self._resource_class(store, resource_class)
        return cast(R, ResourceInput(store.path, resource_class))

    def get_resource(self, id: str) -> ResourceStore:
        return self._get(id, ResourceStore, "Resource")

    def _resource_class(
        self, store: ResourceStore, resource_class: type[R] | None
    ) -> type[R | ResourceBase]:
        if resource_class is None:
            return resource_registry.get_resource_class(store.schema_hash)
        if store.schema_hash != resource_class.get_schema_hash():
            raise BadRequest(f"Resource is not a {resource_class.__name__}.")
        return resource_class

    @overload
    def load_resource(self, id: str) -> ResourceBase: ...
    @overload
    def load_resource(self, id: str, resource_class: type[R]) -> R: ...
    def load_resource(
        self, id: str, resource_class: type[R] | None = None
    ) -> R | ResourceBase:
        """An in-memory copy of the stored resource the caller may modify.

        ``resource_class`` defaults to the class registered for its schema hash.

        Raises:
            NotFound: If there is no resource with ``id``.
            BadRequest: If the resource is not a ``resource_class``.
        """
        store = self.get_resource(id)
        return self._resource_class(store, resource_class).load(
            store.path, resolve=resource_registry.get_resource_class
        )

    @overload
    def open_resource(self, id: str) -> AbstractContextManager[ResourceBase]: ...
    @overload
    def open_resource(
        self, id: str, resource_class: type[R]
    ) -> AbstractContextManager[R]: ...
    def open_resource(
        self, id: str, resource_class: type[R] | None = None
    ) -> AbstractContextManager[R | ResourceBase]:
        """A read-only view on the stored resource, valid for the block.

        Raises:
            NotFound: If there is no resource with ``id``.
            BadRequest: If the resource is not a ``resource_class``.
        """
        return self.open_store(self.get_resource(id), resource_class)

    @contextmanager
    def open_store(
        self, store: ResourceStore, resource_class: type[R] | None = None
    ) -> Generator[R | ResourceBase]:
        """A read-only view on a dumped resource, valid for the block."""
        with self._resource_class(store, resource_class).open(
            store.path, resolve=resource_registry.get_resource_class
        ) as resource:
            yield resource

    def register_file(
        self, id: str, path: Path, name: str, source_id: str | None = None
    ) -> None:
        target = self._dir / id
        shutil.move(path, target)
        self._add(FileStore(id=id, name=name, path=target, source_id=source_id))

    def get_file(self, id: str) -> FileStore:
        return self._get(id, FileStore, "File")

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
