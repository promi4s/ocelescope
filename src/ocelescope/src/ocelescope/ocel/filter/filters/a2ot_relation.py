from __future__ import annotations

from typing import Literal

from duckdb import ColumnExpression, ConstantExpression

from ocelescope.ocel.constants.pm4py import (
    ACTIVITY_COL,
    E2O_QUALIFIER,
    EID_COL,
    OID_COL,
    OTYPE_COL,
)
from ocelescope.ocel.constants.tables import E2O_TABLE, EVENTS_TABLE, OBJECTS_TABLE
from ocelescope.ocel.filter.base import BaseFilter, Step
from ocelescope.util.sql import between, ident


class A2OTRelationFilter(BaseFilter):
    """Keep the objects that share an event of an activity with a given number of related objects of a type."""

    source: str
    target: str
    range: tuple[int | None, int | None]
    qualifier: str | None = None
    mode: Literal["include", "exclude"] = "include"

    def build(self, step: Step) -> None:
        eid, oid = ident(EID_COL), ident(OID_COL)
        events = step.relation(EVENTS_TABLE)
        objects = step.relation(OBJECTS_TABLE)
        e2o = step.relation(E2O_TABLE)

        related = e2o.join(
            objects.filter(
                ColumnExpression(OTYPE_COL) == ConstantExpression(self.target)
            ),
            oid,
        )
        if self.qualifier is not None:
            related = related.filter(
                ColumnExpression(E2O_QUALIFIER) == ConstantExpression(self.qualifier)
            )

        counts = related.aggregate(f"{eid}, count(*) AS n")

        low, high = (None if bound is None else str(int(bound)) for bound in self.range)
        matched = (
            events.filter(
                ColumnExpression(ACTIVITY_COL) == ConstantExpression(self.source)
            )
            .join(counts, eid, how="left")
            .filter(between("coalesce(n, 0)", low, high))
            .select(eid)
        )
        touched = e2o.join(matched, eid, how="semi").select(oid)

        step.keep(
            OBJECTS_TABLE,
            objects.join(
                touched, oid, how="anti" if self.mode == "exclude" else "semi"
            ).select(oid),
        )
