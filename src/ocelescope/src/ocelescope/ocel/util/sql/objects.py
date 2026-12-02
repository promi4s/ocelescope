from __future__ import annotations

from duckdb import DuckDBPyRelation

from ocelescope.ocel.constants.pm4py import OTYPE_COL
from ocelescope.ocel.util.sql.expressions import isin


def of_object_types(
    objects: DuckDBPyRelation, object_types: list[str]
) -> DuckDBPyRelation:
    return objects.filter(isin(OTYPE_COL, object_types))
