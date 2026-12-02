from datetime import date
from typing import TypeVar

from duckdb import (
    ColumnExpression,
    ConstantExpression,
    DuckDBPyRelation,
    FunctionExpression,
)
from duckdb.sqltypes import VARCHAR

Bound = TypeVar("Bound", float, str, date)


def of_attribute_value_range(
    relation: DuckDBPyRelation,
    attribute: str,
    min: Bound | None = None,
    max: Bound | None = None,
) -> DuckDBPyRelation:

    value = ColumnExpression(attribute)

    if min is not None:
        relation = relation.filter(value >= ConstantExpression(min))

    if max is not None:
        relation = relation.filter(value <= ConstantExpression(max))

    return relation


def of_attribute_values(
    relation: DuckDBPyRelation, attribute: str, values: list[float | str | date]
):
    if not values:
        return relation.filter(ConstantExpression(False))

    return relation.filter(
        ColumnExpression(attribute).isin(*(ConstantExpression(v) for v in values))
    )


def of_attribute_pattern(relation: DuckDBPyRelation, attribute: str, regex: str):
    return relation.filter(
        FunctionExpression(
            "regexp_matches",
            ColumnExpression(attribute).cast(VARCHAR),
            ConstantExpression(regex),
        )
    )


def attribute_rows(relation: DuckDBPyRelation, attribute: str) -> DuckDBPyRelation:
    return relation.filter(ColumnExpression(attribute).isnotnull())
