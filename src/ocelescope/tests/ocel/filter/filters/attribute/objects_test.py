from __future__ import annotations

import pytest
from ocel_testing import LogData, MakeLog, ObjectRow, object_ids
from ocelescope.ocel.filter import (
    ObjectAttributeCondition,
    ObjectAttributeFilter,
    ObjectValue,
    RangeCondition,
    ValuesCondition,
)
from pydantic import ValidationError


def _objects(*objects: ObjectRow) -> LogData:
    return {
        "objects": objects,
        "events": [{"id": "anchor", "type": "touch"}],
        "e2o": [{"source": "anchor", "target": row["id"]} for row in objects],
    }


STATUSES = _objects(
    {
        "id": "opened_then_paid",
        "type": "order",
        "attributes": [
            {"name": "status", "value": "open"},
            {"name": "status", "value": "paid", "time": "2024-02-01"},
        ],
    },
    {
        "id": "paid_from_start",
        "type": "order",
        "attributes": [{"name": "status", "value": "paid"}],
    },
    {
        "id": "opened_later",
        "type": "order",
        "attributes": [{"name": "status", "value": "open", "time": "2024-01-15"}],
    },
    {"id": "without_status", "type": "order"},
)


def _status(values: list[str | int | float], **condition) -> ObjectAttributeFilter:
    return ObjectAttributeFilter(
        conditions={
            "status": ObjectAttributeCondition(
                condition=ValuesCondition(values=values), null="exclude", **condition
            )
        }
    )


class TestObjectValueValidation:
    def test_at_requires_a_timestamp(self):
        with pytest.raises(ValidationError):
            ObjectValue(kind="at")

    def test_other_kinds_refuse_a_timestamp(self):
        with pytest.raises(ValidationError):
            ObjectValue(kind="last", timestamp="2024-01-01T00:00:00")


class TestObjectValue:
    def test_first_value_is_the_default(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        with log.filter([_status(["open"])]) as filtered:
            assert object_ids(filtered) == {"opened_then_paid", "opened_later"}

    def test_initial_value_is_the_one_from_the_start(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        with log.filter(
            [_status(["open"], value=ObjectValue(kind="initial"))]
        ) as filtered:
            assert object_ids(filtered) == {"opened_then_paid"}

    def test_last_value_is_the_latest(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        with log.filter(
            [_status(["paid"], value=ObjectValue(kind="last"))]
        ) as filtered:
            assert object_ids(filtered) == {"opened_then_paid", "paid_from_start"}

    def test_value_at_is_the_one_held_at_that_time(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        with log.filter(
            [
                _status(
                    ["open"],
                    value=ObjectValue(kind="at", timestamp="2024-01-20T00:00:00"),
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"opened_then_paid", "opened_later"}

    def test_value_at_before_the_first_change_is_missing(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        with log.filter(
            [
                _status(
                    ["open"],
                    value=ObjectValue(kind="at", timestamp="2024-01-10T00:00:00"),
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"opened_then_paid"}


class TestFilter:
    def test_objects_without_the_attribute_are_kept_by_default(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        with log.filter(
            [
                ObjectAttributeFilter(
                    conditions={
                        "status": ObjectAttributeCondition(
                            condition=ValuesCondition(values=["paid"])
                        )
                    }
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"paid_from_start", "without_status"}

    def test_exclude_drops_the_matching_objects(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        with log.filter(
            [
                ObjectAttributeFilter(
                    conditions={
                        "status": ObjectAttributeCondition(
                            condition=ValuesCondition(values=["open"]), null="exclude"
                        )
                    },
                    mode="exclude",
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"paid_from_start", "without_status"}

    def test_every_condition_has_to_match(self, make_log: MakeLog):
        log = make_log(
            **_objects(
                {
                    "id": "big_paid",
                    "type": "order",
                    "attributes": {"status": "paid", "price": 50.0},
                },
                {
                    "id": "small_paid",
                    "type": "order",
                    "attributes": {"status": "paid", "price": 5.0},
                },
            )
        )
        with log.filter(
            [
                ObjectAttributeFilter(
                    conditions={
                        "status": ObjectAttributeCondition(
                            condition=ValuesCondition(values=["paid"])
                        ),
                        "price": ObjectAttributeCondition(
                            condition=RangeCondition(range=(10, None))
                        ),
                    }
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"big_paid"}

    def test_no_conditions_keep_every_object(self, make_log: MakeLog):
        log = make_log(**STATUSES)
        with log.filter([ObjectAttributeFilter(conditions={})]) as filtered:
            assert object_ids(filtered) == {
                "opened_then_paid",
                "paid_from_start",
                "opened_later",
                "without_status",
            }

    def test_target_leaves_other_types_untouched(self, make_log: MakeLog):
        log = make_log(
            **_objects(
                {"id": "open_order", "type": "order", "attributes": {"status": "open"}},
                {
                    "id": "open_ticket",
                    "type": "ticket",
                    "attributes": {"status": "open"},
                },
            )
        )
        with log.filter(
            [
                ObjectAttributeFilter(
                    target=["order"],
                    conditions={
                        "status": ObjectAttributeCondition(
                            condition=ValuesCondition(values=["paid"])
                        )
                    },
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"open_ticket"}
