from abc import ABC
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path


@dataclass(kw_only=True)
class ArtifactBase(ABC):
    id: str
    name: str
    path: Path
    created_at: str = field(default_factory=lambda: datetime.now(tz=UTC).isoformat())
    source_id: str | None = None
    hidden: bool = False

    def delete(self) -> None:
        self.path.unlink(missing_ok=True)
