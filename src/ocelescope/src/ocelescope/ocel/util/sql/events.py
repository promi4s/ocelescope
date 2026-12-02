from duckdb import DuckDBPyRelation

from ocelescope.ocel.constants.pm4py import ACTIVITY_COL
from ocelescope.ocel.util.sql.expressions import isin


def of_activity(events: DuckDBPyRelation, activity: list[str]) -> DuckDBPyRelation:
    return events.filter(isin(ACTIVITY_COL, activity))
