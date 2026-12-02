from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar, Self


class Log(ABC):
    """Base class for a log format a module adds to Ocelescope.

    Attributes:
        name: Unique key of the format, e.g. ``"sensor"``. Frontend routes
            guard on it with ``requiresLog``.
        label: Human-readable name of the format.
        suffixes: File suffixes the default :meth:`detect` accepts.
    """

    name: ClassVar[str]
    label: ClassVar[str | None] = None
    suffixes: ClassVar[tuple[str, ...]] = ()

    # region Upload
    @classmethod
    def detect(cls, path: Path) -> bool:
        """Whether the uploaded file at ``path`` is in this format.

        Keep this cheap; :meth:`read` does the full check. Defaults to matching
        :attr:`suffixes`.
        """
        return bool(cls.suffixes) and path.name.lower().endswith(cls.suffixes)

    @classmethod
    @abstractmethod
    def read(cls, path: Path) -> Self:
        """Read an uploaded file. Raise to reject it; the message is shown to the user."""

    # endregion
    # region Storage
    @abstractmethod
    def dump(self, path: Path) -> None:
        """Write the log to ``path`` so :meth:`open` can open it later."""

    @classmethod
    @abstractmethod
    def open(cls, path: Path) -> Self:
        """Open a file written by :meth:`dump` read-only; :meth:`close` it when done."""

    def close(self) -> None:
        """Release what :meth:`open` holds on to; a no-op by default."""

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    # endregion

    @classmethod
    def get_label(cls) -> str:
        return cls.label or cls.__name__
