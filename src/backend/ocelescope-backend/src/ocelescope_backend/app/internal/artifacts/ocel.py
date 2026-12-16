from __future__ import annotations

import hashlib
import json
import threading
from collections import OrderedDict
from collections.abc import Generator, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast, get_args
from uuid import uuid4

from ocelescope.ocel.constants.misc import OCELFileExtensions
from ocelescope.ocel.view import OCELView, ViewOperation
from typing_extensions import deprecated

from ocelescope import OCEL
from ocelescope_backend.app.internal.artifacts.base import ArtifactBase
from ocelescope_backend.app.internal.exceptions import NotFound
from ocelescope_backend.app.internal.tasks.inputs import OcelInput
from ocelescope_backend.app.sse_manager import Notify


class OcelArtifactView:
    def __init__(
        self,
        id: str,
        origin: OcelArtifact,
        name: str,
        operations: Sequence[ViewOperation],
        source: str,
        temporary: bool = False,
    ):
        self.id = id
        self.origin = origin
        self.name = name
        self.source = source
        self.temporary = temporary
        self.created_at = datetime.now(tz=UTC).isoformat()
        self.path = origin.path.with_name(f"{id}.duckdb")
        self.materialized = False
        self._lock = threading.Lock()

        building = self.path.with_name(f"{id}.{uuid4().hex}.building")
        try:
            with (
                OCEL.read_duckdb(origin.path, read_only=True) as ocel,
                OCELView(ocel) as view,
            ):
                view.apply(*operations)
                view.save(building)
            with suppress(FileExistsError):
                self.path.hardlink_to(building)
        finally:
            building.unlink(missing_ok=True)

    @property
    def ocel_id(self) -> str:
        return self.origin.id

    def materialize(self) -> None:
        with self._lock:
            if self.materialized:
                return
            building = self.path.with_suffix(".building")
            OCELView.materialize(self.path, building)
            building.replace(self.path)
            self.materialized = True

    def open(self) -> OCEL:
        with self._lock:
            if self.materialized:
                return OCEL.read_duckdb(self.path, read_only=True)
            return OCELView.load(self.path)

    @contextmanager
    def ocel(self) -> Generator[OCEL]:
        with self.open() as ocel:
            yield ocel

    def delete(self) -> None:
        with self._lock:
            self.path.unlink(missing_ok=True)
            self.path.with_suffix(".building").unlink(missing_ok=True)
            self.materialized = False


MAX_TEMPORARY_VIEWS = 32


def _view_id(ocel_id: str, source: str, key: str) -> str:
    fingerprint = json.dumps([ocel_id, source, key])
    return hashlib.sha256(fingerprint.encode()).hexdigest()[:16]


@dataclass(kw_only=True)
class OcelArtifact(ArtifactBase):
    notify: Notify = field(repr=False)
    kind: Literal["ocel"] = field(default="ocel", init=False)
    active_view_id: str | None = None
    _views: OrderedDict[str, OcelArtifactView] = field(
        default_factory=OrderedDict, init=False, repr=False
    )

    @property
    def types(self) -> list[str]:
        return ["OCEL"]

    @property
    def formats(self) -> dict[str, str]:
        return {suffix: suffix for suffix in get_args(OCELFileExtensions)}

    @property
    def active_view(self) -> OcelArtifactView | None:
        if self.active_view_id is None:
            return None
        return self._views.get(self.active_view_id)

    @property
    def has_active_view(self) -> bool:
        return self.active_view is not None

    def prepare_view(self, view_id: str) -> None:
        view = self._views.get(view_id)
        if view is None:
            raise NotFound(f"View {view_id} not found")
        view.temporary = False
        view.materialize()

    def set_active_view(self, view_id: str | None) -> None:
        if view_id is not None:
            self.prepare_view(view_id)
        self.active_view_id = view_id
        self.notify(["ocels"])

    @property
    @deprecated("Use path instead.")
    def db_path(self) -> Path:
        return self.path

    def _view(self, use_original: bool) -> OcelArtifactView | None:
        return None if use_original else self.active_view

    def open(self, use_original: bool = False) -> OCEL:
        view = self._view(use_original)
        if view is None:
            return OCEL.read_duckdb(self.path, read_only=True)
        return view.open()

    def task_input(self, use_original: bool = False) -> OCEL:
        view = self._view(use_original)
        if view is None:
            return cast(OCEL, OcelInput(self.path, "duckdb"))
        return cast(
            OCEL, OcelInput(view.path, "duckdb" if view.materialized else "view")
        )

    def create_view(
        self,
        operations: Sequence[ViewOperation],
        source: str,
        key: str,
        name: str,
        temporary: bool = False,
    ) -> OcelArtifactView:
        id = _view_id(self.id, source, key)
        view = self._views.get(id)
        if view is None:
            view = self._views.setdefault(
                id,
                OcelArtifactView(
                    id=id,
                    origin=self,
                    name=name,
                    operations=operations,
                    source=source,
                    temporary=temporary,
                ),
            )
        if not temporary:
            view.name = name
            view.temporary = False

        self._views.move_to_end(id)
        evictable = [
            other_id
            for other_id, other in list(self._views.items())
            if other.temporary and other_id != self.active_view_id
        ]
        for other_id in evictable[: max(0, len(evictable) - MAX_TEMPORARY_VIEWS)]:
            evicted = self._views.pop(other_id, None)
            if evicted is not None:
                evicted.delete()
        return view

    def get_view(self, view_id: str) -> OcelArtifactView | None:
        view = self._views.get(view_id)
        if view is not None:
            self._views.move_to_end(view_id)
        return view

    def delete_view(self, view_id: str) -> OcelArtifactView | None:
        view = self._views.pop(view_id, None)
        if view is None:
            return None
        was_active = view_id == self.active_view_id
        if was_active:
            self.active_view_id = None
        view.delete()
        if was_active:
            self.notify(["ocels"])
        return view

    def delete(self) -> None:
        for view in self._views.values():
            view.delete()
        self._views.clear()
        super().delete()
