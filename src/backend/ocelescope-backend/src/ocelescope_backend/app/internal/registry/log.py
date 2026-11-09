from pathlib import Path

from ocelescope import Log
from ocelescope_backend.app.internal.logger import logger
from ocelescope_backend.app.internal.registry.base import Registry


class LogRegistry(Registry[Log]):
    kind = "log"
    entry_type = Log

    @classmethod
    def key(cls, entry: type[Log]) -> str:
        return entry.name

    def detect_log_class(self, path: Path) -> type[Log] | None:
        """The first log class whose :meth:`Log.detect` accepts the file at ``path``."""
        for log_class in self.types().values():
            try:
                if log_class.detect(path):
                    return log_class
            except Exception:
                logger.exception(f"Log {log_class.name!r} failed to detect {path}")
        return None


log_registry = LogRegistry()
