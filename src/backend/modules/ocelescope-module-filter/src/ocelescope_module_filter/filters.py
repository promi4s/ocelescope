from __future__ import annotations

from typing import Annotated, Literal, TypeAlias

from ocelescope.ocel.filter import (
    A2OTRelationFilter as _A2OTRelationFilter,
)
from ocelescope.ocel.filter import (
    ActivityFilter as _ActivityFilter,
)
from ocelescope.ocel.filter import (
    E2OCountFilter as _E2OCountFilter,
)
from ocelescope.ocel.filter import (
    EventAttributeFilter as _EventAttributeFilter,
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
from pydantic import Field

FILTER_SOURCE = "FilterV1"


Mode = Literal["include", "exclude"]


class TimeFrameFilter(_TimeFrameFilter):
    """Keep (or exclude) events whose timestamp falls in ``[start, end]``."""

    type: Literal["time_frame"]


class ActivityFilter(_ActivityFilter):
    """Keep (or exclude) events of the given activities."""

    type: Literal["activity"]
    mode: Mode = "include"


class ObjectTypeFilter(_ObjectTypeFilter):
    """Keep (or exclude) objects of the given object types."""

    type: Literal["object_type"]
    mode: Mode = "include"


class EventAttributeFilter(_EventAttributeFilter):
    """Keep (or exclude) events whose attributes match the conditions."""

    type: Literal["event_attribute"]


class ObjectAttributeFilter(_ObjectAttributeFilter):
    """Keep (or exclude) objects whose attributes match the conditions."""

    type: Literal["object_attribute"]


class E2OCountFilter(_E2OCountFilter):
    """Keep events/objects by how many E2O relations of a given kind they have."""

    type: Literal["e2o_count"]


class A2OTRelationFilter(_A2OTRelationFilter):
    """Keep objects sharing an event of an activity with a number of objects of a type."""

    type: Literal["a2ot_relation"]


class O2OCountFilter(_O2OCountFilter):
    """Keep objects by how many O2O relations of a given kind they have."""

    type: Literal["o2o_count"]


NativeFilter: TypeAlias = Annotated[
    TimeFrameFilter
    | ActivityFilter
    | ObjectTypeFilter
    | EventAttributeFilter
    | ObjectAttributeFilter
    | E2OCountFilter
    | A2OTRelationFilter
    | O2OCountFilter,
    Field(discriminator="type"),
]
