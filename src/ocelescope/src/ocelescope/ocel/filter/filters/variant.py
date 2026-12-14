from __future__ import annotations

from typing import Literal

import polars

from ocelescope.ocel.constants.executions import (
    EXECUTION_ACT_LIST_COL,
    EXECUTION_EID_LIST_COL,
    EXECUTION_OTYPE_COL,
)
from ocelescope.ocel.constants.pm4py import EID_COL, OID_COL
from ocelescope.ocel.constants.tables import E2O_TABLE, EVENTS_TABLE, OBJECTS_TABLE
from ocelescope.ocel.filter.base import BaseFilter, Step
from ocelescope.ocel.sql.executions import object_executions
from ocelescope.ocel.sql.objects import filter_by_object_type
from ocelescope.util.sql import ident


class VariantFilter(BaseFilter):
    """Keep the objects that follow (or do not follow) one of the given variants."""

    variants: dict[str, list[list[str]]]
    mode: Literal["include", "exclude"] = "include"
    include_related_objects: bool = False

    def build(self, step: Step) -> None:
        selected = step.load(
            "variants",
            polars.DataFrame(
                [
                    (object_type, variant)
                    for object_type, variants in self.variants.items()
                    for variant in variants
                ],
                schema={
                    EXECUTION_OTYPE_COL: polars.String,
                    EXECUTION_ACT_LIST_COL: polars.List(polars.String),
                },
                orient="row",
            ),
        )
        e2o = step.relation(E2O_TABLE)
        related = self.mode == "include" and self.include_related_objects
        matched = object_executions(
            step.relation(EVENTS_TABLE),
            filter_by_object_type(step.relation(OBJECTS_TABLE), list(self.variants)),
            e2o,
            event_ids=related,
        ).join(
            step.sql(f"FROM {selected}"),
            f"{ident(EXECUTION_OTYPE_COL)}, {ident(EXECUTION_ACT_LIST_COL)}",
            how="semi",
        )

        if self.mode == "exclude":
            kept = step.relation(OBJECTS_TABLE).join(
                matched, ident(OID_COL), how="anti"
            )
        elif related:
            kept = e2o.join(
                matched.select(
                    f"unnest({ident(EXECUTION_EID_LIST_COL)}) AS {ident(EID_COL)}"
                ),
                ident(EID_COL),
                how="semi",
            )
        else:
            kept = matched
        step.keep(OBJECTS_TABLE, kept)
