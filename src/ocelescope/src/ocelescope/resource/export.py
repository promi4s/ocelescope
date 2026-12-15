from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeVar

F = TypeVar("F", bound=Callable[[Any, Path], Path])


@dataclass(frozen=True)
class ExportMethod:
    suffix: str
    label: str
    method: Callable[[Any, Path], Path]


def export(suffix: str, label: str | None = None) -> Callable[[F], F]:
    """Decorator that marks a resource method as the writer for files ending in ``suffix``.

    The method gets a path ending in ``suffix`` and returns the file it wrote.

    Args:
        suffix: The file suffix this method writes, e.g. ``".pnml"``.
        label: Human-readable label shown in the UI. Defaults to ``suffix``.
    """

    def decorator(func: F) -> F:
        setattr(  # noqa: B010
            func,
            "__export__",
            ExportMethod(suffix=suffix, label=label or suffix, method=func),
        )
        return func

    return decorator
