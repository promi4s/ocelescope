from __future__ import annotations

from fastapi.routing import APIRouter

from ocelescope_backend.app.dependencies import ApiSession
from ocelescope_backend.app.internal.model.log import LogApi, LogTypeInfo
from ocelescope_backend.app.internal.registry import log_registry

log_router = APIRouter(prefix="/logs", tags=["logs"])


@log_router.get(path="", operation_id="logs")
def get_logs(session: ApiSession, format: str | None = None) -> list[LogApi]:
    return [
        log for log in session.list_logs() if format is None or log.format == format
    ]


@log_router.get(path="/meta", operation_id="getLogMeta")
def get_log_meta() -> dict[str, LogTypeInfo]:
    return {
        name: LogTypeInfo.from_log_type(log_type)
        for name, log_type in log_registry.types().items()
    }


@log_router.get(path="/log/{log_id}", operation_id="log")
def get_log(session: ApiSession, log_id: str) -> LogApi:
    log = session.get_log(log_id)
    log_type = log_registry.get_class(log.format)

    return LogApi.from_store(log_id, log, log_type)


@log_router.delete(path="/log/{log_id}", operation_id="deleteLog")
def delete_log(session: ApiSession, log_id: str):
    session.delete_log(log_id)


@log_router.post(path="/log/{log_id}", operation_id="renameLog")
def rename_log(session: ApiSession, log_id: str, new_name: str):
    session.rename_log(log_id, new_name)
