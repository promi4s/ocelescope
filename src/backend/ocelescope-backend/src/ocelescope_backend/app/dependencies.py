from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Annotated, Literal

from fastapi import Depends, HTTPException, Request

from ocelescope import OCEL
from ocelescope_backend.app.internal.exceptions import NotFound
from ocelescope_backend.app.internal.session import Session
from ocelescope_backend.app.ocel_extension import OCELExtension


def get_session(request: Request) -> Session:
    session = getattr(request.state, "session", None)
    if not session:
        raise HTTPException(status_code=500, detail="Session middleware not set")
    return session


ApiSession = Annotated[Session, Depends(get_session)]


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


def ocel_with(extension: type[OCELExtension]) -> Callable[..., OCEL]:
    """Require the original log to have the given extension."""

    def require_extension(ocel: ApiOcel, session: ApiSession, ocel_id: str) -> OCEL:
        if extension.name not in session.get_ocel(ocel_id).extensions:
            raise HTTPException(
                status_code=422,
                detail=f"The selected OCEL does not have the {extension.label} extension",
            )
        return ocel

    return require_extension
