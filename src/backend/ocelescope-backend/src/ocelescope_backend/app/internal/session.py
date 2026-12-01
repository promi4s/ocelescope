from __future__ import annotations

import json
import shutil
import tempfile
from collections.abc import Generator
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, ClassVar, Self, TypeVar, cast, overload
from uuid import uuid4

from ocelescope import OCEL, Log, ResourceBase
from ocelescope_backend.app.internal.exceptions import BadRequest, NotFound
from ocelescope_backend.app.internal.model.log import LogApi, LogStore
from ocelescope_backend.app.internal.model.ocel import SessionOCEL
from ocelescope_backend.app.internal.model.resource import ResourceApi, ResourceStore
from ocelescope_backend.app.internal.model.state import StateStore
from ocelescope_backend.app.internal.registry import log_registry, resource_registry
from ocelescope_backend.app.internal.tasks.inputs import OcelInput, ResourceInput
from ocelescope_backend.app.sse_manager import InvalidationRequest, Route, sse_manager

T = TypeVar("T")
R = TypeVar("R", bound=ResourceBase)
L = TypeVar("L", bound=Log)


class Session:
    sessions: ClassVar[dict[str, Self]] = {}

    def __init__(
        self,
        id: str | None = None,
    ):
        self.id = id or str(uuid4())

        # Plugins
        self.module_states = StateStore()

        # Resources
        self._resources: dict[str, ResourceStore] = {}
        self._resource_dir = Path(
            tempfile.mkdtemp(prefix=f"ocelescope_{self.id}_resources_")
        )

        # OCELS
        self.ocels: dict[str, SessionOCEL] = {}
        self._ocel_dir = Path(tempfile.mkdtemp(prefix=f"ocelescope_{self.id}_"))

        # Logs
        self._logs: dict[str, LogStore] = {}
        self._log_dir = Path(tempfile.mkdtemp(prefix=f"ocelescope_{self.id}_logs_"))

        self.response_cache: dict[str, Any] = {}
        # Set first state to UUID, to be updated on each response
        self.update_state()

        # Store session in static variable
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
        """Forget the session and delete the files of its OCELs and resources."""
        from ocelescope_backend.app.internal.tasks.runner import task_runner

        Session.sessions.pop(self.id, None)
        task_runner.cancel_session(self.id)
        for handle in self.ocels.values():
            handle.delete()
        shutil.rmtree(self._ocel_dir, ignore_errors=True)
        shutil.rmtree(self._resource_dir, ignore_errors=True)
        shutil.rmtree(self._log_dir, ignore_errors=True)

    # region OCEL management
    def dump_ocel(self, ocel: OCEL) -> Path:
        """Persist an OCEL to its own DuckDB file without adding it to the session."""
        db_path = self._ocel_dir / f"{uuid4()}.duckdb"
        ocel.to_duckdb(db_path)
        return db_path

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
        is left out of :meth:`list_ocels` but can still be looked up by id.
        """
        if isinstance(ocel, OCEL):
            db_path = self.dump_ocel(ocel)
        else:
            db_path = self._ocel_dir / f"{uuid4()}.duckdb"
            shutil.copyfile(ocel, db_path)

        id = str(uuid4())
        self.ocels[id] = SessionOCEL(
            id=id,
            db_path=db_path,
            name=name,
            created_at=datetime.now(tz=UTC).isoformat(),
            notify=self._invalidate,
            source_id=source_id,
            hidden=hidden,
        )
        if not hidden:
            self._invalidate(["ocels"])

        return id

    def register_ocel(
        self,
        id: str,
        path: Path,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> None:
        db_path = self._ocel_dir / f"{id}.duckdb"
        shutil.move(path, db_path)
        self.ocels[id] = SessionOCEL(
            id=id,
            db_path=db_path,
            name=name,
            created_at=datetime.now(tz=UTC).isoformat(),
            notify=self._invalidate,
            source_id=source_id,
            hidden=hidden,
        )
        if not hidden:
            self._invalidate(["ocels"])

    def ocel_input(self, ocel_id: str, use_original: bool = False) -> OCEL:
        handle = self.get_ocel(ocel_id)
        view = None if use_original else handle.active_view
        if view is None:
            placeholder = OcelInput(handle.db_path, "duckdb")
        else:
            placeholder = OcelInput(
                view.path, "duckdb" if view.materialized else "view"
            )
        return cast(OCEL, placeholder)

    def _invalidate(self, routes: list[Route]) -> None:
        sse_manager.send_safe(self.id, InvalidationRequest(routes=routes))

    def get_ocel(self, ocel_id: str) -> SessionOCEL:
        handle = self.ocels.get(ocel_id)
        if handle is None:
            raise NotFound(f"OCEL with id {ocel_id} not found")
        return handle

    def list_ocels(
        self, source_id: str | None = None, include_hidden: bool = False
    ) -> list[SessionOCEL]:
        return [
            handle
            for handle in list(self.ocels.values())
            if (include_hidden or not handle.hidden)
            and (source_id is None or handle.source_id == source_id)
        ]

    def delete_ocel(self, ocel_id: str):
        handle = self.ocels.pop(ocel_id, None)
        if handle is None:
            return

        self.module_states.drop_ocel(ocel_id)
        handle.delete()
        self._invalidate(["ocels"])

    # endregion
    # region Log management
    def dump_log(
        self,
        log: Log,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> LogStore:
        """Dump a log into its own file without adding it to the session."""
        path = self._log_dir / str(uuid4())
        try:
            log.dump(path)
        except Exception:
            path.unlink(missing_ok=True)
            raise

        return LogStore(
            path=path,
            name=name,
            format=log.name,
            source_id=source_id,
            hidden=hidden,
        )

    def add_log(
        self,
        log: Log | LogStore,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> str:
        """Add a log to the session.

        ``log`` is either a log, which is dumped, or a store written by
        :meth:`dump_log`, whose file is copied. A ``hidden`` log is left out of
        :meth:`list_logs` but can still be looked up by id.
        """
        if isinstance(log, Log):
            store = self.dump_log(log, name, source_id, hidden)
        else:
            path = self._log_dir / str(uuid4())
            shutil.copyfile(log.path, path)
            store = LogStore(
                path=path,
                name=name,
                format=log.format,
                source_id=source_id or log.source_id,
                hidden=hidden,
            )

        id = str(uuid4())
        self._logs[id] = store
        if not hidden:
            sse_manager.send_safe(self.id, InvalidationRequest(routes=["logs"]))

        return id

    def register_log(
        self,
        id: str,
        path: Path,
        name: str,
        format: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> None:
        target = self._log_dir / id
        shutil.move(path, target)
        self._logs[id] = LogStore(
            path=target,
            name=name,
            format=format,
            source_id=source_id,
            hidden=hidden,
        )
        if not hidden:
            self._invalidate(["logs"])

    def get_log(self, id: str) -> LogStore:
        if id not in self._logs:
            raise NotFound(f"Log with id {id} not found")
        return self._logs[id]

    def _log_class(self, store: LogStore, log_class: type[L] | None) -> type[L | Log]:
        if log_class is None:
            return log_registry.get_class(store.format)
        if store.format != log_class.name:
            raise BadRequest(f"Log is not a {log_class.get_label()}.")
        return log_class

    @overload
    def open_log(self, id: str) -> AbstractContextManager[Log]: ...
    @overload
    def open_log(self, id: str, log_class: type[L]) -> AbstractContextManager[L]: ...
    def open_log(
        self, id: str, log_class: type[L] | None = None
    ) -> AbstractContextManager[L | Log]:
        """A read-only view on the stored log, valid for the block.

        Raises:
            NotFound: If there is no log with ``id``.
            BadRequest: If the log is not a ``log_class``.
        """
        return self.open_log_store(self.get_log(id), log_class)

    @contextmanager
    def open_log_store(
        self, store: LogStore, log_class: type[L] | None = None
    ) -> Generator[L | Log]:
        """A read-only view on a dumped log, valid for the block."""
        with self._log_class(store, log_class).open(store.path) as log:
            yield log

    def delete_log(self, id: str):
        store = self._logs.pop(id, None)
        if store is not None:
            store.delete()
        sse_manager.send_safe(self.id, InvalidationRequest(routes=["logs"]))

    def list_logs(
        self, source_id: str | None = None, include_hidden: bool = False
    ) -> list[LogApi]:
        log_types = log_registry.types()

        return [
            LogApi.from_store(id, log, log_types[log.format])
            for id, log in list(self._logs.items())
            if log.format in log_types
            and (include_hidden or not log.hidden)
            and (source_id is None or log.source_id == source_id)
        ]

    def rename_log(self, id: str, new_name: str):
        if id not in self._logs:
            raise NotFound(f"Log with id {id} not found")

        self._logs[id].name = new_name
        sse_manager.send_safe(self.id, InvalidationRequest(routes=["logs"]))

    # endregion
    # region Resource management
    def dump_resource(
        self,
        resource: ResourceBase,
        name: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> ResourceStore:
        """Dump a resource into its own file without adding it to the session."""
        path = self._resource_dir / str(uuid4())
        try:
            resource.dump(path)
        except Exception:
            path.unlink(missing_ok=True)
            raise

        return ResourceStore(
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
        ``hidden`` resource is left out of :meth:`list_resources` but can still be
        looked up by id.
        """
        if isinstance(resource, ResourceBase):
            store = self.dump_resource(resource, name, source_id, hidden)
        else:
            path = self._resource_dir / str(uuid4())
            shutil.copyfile(resource.path, path)
            store = ResourceStore(
                path=path,
                name=name,
                schema_hash=resource.schema_hash,
                source_id=source_id or resource.source_id,
                hidden=hidden,
            )

        id = str(uuid4())
        self._resources[id] = store
        if not hidden:
            sse_manager.send_safe(self.id, InvalidationRequest(routes=["resources"]))

        return id

    def register_resource(
        self,
        id: str,
        path: Path,
        name: str,
        schema_hash: str,
        source_id: str | None = None,
        hidden: bool = False,
    ) -> None:
        target = self._resource_dir / id
        shutil.move(path, target)
        self._resources[id] = ResourceStore(
            path=target,
            name=name,
            schema_hash=schema_hash,
            source_id=source_id,
            hidden=hidden,
        )
        if not hidden:
            self._invalidate(["resources"])

    def resource_input(self, id: str, resource_class: type[R]) -> R:
        store = self.get_resource(id)
        self._resource_class(store, resource_class)
        return cast(R, ResourceInput(store.path, resource_class))

    def get_resource(self, id: str) -> ResourceStore:
        if id not in self._resources:
            raise NotFound(f"Resource with id {id} not found")
        return self._resources[id]

    def _resource_class(
        self, store: ResourceStore, resource_class: type[R] | None
    ) -> type[R | ResourceBase]:
        if resource_class is None:
            return resource_registry.get_class(store.schema_hash)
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
            store.path, resolve=resource_registry.get_class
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
            store.path, resolve=resource_registry.get_class
        ) as resource:
            yield resource

    def delete_resource(self, id: str):
        store = self._resources.pop(id, None)
        if store is not None:
            store.delete()
        sse_manager.send_safe(self.id, InvalidationRequest(routes=["resources"]))

    def list_resources(
        self, source_id: str | None = None, include_hidden: bool = False
    ) -> list[ResourceApi]:
        resource_types = resource_registry.types()

        return [
            ResourceApi.from_store(id, resource, resource_types[resource.schema_hash])
            for id, resource in list(self._resources.items())
            if resource.schema_hash in resource_types
            and (include_hidden or not resource.hidden)
            and (source_id is None or resource.source_id == source_id)
        ]

    def rename_resource(self, id: str, new_name: str):
        if id not in self._resources:
            raise NotFound(f"Resource with id {id} not found")

        self._resources[id].name = new_name
        sse_manager.send_safe(self.id, InvalidationRequest(routes=["resources"]))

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
