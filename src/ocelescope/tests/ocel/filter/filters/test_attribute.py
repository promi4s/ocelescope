from __future__ import annotations

from datetime import datetime
from typing import Literal

import pytest
from ocel_testing import KeepIdsFilter, LogData, MakeLog, event_ids, object_ids
from ocelescope.ocel.constants.tables import OBJECTS_TABLE
from ocelescope.ocel.filter import (
    AttributeCondition,
    ObjectAttributeCondition,
    PatternCondition,
    RangeCondition,
    TimeRangeCondition,
    ValuesCondition,
)
from ocelescope.ocel.filter.filters.attribute import Condition
from ocelescope.ocel.sql.object_changes import ValueAt

from ocelescope import EventAttributeFilter, ObjectAttributeFilter

PLACES_BY_PRICE: LogData = {
    "events": [
        {"id": "cheap", "type": "place", "attributes": {"price": 5, "tier": "low"}},
        {"id": "mid", "type": "place", "attributes": {"price": 50, "tier": "mid"}},
        {
            "id": "pricey",
            "type": "place",
            "attributes": {"price": 500, "tier": "high"},
        },
        {"id": "unpriced", "type": "place"},
        {"id": "blank_tier", "type": "place", "attributes": {"tier": ""}},
        {"id": "ship", "type": "ship", "attributes": {"price": 1000}},
    ],
    "objects": [{"id": "customer", "type": "customer"}],
    "e2o": [
        {"source": "cheap", "target": "customer"},
        {"source": "mid", "target": "customer"},
        {"source": "pricey", "target": "customer"},
        {"source": "unpriced", "target": "customer"},
        {"source": "blank_tier", "target": "customer"},
        {"source": "ship", "target": "customer"},
    ],
}

PLACES_BY_DUE: LogData = {
    "events": [
        {
            "id": "due_jan",
            "type": "place",
            "attributes": {"due": datetime(2024, 1, 15)},
        },
        {
            "id": "due_feb",
            "type": "place",
            "attributes": {"due": datetime(2024, 2, 15)},
        },
        {
            "id": "due_mar",
            "type": "place",
            "attributes": {"due": datetime(2024, 3, 15)},
        },
    ],
    "objects": [{"id": "customer", "type": "customer"}],
    "e2o": [
        {"source": "due_jan", "target": "customer"},
        {"source": "due_feb", "target": "customer"},
        {"source": "due_mar", "target": "customer"},
    ],
}

ORDERS_BY_STATUS: LogData = {
    "objects": [
        {
            "id": "opened_then_closed",
            "type": "order",
            "attributes": [
                {"name": "status", "value": "draft"},
                {"name": "status", "value": "open", "time": "2024-01-10"},
                {"name": "status", "value": "closed", "time": "2024-02-10"},
            ],
        },
        {
            "id": "opened_later",
            "type": "order",
            "attributes": [{"name": "status", "value": "open", "time": "2024-03-10"}],
        },
        {"id": "always_draft", "type": "order", "attributes": {"status": "draft"}},
        {"id": "no_status", "type": "order"},
        {"id": "closed_item", "type": "item", "attributes": {"status": "closed"}},
    ],
    "events": [{"id": "touch", "type": "touch"}],
    "e2o": [
        {"source": "touch", "target": "opened_then_closed"},
        {"source": "touch", "target": "opened_later"},
        {"source": "touch", "target": "always_draft"},
        {"source": "touch", "target": "no_status"},
        {"source": "touch", "target": "closed_item"},
    ],
}


def place(attribute: str, condition: AttributeCondition) -> EventAttributeFilter:
    return EventAttributeFilter(target=["place"], conditions={attribute: condition})


def order_status(
    condition: Condition,
    value_at: ValueAt | datetime,
    null: Literal["exclude", "include"] = "exclude",
) -> ObjectAttributeFilter:
    return ObjectAttributeFilter(
        target=["order"],
        conditions={
            "status": ObjectAttributeCondition(
                condition=condition, value_at=value_at, null=null
            )
        },
    )


