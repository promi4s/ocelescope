from __future__ import annotations

from duckdb import ColumnExpression, ConstantExpression, Expression, SQLExpression
from duckdb.sqltypes import VARCHAR


def isin(column: str, values: list[str]) -> Expression:
    if not values:
        return ConstantExpression(False)
    return ColumnExpression(column).isin(*(ConstantExpression(v) for v in values))


def try_cast(value: Expression, type: str) -> Expression:
    return SQLExpression(f"TRY_CAST({value} AS {type})")


def absent(value: Expression) -> Expression:
    return value.isnull() | (value.cast(VARCHAR) == ConstantExpression(""))
