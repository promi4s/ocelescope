from __future__ import annotations

from duckdb import DuckDBPyRelation

from ocelescope.ocel.constants.executions import (
    EXECUTION_ACT_LIST_COL,
    EXECUTION_EID_LIST_COL,
    EXECUTION_OTYPE_COL,
    EXECUTION_TSTAMP_LIST_COL,
    VARIANT_FREQUENCY_COL,
)
from ocelescope.ocel.constants.pm4py import (
    ACTIVITY_COL,
    EID_COL,
    OID_COL,
    OTYPE_COL,
    TIMESTAMP_COL,
)
from ocelescope.util.sql import ident

_OID, _EID, _OTYPE, _ACTIVITY, _TIMESTAMP = map(
    ident, (OID_COL, EID_COL, OTYPE_COL, ACTIVITY_COL, TIMESTAMP_COL)
)
_EVENT_ORDER = f"{_TIMESTAMP}, {_ACTIVITY}, {_EID}"


def object_executions(
    events: DuckDBPyRelation,
    objects: DuckDBPyRelation,
    e2o: DuckDBPyRelation,
    *,
    timestamps: bool = False,
    event_ids: bool = False,
) -> DuckDBPyRelation:
    lists = {EXECUTION_ACT_LIST_COL: _ACTIVITY}
    if timestamps:
        lists[EXECUTION_TSTAMP_LIST_COL] = _TIMESTAMP
    if event_ids:
        lists[EXECUTION_EID_LIST_COL] = _EID
    return (
        e2o.select(_OID, _EID)
        .join(events.select(_EID, _ACTIVITY, _TIMESTAMP), _EID)
        .join(objects.select(_OID, _OTYPE), _OID)
        .aggregate(
            ", ".join(
                [_OID, f"{_OTYPE} AS {ident(EXECUTION_OTYPE_COL)}"]
                + [
                    f"list({column} ORDER BY {_EVENT_ORDER}) AS {ident(name)}"
                    for name, column in lists.items()
                ]
            ),
            f"{_OID}, {_OTYPE}",
        )
    )


def object_variants(executions: DuckDBPyRelation) -> DuckDBPyRelation:
    group = f"{ident(EXECUTION_OTYPE_COL)}, {ident(EXECUTION_ACT_LIST_COL)}"
    return executions.aggregate(
        f"{group}, count(*) AS {ident(VARIANT_FREQUENCY_COL)}", group
    )