class TestEventAttributeFilter:
    @pytest.mark.parametrize(
        ("condition", "expected"),
        [
            (RangeCondition(range=(10, 100)), {"mid"}),
            (RangeCondition(range=(None, 50)), {"cheap", "mid"}),
            (RangeCondition(range=(50, None)), {"mid", "pricey"}),
            (RangeCondition(range=(50, 50)), {"mid"}),
            (ValuesCondition(values=[5, 500]), {"cheap", "pricey"}),
            (ValuesCondition(values=[]), set()),
        ],
    )
    def test_price_condition_keeps_matching_places(
        self, make_log: MakeLog, condition: Condition, expected: set[str]
    ):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [
                place(
                    "price",
                    AttributeCondition(condition=condition, null="exclude"),
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == expected | {"ship"}

    @pytest.mark.parametrize(
        ("condition", "expected"),
        [
            (ValuesCondition(values=["low", "high"]), {"cheap", "pricey"}),
            (PatternCondition(regex="^(m|h)"), {"mid", "pricey"}),
            (RangeCondition(range=(0, None)), set()),
        ],
    )
    def test_text_condition_keeps_matching_places(
        self, make_log: MakeLog, condition: Condition, expected: set[str]
    ):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [place("tier", AttributeCondition(condition=condition, null="exclude"))]
        ) as filtered:
            assert event_ids(filtered) == expected | {"ship"}

    def test_time_range_condition_keeps_places_due_in_range(self, make_log: MakeLog):
        log = make_log(**PLACES_BY_DUE)
        with log.filter(
            [
                place(
                    "due",
                    AttributeCondition(
                        condition=TimeRangeCondition(
                            range=("2024-02-01T00:00:00", "2024-03-01T00:00:00")
                        )
                    ),
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"due_feb"}

    def test_null_include_keeps_places_without_the_attribute(self, make_log: MakeLog):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [
                place(
                    "price",
                    AttributeCondition(condition=RangeCondition(range=(10, 100))),
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"mid", "unpriced", "blank_tier", "ship"}

    def test_empty_string_counts_as_missing(self, make_log: MakeLog):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [place("tier", AttributeCondition(null="exclude"))]
        ) as filtered:
            assert event_ids(filtered) == {"cheap", "mid", "pricey", "ship"}

    def test_negate_keeps_present_values_failing_the_condition(self, make_log: MakeLog):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [
                place(
                    "price",
                    AttributeCondition(
                        condition=RangeCondition(range=(10, 100)),
                        negate=True,
                        null="exclude",
                    ),
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"cheap", "pricey", "ship"}

    def test_without_target_every_activity_is_filtered(self, make_log: MakeLog):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "price": AttributeCondition(
                            condition=RangeCondition(range=(100, None)),
                            null="exclude",
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"pricey", "ship"}

    def test_conditions_on_several_attributes_must_all_hold(self, make_log: MakeLog):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [
                EventAttributeFilter(
                    target=["place"],
                    conditions={
                        "price": AttributeCondition(
                            condition=RangeCondition(range=(10, None)),
                            null="exclude",
                        ),
                        "tier": AttributeCondition(
                            condition=ValuesCondition(values=["mid", "low"]),
                            null="exclude",
                        ),
                    },
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"mid", "ship"}

    def test_exclude_drops_the_targeted_places_that_match(self, make_log: MakeLog):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [
                EventAttributeFilter(
                    target=["place"],
                    conditions={
                        "price": AttributeCondition(
                            condition=RangeCondition(range=(10, 100)),
                            null="exclude",
                        )
                    },
                    mode="exclude",
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {
                "cheap",
                "pricey",
                "unpriced",
                "blank_tier",
                "ship",
            }

    def test_exclude_also_drops_missing_values_kept_by_null_include(
        self, make_log: MakeLog
    ):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [
                EventAttributeFilter(
                    target=["place"],
                    conditions={
                        "price": AttributeCondition(
                            condition=RangeCondition(range=(10, 100))
                        )
                    },
                    mode="exclude",
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"cheap", "pricey", "ship"}

    def test_no_conditions_keeps_everything(self, make_log: MakeLog):
        log = make_log(**PLACES_BY_PRICE)
        with log.filter(
            [EventAttributeFilter(target=["place"], conditions={})]
        ) as filtered:
            assert event_ids(filtered) == {
                "cheap",
                "mid",
                "pricey",
                "unpriced",
                "blank_tier",
                "ship",
            }


class TestObjectAttributeFilter:
    @pytest.mark.parametrize(
        ("value_at", "expected"),
        [
            ("initial", {"opened_then_closed", "always_draft"}),
            ("first", {"opened_then_closed", "always_draft"}),
            ("last", {"always_draft"}),
            (datetime(2024, 1, 20), {"always_draft"}),
            (datetime(2024, 1, 1), {"opened_then_closed", "always_draft"}),
        ],
    )
    def test_value_at_picks_the_value_the_condition_sees(
        self, make_log: MakeLog, value_at: ValueAt | datetime, expected: set[str]
    ):
        log = make_log(**ORDERS_BY_STATUS)
        with log.filter(
            [order_status(ValuesCondition(values=["draft"]), value_at)]
        ) as filtered:
            assert object_ids(filtered) == expected | {"closed_item"}

    def test_value_at_before_any_change_is_missing(self, make_log: MakeLog):
        log = make_log(**ORDERS_BY_STATUS)
        with log.filter(
            [
                order_status(
                    ValuesCondition(values=["open"]),
                    datetime(2024, 1, 20),
                    null="include",
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {
                "opened_then_closed",
                "opened_later",
                "no_status",
                "closed_item",
            }

    def test_null_include_keeps_objects_without_the_attribute(self, make_log: MakeLog):
        log = make_log(**ORDERS_BY_STATUS)
        with log.filter(
            [order_status(ValuesCondition(values=["closed"]), "last", "include")]
        ) as filtered:
            assert object_ids(filtered) == {
                "opened_then_closed",
                "no_status",
                "closed_item",
            }

    def test_without_target_every_type_is_filtered(self, make_log: MakeLog):
        log = make_log(**ORDERS_BY_STATUS)
        with log.filter(
            [
                ObjectAttributeFilter(
                    conditions={
                        "status": ObjectAttributeCondition(
                            condition=ValuesCondition(values=["closed"]),
                            value_at="last",
                            null="exclude",
                        )
                    }
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"opened_then_closed", "closed_item"}

    def test_exclude_drops_the_targeted_objects_that_match(self, make_log: MakeLog):
        log = make_log(**ORDERS_BY_STATUS)
        with log.filter(
            [
                ObjectAttributeFilter(
                    target=["order"],
                    conditions={
                        "status": ObjectAttributeCondition(
                            condition=ValuesCondition(values=["closed"]),
                            value_at="last",
                            null="exclude",
                        )
                    },
                    mode="exclude",
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {
                "opened_later",
                "always_draft",
                "no_status",
                "closed_item",
            }

    def test_objects_dropped_earlier_stay_dropped(self, make_log: MakeLog):
        log = make_log(**ORDERS_BY_STATUS)
        with log.filter(
            [
                KeepIdsFilter(
                    table=OBJECTS_TABLE, ids={"opened_then_closed", "opened_later"}
                ),
                order_status(ValuesCondition(values=["open"]), "last"),
            ]
        ) as filtered:
            assert object_ids(filtered) == {"opened_later"}
