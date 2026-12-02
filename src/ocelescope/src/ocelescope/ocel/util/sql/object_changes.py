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
from ocelescope.ocel.util.sql.expressions import isin
from ocelescope.util.sql import ident


def of_objects(
    changes: DuckDBPyRelation, objects: DuckDBPyRelation
) -> DuckDBPyRelation:
    return changes.join(
        objects.select(ColumnExpression(OID_COL)), ident(OID_COL), how="semi"
    )


def of_attributes(changes: DuckDBPyRelation, attributes: list[str]) -> DuckDBPyRelation:
    return changes.filter(isin(OBJECT_CHANGED_FIELD, attributes)).select(
        *(
            ColumnExpression(column)
            for column in (OID_COL, TIMESTAMP_COL, OBJECT_CHANGED_FIELD, *attributes)
        )
    )


Kind = Literal["first", "initial", "last"]


def object_values(
    changes: DuckDBPyRelation, at: Kind | datetime = "first"
) -> DuckDBPyRelation:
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


def long_object_changes(changes: DuckDBPyRelation) -> DuckDBPyRelation:
    field = ColumnExpression(OBJECT_CHANGED_FIELD)
    attributes = [
        column
        for column in changes.columns
        if column not in (OID_COL, TIMESTAMP_COL, OBJECT_CHANGED_FIELD)
    ]

    value: Expression = ConstantExpression(None).cast(VARCHAR)
    if attributes:
        arms = [
            (
                field == ConstantExpression(attribute),
                FunctionExpression(
                    "nullif",
                    ColumnExpression(attribute).cast(VARCHAR),
                    ConstantExpression(""),
                ),
            )
            for attribute in attributes
        ]
        value = CaseExpression(*arms[0])
        for condition, result in arms[1:]:
            value = value.when(condition, result)

    return changes.select(
        ColumnExpression(OID_COL),
        ColumnExpression(TIMESTAMP_COL),
        field,
        value.alias("value"),
    )
