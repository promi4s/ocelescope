from __future__ import annotations

from typing import Annotated, Literal, TypeAlias

from ocelescope.ocel.filter import (
    A2OTRelationFilter as _A2OTRelationFilter,
)
from ocelescope.ocel.filter import BaseFilter, OrFilter
from ocelescope.ocel.filter import (
    E2OCountFilter as _E2OCountFilter,
)
from ocelescope.ocel.filter import (
    EventAttributeFilter as _EventAttributeFilter,
)
from ocelescope.ocel.filter import (
    EventTypeFilter as _EventTypeFilter,
)
from ocelescope.ocel.filter import (
    O2OCountFilter as _O2OCountFilter,
)
from ocelescope.ocel.filter import (
    ObjectAttributeFilter as _ObjectAttributeFilter,
)
from ocelescope.ocel.filter import (
    ObjectTypeFilter as _ObjectTypeFilter,
)
from ocelescope.ocel.filter import (
    TimeFrameFilter as _TimeFrameFilter,
)
from ocelescope.ocel.filter import (
    VariantFilter as _VariantFilter,
)
from ocelescope.ocel.view import Step
from pydantic import Field

FILTER_SOURCE = "FilterV1"


Mode = Literal["include", "exclude"]


class TimeFrameFilter(_TimeFrameFilter):
    """Keep (or exclude) events whose timestamp falls in ``[start, end]``."""

    type: Literal["time_frame"]


class ActivityFilter(_EventTypeFilter):
    """Keep (or exclude) events of the given activities."""

    type: Literal["activity"]
    mode: Mode = "include"


class ObjectTypeFilter(_ObjectTypeFilter):
    """Keep (or exclude) objects of the given object types."""

    type: Literal["object_type"]
    mode: Mode = "include"


class EventAttributeAlternative(_EventAttributeFilter):
    pass


class EventAttributeFilter(BaseFilter):
    type: Literal["event_attribute"]
    filters: list[EventAttributeAlternative] = Field(min_length=1)

    def build(self, step: Step) -> None:
        OrFilter(filters=[*self.filters]).build(step)


class ObjectAttributeAlternative(_ObjectAttributeFilter):
    pass


class ObjectAttributeFilter(BaseFilter):
    type: Literal["object_attribute"]
    filters: list[ObjectAttributeAlternative] = Field(min_length=1)

    def build(self, step: Step) -> None:
        OrFilter(filters=[*self.filters]).build(step)


class E2OCountFilter(_E2OCountFilter):
    """Keep events/objects by how many E2O relations of a given kind they have."""

    type: Literal["e2o_count"]


class A2OTRelationAlternative(_A2OTRelationFilter):
    pass


class A2OTRelationFilter(BaseFilter):
    """Keep the objects that share an event of an activity with a given number of related objects of a type."""

    type: Literal["a2ot_relation"]
    filters: list[A2OTRelationAlternative] = Field(min_length=1)

    def build(self, step: Step) -> None:
        OrFilter(filters=[*self.filters]).build(step)


class O2OCountFilter(_O2OCountFilter):
    """Keep objects by how many O2O relations of a given kind they have."""

    type: Literal["o2o_count"]


class VariantFilter(_VariantFilter):
    type: Literal["variant"]


NativeFilter: TypeAlias = Annotated[
    TimeFrameFilter
    | ActivityFilter
    | ObjectTypeFilter
    | EventAttributeFilter
    | ObjectAttributeFilter
    | E2OCountFilter
    | A2OTRelationFilter
    | O2OCountFilter
    | VariantFilter,
    Field(discriminator="type"),
]
