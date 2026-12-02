from __future__ import annotations

from datetime import datetime

from duckdb import ColumnExpression, ConstantExpression, DuckDBPyRelation
from ocel_testing import LogData, MakeLog
from ocelescope.ocel.constants.pm4py import (
    OBJECT_CHANGED_FIELD,
    OID_COL,
    TIMESTAMP_COL,
)
from ocelescope.ocel.constants.tables import OBJECT_CHANGES_TABLE, OBJECTS_TABLE
from ocelescope.ocel.util.sql import object_values, of_attributes, of_objects, of_types
from ocelescope.util.sql import ident

ORDERS_AND_ITEMS: LogData = {
    "objects": [
        {
            "id": "order",
            "type": "order",
            "attributes": {"status": "open", "price": 10.0},
        },
        {"id": "item", "type": "item", "attributes": {"price": 2.0}},
        {"id": "customer", "type": "customer", "attributes": {"status": "vip"}},
    ],
    "events": [{"id": "anchor", "type": "touch"}],
    "e2o": [
        {"source": "anchor", "target": "order"},
        {"source": "anchor", "target": "item"},
        {"source": "anchor", "target": "customer"},
    ],
}


STATUSES: LogData = {
    "objects": [
        {
            "id": "opened_then_paid",
            "type": "order",
            "attributes": [
                {"name": "status", "value": "open"},
                {"name": "status", "value": "paid", "time": "2024-02-01"},
                {"name": "price", "value": 10.0, "time": "2024-03-01"},
            ],
        },
        {
            "id": "opened_later",
            "type": "order",
            "attributes": [{"name": "status", "value": "open", "time": "2024-01-15"}],
        },
    ],
    "events": [{"id": "anchor", "type": "touch"}],
    "e2o": [
        {"source": "anchor", "target": "opened_then_paid"},
        {"source": "anchor", "target": "opened_later"},
    ],
}


def changed(relation: DuckDBPyRelation) -> set[tuple[str, str]]:
    return {
        (row[0], row[1])
        for row in relation.select(
            ColumnExpression(OID_COL), ColumnExpression(OBJECT_CHANGED_FIELD)
        ).fetchall()
    }


class TestOfObjects:
    def test_keeps_the_changes_of_the_given_objects(self, make_log: MakeLog):
        log = make_log(**ORDERS_AND_ITEMS)
        objects = log.con.table(OBJECTS_TABLE).filter(
            ColumnExpression(OID_COL).isin(
                ConstantExpression("order"), ConstantExpression("item")
            )
        )
        changes = of_objects(log.con.table(OBJECT_CHANGES_TABLE), objects)
        assert changed(changes) == {
            ("order", "status"),
            ("order", "price"),
            ("item", "price"),
        }

    def test_keeps_the_columns_of_the_changes(self, make_log: MakeLog):
        log = make_log(**ORDERS_AND_ITEMS)
        changes = log.con.table(OBJECT_CHANGES_TABLE)
        assert of_objects(changes, log.con.table(OBJECTS_TABLE)).columns == (
            changes.columns
        )


class TestOfAttributes:
    def test_keeps_the_changes_of_those_attributes(self, make_log: MakeLog):
        log = make_log(**ORDERS_AND_ITEMS)
        changes = of_attributes(log.con.table(OBJECT_CHANGES_TABLE), ["status"])
        assert changed(changes) == {("order", "status"), ("customer", "status")}

    def test_keeps_only_the_columns_of_those_attributes(self, make_log: MakeLog):
        log = make_log(**ORDERS_AND_ITEMS)
        changes = of_attributes(log.con.table(OBJECT_CHANGES_TABLE), ["status"])
        assert changes.columns == [
            OID_COL,
            TIMESTAMP_COL,
            OBJECT_CHANGED_FIELD,
            "status",
        ]

    def test_no_attributes_keep_nothing(self, make_log: MakeLog):
        log = make_log(**ORDERS_AND_ITEMS)
        changes = of_attributes(log.con.table(OBJECT_CHANGES_TABLE), [])
        assert changed(changes) == set()


