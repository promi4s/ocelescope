from __future__ import annotations

from duckdb import ColumnExpression
from ocel_testing import LogData, MakeLog
from ocelescope.ocel.constants.pm4py import OID_COL
from ocelescope.ocel.constants.tables import OBJECTS_TABLE
from ocelescope.ocel.util.sql import of_types

ORDERS_ITEMS_CUSTOMERS: LogData = {
    "objects": [
        {"id": "order", "type": "order"},
        {"id": "item", "type": "item"},
        {"id": "customer", "type": "customer"},
    ],
    "events": [{"id": "anchor", "type": "touch"}],
    "e2o": [
        {"source": "anchor", "target": "order"},
        {"source": "anchor", "target": "item"},
        {"source": "anchor", "target": "customer"},
    ],
}


class TestOfTypes:
    def test_keeps_the_objects_of_those_types(self, make_log: MakeLog):
        log = make_log(**ORDERS_ITEMS_CUSTOMERS)
        objects = of_types(log.con.table(OBJECTS_TABLE), ["order", "item"])
        assert {
            row[0] for row in objects.select(ColumnExpression(OID_COL)).fetchall()
        } == {
            "order",
            "item",
        }

    def test_no_types_keep_nothing(self, make_log: MakeLog):
        log = make_log(**ORDERS_ITEMS_CUSTOMERS)
        assert of_types(log.con.table(OBJECTS_TABLE), []).fetchall() == []
