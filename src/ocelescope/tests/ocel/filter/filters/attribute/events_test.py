from __future__ import annotations

from datetime import datetime

from ocel_testing import EventRow, LogData, MakeLog, event_ids
from ocelescope.ocel.filter import (
    EventAttributeCondition,
    EventAttributeFilter,
    PatternCondition,
    RangeCondition,
    TimeRangeCondition,
    ValuesCondition,
)


def _events(*events: EventRow) -> LogData:
    return {
        "objects": [{"id": "order", "type": "order"}],
        "events": events,
        "e2o": [{"source": event["id"], "target": "order"} for event in events],
    }


CHEAP_AND_PRICEY = _events(
    {
        "id": "cheap",
        "type": "place",
        "attributes": {"price": 5.0, "channel": "web", "due": datetime(2024, 1, 5)},
    },
    {
        "id": "pricey",
        "type": "place",
        "attributes": {"price": 50.0, "channel": "shop", "due": datetime(2024, 3, 1)},
    },
)

NOTES = _events(
    {"id": "with_note", "type": "place", "attributes": {"note": "urgent"}},
    {"id": "blank_note", "type": "place", "attributes": {"note": ""}},
    {"id": "without_note", "type": "place"},
)


class TestConditions:
    def test_range_keeps_values_within_it(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "price": EventAttributeCondition(
                            condition=RangeCondition(range=(10, None))
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"pricey"}

    def test_range_bounds_are_inclusive(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "price": EventAttributeCondition(
                            condition=RangeCondition(range=(5, 5))
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"cheap"}

    def test_range_on_text_matches_nothing(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "channel": EventAttributeCondition(
                            condition=RangeCondition(range=(0, None))
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == set()

    def test_time_range_keeps_timestamps_within_it(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "due": EventAttributeCondition(
                            condition=TimeRangeCondition(
                                range=("2024-02-01T00:00:00", None)
                            )
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"pricey"}

    def test_values_match_text(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "channel": EventAttributeCondition(
                            condition=ValuesCondition(values=["web"])
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"cheap"}

    def test_values_match_numbers(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "price": EventAttributeCondition(
                            condition=ValuesCondition(values=[50])
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"pricey"}

    def test_no_values_match_nothing(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "channel": EventAttributeCondition(
                            condition=ValuesCondition(values=[])
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == set()

    def test_pattern_matches_a_regex(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "channel": EventAttributeCondition(
                            condition=PatternCondition(regex="^sh")
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"pricey"}

    def test_negate_inverts_the_condition(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "price": EventAttributeCondition(
                            condition=RangeCondition(range=(10, None)), negate=True
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"cheap"}

    def test_every_condition_has_to_match(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "price": EventAttributeCondition(
                            condition=RangeCondition(range=(10, None))
                        ),
                        "channel": EventAttributeCondition(
                            condition=ValuesCondition(values=["web"])
                        ),
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == set()


class TestMissingValues:
    def test_missing_and_empty_values_are_kept_by_default(self, make_log: MakeLog):
        log = make_log(**NOTES)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "note": EventAttributeCondition(
                            condition=ValuesCondition(values=["other"])
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"blank_note", "without_note"}

    def test_null_exclude_drops_missing_and_empty_values(self, make_log: MakeLog):
        log = make_log(**NOTES)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={"note": EventAttributeCondition(null="exclude")}
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"with_note"}

    def test_negate_does_not_turn_missing_values_into_matches(self, make_log: MakeLog):
        log = make_log(**NOTES)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "note": EventAttributeCondition(
                            condition=ValuesCondition(values=["urgent"]),
                            negate=True,
                            null="exclude",
                        )
                    }
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == set()


class TestFilter:
    def test_exclude_drops_the_matching_events(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "price": EventAttributeCondition(
                            condition=RangeCondition(range=(10, None))
                        )
                    },
                    mode="exclude",
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"cheap"}

    def test_exclude_also_drops_missing_values_kept_by_null_include(
        self, make_log: MakeLog
    ):
        log = make_log(**NOTES)
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "note": EventAttributeCondition(
                            condition=ValuesCondition(values=["other"])
                        )
                    },
                    mode="exclude",
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"with_note"}

    def test_no_conditions_keep_every_event(self, make_log: MakeLog):
        log = make_log(**CHEAP_AND_PRICEY)
        with log.filter([EventAttributeFilter(conditions={})]) as filtered:
            assert event_ids(filtered) == {"cheap", "pricey"}

    def test_target_leaves_other_activities_untouched(self, make_log: MakeLog):
        log = make_log(
            **_events(
                {"id": "cheap_place", "type": "place", "attributes": {"price": 5.0}},
                {"id": "cheap_payment", "type": "pay", "attributes": {"price": 5.0}},
            )
        )
        with log.filter(
            [
                EventAttributeFilter(
                    target=["place"],
                    conditions={
                        "price": EventAttributeCondition(
                            condition=RangeCondition(range=(10, None))
                        )
                    },
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"cheap_payment"}

    def test_without_target_every_activity_is_filtered(self, make_log: MakeLog):
        log = make_log(
            **_events(
                {"id": "cheap_place", "type": "place", "attributes": {"price": 5.0}},
                {"id": "cheap_payment", "type": "pay", "attributes": {"price": 5.0}},
            )
        )
        with log.filter(
            [
                EventAttributeFilter(
                    conditions={
                        "price": EventAttributeCondition(
                            condition=RangeCondition(range=(10, None))
                        )
                    },
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == set()