def values(relation: DuckDBPyRelation, attribute: str) -> dict[str, object]:
    return dict(
        relation.select(
            ColumnExpression(OID_COL), ColumnExpression(attribute)
        ).fetchall()
    )


class TestObjectValues:
    def test_first_is_the_earliest_value(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        changes = log.con.table(OBJECT_CHANGES_TABLE)
        assert values(object_values(changes), "status") == {
            "opened_then_paid": "open",
            "opened_later": "open",
        }

    def test_first_skips_empty_values(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {
                    "id": "blank_then_open",
                    "type": "order",
                    "attributes": [
                        {"name": "status", "value": ""},
                        {"name": "status", "value": "open", "time": "2024-01-15"},
                    ],
                }
            ],
            events=[{"id": "anchor", "type": "touch"}],
            e2o=[{"source": "anchor", "target": "blank_then_open"}],
        )
        changes = log.con.table(OBJECT_CHANGES_TABLE)
        assert values(object_values(changes, "first"), "status") == {
            "blank_then_open": "open"
        }

    def test_initial_is_the_value_from_the_start(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        changes = log.con.table(OBJECT_CHANGES_TABLE)
        assert values(object_values(changes, "initial"), "status") == {
            "opened_then_paid": "open",
            "opened_later": None,
        }

    def test_last_is_the_latest_value(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        changes = log.con.table(OBJECT_CHANGES_TABLE)
        assert values(object_values(changes, "last"), "status") == {
            "opened_then_paid": "paid",
            "opened_later": "open",
        }

    def test_a_timestamp_gives_the_latest_value_up_to_it(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        changes = log.con.table(OBJECT_CHANGES_TABLE)
        assert values(object_values(changes, datetime(2024, 1, 20)), "status") == {
            "opened_then_paid": "open",
            "opened_later": "open",
        }

    def test_a_change_at_the_timestamp_counts(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        changes = log.con.table(OBJECT_CHANGES_TABLE)
        assert values(object_values(changes, datetime(2024, 2, 1)), "status") == {
            "opened_then_paid": "paid",
            "opened_later": "open",
        }

    def test_a_timestamp_before_the_first_change_gives_null(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        changes = log.con.table(OBJECT_CHANGES_TABLE)
        assert values(object_values(changes, datetime(2024, 1, 10)), "status") == {
            "opened_then_paid": "open",
            "opened_later": None,
        }

    def test_every_attribute_gets_a_column(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        result = object_values(log.con.table(OBJECT_CHANGES_TABLE), "last")
        assert result.columns == [OID_COL, "status", "price"]
        assert values(result, "price") == {
            "opened_then_paid": 10.0,
            "opened_later": None,
        }

    def test_result_can_be_used_as_sql(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        query = object_values(log.con.table(OBJECT_CHANGES_TABLE), "last").sql_query()
        assert dict(
            log.sql(f"SELECT {ident(OID_COL)}, status FROM ({query})").fetchall()
        ) == {
            "opened_then_paid": "paid",
            "opened_later": "open",
        }


class TestStacking:
    def test_steps_stack_in_either_order(self, make_log: MakeLog):
        log = make_log(**ORDERS_AND_ITEMS)
        changes = log.con.table(OBJECT_CHANGES_TABLE)
        orders = of_types(log.con.table(OBJECTS_TABLE), ["order"])
        objects_first = of_attributes(of_objects(changes, orders), ["price"])
        attributes_first = of_objects(of_attributes(changes, ["price"]), orders)
        assert (
            changed(objects_first) == changed(attributes_first) == {("order", "price")}
        )

    def test_filtered_changes_feed_object_values(self, make_log: MakeLog):
        log = make_log(**ORDERS_AND_ITEMS)
        orders = of_attributes(
            of_objects(
                log.con.table(OBJECT_CHANGES_TABLE),
                of_types(log.con.table(OBJECTS_TABLE), ["order"]),
            ),
            ["status"],
        )
        result = object_values(orders, datetime(2024, 1, 1))
        assert result.columns == [OID_COL, "status"]
        assert dict(result.fetchall()) == {"order": "open"}
