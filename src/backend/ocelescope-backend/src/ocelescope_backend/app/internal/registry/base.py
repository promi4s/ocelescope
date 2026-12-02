from abc import ABC, abstractmethod
from collections import defaultdict
from typing import ClassVar, Generic, TypeVar

T = TypeVar("T")


class RegistryError(Exception):
    """Base class for every error raised by a registry."""


class NotRegistered(RegistryError):
    """Raised when no registered class matches a lookup.

    Attributes:
        kind: What was looked up, e.g. ``"resource"``.
        key: The key that was looked up.
        source_id: The source the lookup was restricted to, if any.
    """

    def __init__(self, kind: str, key: str, source_id: str | None = None):
        self.kind = kind
        self.key = key
        self.source_id = source_id
        scope = f" for source {source_id!r}" if source_id else ""
        super().__init__(f"No {kind} registered with key {key!r}{scope}")


class Registry(ABC, Generic[T]):
    """Classes of one kind that modules provide, by key and by the source that added them.

    Several sources may register a class under the same key; lookups without a
    source get the first one.

    Attributes:
        kind: Human-readable name of the kind, used in errors.
        entry_type: Base class of the entries; modules' classes go to the
            registry whose ``entry_type`` they subclass.
    """

    kind: ClassVar[str]
    entry_type: ClassVar[type]

    def __init__(self) -> None:
        self.entries: defaultdict[str, dict[str, type[T]]] = defaultdict(dict)

    @classmethod
    @abstractmethod
    def key(cls, entry: type[T]) -> str:
        """The key ``entry`` is registered and looked up under."""

    def accepts(self, entry: type) -> bool:
        return isinstance(entry, type) and issubclass(entry, self.entry_type)

    def register(self, source_id: str, entry: type[T]) -> None:
        self.entries[self.key(entry)][source_id] = entry

    def get_class(self, key: str, source_id: str | None = None) -> type[T]:
        entries = self.entries.get(key, {})

        entry = (
            entries.get(source_id) if source_id else next(iter(entries.values()), None)
        )

        if not entry:
            raise NotRegistered(kind=self.kind, key=key, source_id=source_id)

        return entry

    def unload_module(self, source_id: str) -> None:
        for key, entry in list(self.entries.items()):
            entry.pop(source_id, None)

            if not entry:
                del self.entries[key]

    def types(self) -> dict[str, type[T]]:
        return {key: next(iter(entry.values())) for key, entry in self.entries.items()}
