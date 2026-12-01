from __future__ import annotations

from abc import abstractmethod

from pydantic import BaseModel

from ocelescope.ocel.view.step import Step, ViewOperation


class BaseFilter(BaseModel, ViewOperation):
    """A step that only drops events and objects, never changes them.

    A filter narrows the log with :meth:`Step.keep` and leaves cleaning up to
    the one :class:`Clean` :func:`filter_view` puts after the last filter. So
    the log a filter reads need not be clean: a relation can point at an event
    or object an earlier filter dropped, and an entity can be in no relation.
    Join a relation to the events and objects to read only those still there.
    """

    @abstractmethod
    def build(self, step: Step) -> None:
        """Narrow ``step``'s events and/or objects with :meth:`Step.keep`."""
