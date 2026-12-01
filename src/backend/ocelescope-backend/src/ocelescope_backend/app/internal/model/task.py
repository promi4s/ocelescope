from __future__ import annotations

from pydantic import BaseModel

from ocelescope_backend.app.internal.tasks.store import TaskRecord, TaskState


class SystemTaskApi(BaseModel):
    id: str
    name: str
    file_name: str
    log_type_label: str | None
    state: TaskState
    created_at: str
    started_at: str | None
    finished_at: str | None

    @classmethod
    def from_record(cls, record: TaskRecord) -> SystemTaskApi:
        log_class = record.arguments.get("log_class")
        return cls(
            id=record.id,
            name=record.name,
            file_name=record.arguments["file_name"],
            log_type_label=log_class.get_label() if log_class else None,
            state=record.state,
            created_at=record.created_at,
            started_at=record.started_at,
            finished_at=record.finished_at,
        )
