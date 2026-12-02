from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, Field

from ocelescope import Log


class LogInfo(BaseModel):
    """Ocelescope-owned metadata of a log held by a session."""

    name: str
    created_at: str = Field(default_factory=lambda: datetime.now(tz=UTC).isoformat())
    source_id: str | None = None


class LogTypeInfo(BaseModel):
    label: str

    @classmethod
    def from_log_type(cls, log_type: type[Log]) -> "LogTypeInfo":
        return cls(label=log_type.get_label())


class LogHeader(LogInfo):
    format: str


class LogStore(LogHeader):
    """A log dumped into its own file at ``path``, e.g. by a session."""

    path: Path
    hidden: bool = False

    def delete(self) -> None:
        self.path.unlink(missing_ok=True)


class LogApi(LogHeader):
    id: str
    log_type_label: str

    @classmethod
    def from_store(cls, id: str, store: LogStore, log_type: type[Log]) -> "LogApi":
        return cls(
            id=id,
            log_type_label=log_type.get_label(),
            **store.model_dump(),
        )
