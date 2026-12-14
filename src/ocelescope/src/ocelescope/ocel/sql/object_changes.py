"""Queries on the ``object_changes`` table.

Each row of the table records one attribute of one object at one timestamp:
``ocel:field`` names the attribute, its value sits in the column of the same
name, and every other attribute column of the row is NULL.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from duckdb import (
    CaseExpression,
    ColumnExpression,
    ConstantExpression,
    DuckDBPyRelation,
    Expression,
    FunctionExpression,
)
from duckdb.sqltypes import VARCHAR

from ocelescope.ocel.constants.pm4py import (
    OBJECT_CHANGED_FIELD,
    OID_COL,
    TIMESTAMP_COL,
)
from ocelescope.ocel.sql.expressions import isin
from ocelescope.util.sql import ident


def filter_by_objects(
    changes: DuckDBPyRelation, objects: DuckDBPyRelation
) -> DuckDBPyRelation:
    """Keep the changes of the objects in ``objects``.

    ``objects`` only needs an ``ocel:oid`` column; any relation of objects does.
    """
    return changes.join(
        objects.select(ColumnExpression(OID_COL)), ident(OID_COL), how="semi"
    )


def select_attributes(
    changes: DuckDBPyRelation, attributes: list[str]
) -> DuckDBPyRelation:
    """Keep the changes to ``attributes``, and only the columns they need.

    The result has the object id, timestamp and ``ocel:field`` columns plus one
    column per attribute, ready for :func:`attribute_values_at`.
    """
    return changes.filter(isin(OBJECT_CHANGED_FIELD, attributes)).select(
        *(
            ColumnExpression(column)
            for column in (OID_COL, TIMESTAMP_COL, OBJECT_CHANGED_FIELD, *attributes)
        )
    )


ValueAt = Literal["first", "initial", "last"]


def attribute_values_at(
    changes: DuckDBPyRelation, at: ValueAt | datetime = "first"
) -> DuckDBPyRelation:
    """One row per object with the value each attribute column has at ``at``.

    Every column other than the object id, timestamp and ``ocel:field`` is read
    as an attribute, so narrow ``changes`` with :func:`select_attributes` first.

    ``at`` picks which value an object gets:

    - ``"first"``: its earliest value that is neither NULL nor empty.
    - ``"initial"``: its value at the epoch, where the static values are stored.
    - ``"last"``: its latest value.
    - a ``datetime``: its latest value at or before that moment.

    An attribute without such a value is NULL, and an object without any change
    in ``changes`` has no row: left join the result onto the objects.
    """
    ts = ColumnExpression(TIMESTAMP_COL)
    attributes = [
        column
        for column in changes.columns
        if column not in (OID_COL, TIMESTAMP_COL, OBJECT_CHANGED_FIELD)
    ]

    def value(attribute: str) -> Expression:
        column = ColumnExpression(attribute)
        rows = ColumnExpression(OBJECT_CHANGED_FIELD) == ConstantExpression(attribute)
        match at:
            case datetime():
                held = rows & (ts <= ConstantExpression(at))
                return FunctionExpression("arg_max", column, CaseExpression(held, ts))
            case "initial":
                epoch = FunctionExpression("make_timestamp", ConstantExpression(0))
                return FunctionExpression(
                    "any_value", CaseExpression(rows & (ts == epoch), column)
                )
            case "last":
                return FunctionExpression("arg_max", column, CaseExpression(rows, ts))
            case "first":
                present = column.isnotnull() & (
                    column.cast(VARCHAR) != ConstantExpression("")
                )
                return FunctionExpression(
                    "arg_min", column, CaseExpression(rows & present, ts)
                )

    return changes.aggregate(
        [
            ColumnExpression(OID_COL),
            *(value(attribute).alias(attribute) for attribute in attributes),
        ],
        ident(OID_COL),
    )
