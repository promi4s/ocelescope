from __future__ import annotations

from pydantic import Field, SerializeAsAny

from ocelescope.ocel.constants.pm4py import EID_COL, OID_COL
from ocelescope.ocel.constants.tables import EVENTS_TABLE, OBJECTS_TABLE
from ocelescope.ocel.filter.base import BaseFilter, Step
from ocelescope.util.sql import ident

_ID_COLUMNS = {EVENTS_TABLE: EID_COL, OBJECTS_TABLE: OID_COL}


class OrFilter(BaseFilter):
    filters: list[SerializeAsAny[BaseFilter]] = Field(min_length=1)

    def build(self, step: Step) -> None:
        start = dict(step.tables)
        left: list[dict[str, str]] = []
        for child in self.filters:
            step.tables = dict(start)
            child.build(step)
            left.append(step.tables)
        step.tables = start

        for table, id_col in _ID_COLUMNS.items():
            relations = {tables[table] for tables in left}
            if start[table] in relations:
                continue
            step.keep(
                table,
                " UNION ".join(
                    f"SELECT {ident(id_col)} FROM {relation}" for relation in relations
                ),
            )
