from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated, Any, Literal, TypeVar

from fastapi import Depends, HTTPException, Request

from ocelescope import OCEL, Log
from ocelescope_backend.app.internal.exceptions import NotFound
from ocelescope_backend.app.internal.session import Session


def get_session(request: Request) -> Session:
    session = getattr(request.state, "session", None)
    if not session:
        raise HTTPException(status_code=500, detail="Session middleware not set")
    return session


ApiSession = Annotated[Session, Depends(get_session)]

L = TypeVar("L", bound=Log)


def get_ocel(
    session: ApiSession,
    ocel_id: str | None = None,
    ocel_version: Literal["original", "filtered"] = "filtered",
    view_id: str | None = None,
) -> Iterator[OCEL]:
    """The request's OCEL, opened read-only over the session's DuckDB file.

    Nothing is read here -- the OCEL reshapes its tables out of the file only as the
    request asks for them -- and the connection is closed when the request ends.
    """
    # Used so the generated react queries don't required them so they can be injected from the session storage
    if not ocel_id:
        raise HTTPException(status_code=500, detail="Ocel id is required")
    try:
        handle = session.get_ocel(ocel_id)
        if view_id is None:
            ocel = handle.open(use_original=ocel_version == "original")
        else:
            view = handle.get_view(view_id)
            if view is None:
                raise NotFound(f"View {view_id} not found")
            ocel = view.open()
    except NotFound:
        raise HTTPException(status_code=404, detail="OCEL not found")
    try:
        yield ocel
    finally:
        ocel.close()


ApiOcel = Annotated[OCEL, Depends(get_ocel)]


def log_as(log_class: type[L]) -> Any:
    """A route parameter type giving the request's ``log_id`` opened as ``log_class``.

    Use it as ``ApiSensorLog = log_as(SensorLog)`` and then ``log: ApiSensorLog``.
    """

    def get_log(session: ApiSession, log_id: str | None = None) -> Iterator[L]:
        # Optional for the same reason as ``ocel_id`` in :func:`get_ocel`.
        if not log_id:
            raise HTTPException(status_code=500, detail="Log id is required")
        with session.open_log(log_id, log_class) as log:
            yield log

    return Annotated[log_class, Depends(get_log)]  # ty: ignore[invalid-type-form]
