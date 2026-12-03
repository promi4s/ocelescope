"""Queries on the ``objects`` table."""

from __future__ import annotations

from duckdb import DuckDBPyRelation

from ocelescope.ocel.constants.pm4py import OTYPE_COL
from ocelescope.ocel.sql.expressions import isin


def filter_by_object_type(
    objects: DuckDBPyRelation, types: list[str]
) -> DuckDBPyRelation:
    """Keep the objects whose type is one of ``types``; none if it is empty."""
    return objects.filter(isin(OTYPE_COL, types))
