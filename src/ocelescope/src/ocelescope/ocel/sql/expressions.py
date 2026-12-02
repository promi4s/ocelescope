"""DuckDB expressions the table queries are built from."""

from __future__ import annotations

from duckdb import ColumnExpression, ConstantExpression, Expression, SQLExpression
from duckdb.sqltypes import VARCHAR


def isin(column: str, values: list[str]) -> Expression:
    """``column IN (values)``; an empty list matches nothing (``FALSE``)."""
    if not values:
        return ConstantExpression(False)
    return ColumnExpression(column).isin(*(ConstantExpression(v) for v in values))


def try_cast(value: Expression, type: str) -> Expression:
    """``TRY_CAST(value AS type)``: NULL where ``value`` does not convert."""
    return SQLExpression(f"TRY_CAST({value} AS {type})")


def absent(value: Expression) -> Expression:
    """Whether ``value`` is missing: NULL, or empty once read as text."""
    return value.isnull() | (value.cast(VARCHAR) == ConstantExpression(""))
