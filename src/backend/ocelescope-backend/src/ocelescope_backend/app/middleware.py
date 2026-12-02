from fastapi import Request
from fastapi.responses import Response

from ocelescope_backend.app.internal.config import config
from ocelescope_backend.app.internal.session import Session

EXCLUDED_PATHS = ["/logout", "/docs"]


async def session_access_middleware(request: Request, call_next):
    if request.url.path in EXCLUDED_PATHS:
        return await call_next(request)

    session_id = request.headers.get(config.SESSION_ID_HEADER)
    session = Session.get(session_id) if session_id else None

    if not session:
        session = Session()

    request.state.session = session

    response: Response = await call_next(request)

    response.headers[config.SESSION_ID_HEADER] = session.id

    return response
