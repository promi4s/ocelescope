from __future__ import annotations

from typing import Literal

import polars

from ocelescope.ocel.constants.pm4py import ACTIVITY_COL, EID_COL, OID_COL, OTYPE_COL
from ocelescope.ocel.constants.tables import E2O_TABLE, EVENTS_TABLE, OBJECTS_TABLE
from ocelescope.ocel.filter.base import BaseFilter, Step
from ocelescope.ocel.managers.executions import EVENT_ORDER
from ocelescope.util.sql import ident


class VariantFilter(BaseFilter):
    """Keep the objects that follow (or do not follow) one of the given variants."""

    variants: dict[str, list[list[str]]]
    mode: Literal["include", "exclude"] = "include"
    include_related_objects: bool = False

    def build(self, step: Step) -> None:
        eid, oid, otype = ident(EID_COL), ident(OID_COL), ident(OTYPE_COL)
        selected = step.load(
            "variants",
            polars.DataFrame(
                [
                    (object_type, variant)
                    for object_type, variants in self.variants.items()
                    for variant in variants
                ],
                schema={
                    OTYPE_COL: polars.String,
                    "activities": polars.List(polars.String),
                },
                orient="row",
            ),
        )
        object_events = (
            f"FROM {step[E2O_TABLE]} "
            f"JOIN {step[EVENTS_TABLE]} e USING ({eid}) "
            f"JOIN {step[OBJECTS_TABLE]} USING ({oid})"
        )
        matched = (
            f"SELECT {oid} FROM ("
            f"SELECT {oid}, {otype}, "
            f"list(e.{ident(ACTIVITY_COL)} ORDER BY {EVENT_ORDER}) AS activities "
            f"{object_events} GROUP BY {oid}, {otype}"
            f") JOIN {selected} USING ({otype}, activities)"
        )

        if self.mode == "exclude":
            kept = f"SELECT {oid} FROM {step[OBJECTS_TABLE]} WHERE {oid} NOT IN ({matched})"
        elif self.include_related_objects:
            kept = (
                f"SELECT {oid} FROM {step[E2O_TABLE]} WHERE {eid} IN "
                f"(SELECT {eid} {object_events} WHERE {oid} IN ({matched}))"
            )
        else:
            kept = matched
        step.keep(OBJECTS_TABLE, kept)
