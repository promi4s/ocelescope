from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import File, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from fastapi.routing import APIRouter

from ocelescope_backend.app.dependencies import ApiSession
from ocelescope_backend.app.internal.config import config
from ocelescope_backend.app.internal.registry import log_registry
from ocelescope_backend.app.internal.session import Session
from ocelescope_backend.app.internal.tasks.system_tasks import (
    ImportMetadata,
    import_archive,
    import_log,
    import_ocel_task,
    import_resource,
    import_xes_task,
)
from ocelescope_backend.app.internal.util.spool_upload import spool_upload_to_tempfile
from ocelescope_backend.app.sse_manager import SystemNotification, sse_manager

session_router = APIRouter(prefix="/session", tags=["session"])


@session_router.post(
    "/upload", summary="Upload logs, plugins, or resources", operation_id="upload"
)
async def upload(
    session: ApiSession, files: Annotated[list[UploadFile], File()]
) -> list[str]:
    tasks = []
    for file in files:
        if file.filename is None:
            continue

        file_path = Path(file.filename)
        metadata: ImportMetadata = {
            "fileName": file_path.name,
            "uploaded_at": datetime.now(UTC).isoformat(),
        }
        # All suffixes are kept, so formats can match e.g. ".sensor.csv".
        tmp_path = await spool_upload_to_tempfile(
            file, suffix="".join(file_path.suffixes)
        )

        # Formats of installed modules come first, so they can claim e.g. a .json file.
        if (log_class := log_registry.detect_log_class(tmp_path)) is not None:
            tasks.append(
                import_log(
                    session=session,
                    file_path=tmp_path,
                    metadata={**metadata, "logTypeLabel": log_class.get_label()},
                    format=log_class.name,
                )
            )
            continue

        task_method = None
        match file_path.suffix.lower():
            case ".zip" if [suffix.lower() for suffix in file_path.suffixes[-2:]] != [
                ".ocel",
                ".zip",
            ]:
                task_method = import_archive
            case ".ocelescope":
                task_method = import_resource
            case (
                ".xml"
                | ".xmlocel"
                | ".json"
                | ".jsonocel"
                | ".sqlite"
                | ".csv"
                | ".zip"
            ):
                task_method = import_ocel_task
            case ".xes":
                task_method = import_xes_task
            case ".gz" if [suffix.lower() for suffix in file_path.suffixes[-2:]] == [
                ".xes",
                ".gz",
            ]:
                task_method = import_xes_task

        if task_method is None:
            tmp_path.unlink(missing_ok=True)
            await sse_manager.send(
                session_id=session.id,
                message=SystemNotification(
                    title="Unsupported File format",
                    notification_type="error",
                    message=f"The file format {file_path.suffix} is currently not supported",
                ),
            )

            continue

        tasks.append(
            task_method(session=session, file_path=tmp_path, metadata=metadata)
        )

    return tasks


@session_router.post("/logout", summary="Deletes the Session", operation_id="logout")
def logout(request: Request, response: Response):
    session_id = request.headers.get(config.SESSION_ID_HEADER)

    response = JSONResponse({"message": "Logged out"}, status_code=200)
    if session_id is not None and (session := Session.get(session_id)) is not None:
        session.close()

    return response
