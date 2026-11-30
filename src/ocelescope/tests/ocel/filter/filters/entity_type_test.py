from __future__ import annotations

import pytest
from ocel_testing import (
    LogData,
    MakeLog,
    e2o_pairs,
    event_ids,
    o2o_pairs,
    object_ids,
    snapshot,
)

from ocelescope import ActivityFilter, EventTypeFilter, ObjectTypeFilter

ACTIVITIES: LogData = {
    "objects": [{"id": "o1", "type": "order"}],
    "events": [
        {"id": "e1", "type": "a1"},
        {"id": "e2", "type": "a2"},
        {"id": "e3", "type": "a3"},
    ],
    "e2o": [
        {"source": "e1", "target": "o1"},
        {"source": "e2", "target": "o1"},
        {"source": "e3", "target": "o1"},
    ],
}

OBJECT_TYPES: LogData = {
    "objects": [
        {"id": "o1", "type": "order"},
        {"id": "i1", "type": "item"},
        {"id": "c1", "type": "customer"},
    ],
    "events": [
        {"id": "e1", "type": "place"},
        {"id": "e2", "type": "pick"},
        {"id": "e3", "type": "register"},
    ],
    "e2o": [
        {"source": "e1", "target": "o1"},
        {"source": "e2", "target": "i1"},
        {"source": "e3", "target": "c1"},
    ],
}


class TestActivityFilter:
    def test_include_keeps_only_the_given_activities(self, make_log: MakeLog):
        log = make_log(**ACTIVITIES)
        with log.filter(
            [ActivityFilter(activities=["a1", "a3"], mode="include")]
        ) as filtered:
            assert event_ids(filtered) == {"e1", "e3"}

    def test_exclude_drops_the_given_activities(self, make_log: MakeLog):
        log = make_log(**ACTIVITIES)
        with log.filter(
            [ActivityFilter(activities=["a1", "a3"], mode="exclude")]
        ) as filtered:
            assert event_ids(filtered) == {"e2"}

    def test_mode_defaults_to_include(self, make_log: MakeLog):
        log = make_log(**ACTIVITIES)
        with log.filter([ActivityFilter(activities=["a1"])]) as filtered:
            assert event_ids(filtered) == {"e1"}

    @pytest.mark.parametrize(
        ("mode", "expected"),
        [("include", set()), ("exclude", {"e1", "e2", "e3"})],
        ids=["include-keeps-none", "exclude-keeps-all"],
    )
    def test_unknown_activity(self, make_log: MakeLog, mode, expected):
        log = make_log(**ACTIVITIES)
        with log.filter(
            [ActivityFilter(activities=["missing"], mode=mode)]
        ) as filtered:
            assert event_ids(filtered) == expected

    def test_objects_only_related_to_dropped_events_are_removed(
        self, make_log: MakeLog
    ):
        log = make_log(
            objects=[{"id": "o1", "type": "order"}, {"id": "o2", "type": "order"}],
            events=[{"id": "e1", "type": "a1"}, {"id": "e2", "type": "a2"}],
            e2o=[{"source": "e1", "target": "o1"}, {"source": "e2", "target": "o2"}],
        )
        with log.filter(
            [ActivityFilter(activities=["a1"], mode="include")]
        ) as filtered:
            assert object_ids(filtered) == {"o1"}
            assert e2o_pairs(filtered) == {("e1", "o1")}

    def test_source_log_is_unchanged(self, make_log: MakeLog):
        log = make_log(**ACTIVITIES)
        before = snapshot(log)
        with log.filter([ActivityFilter(activities=["a1"])]):
            assert snapshot(log) == before


class TestEventTypeFilter:
    @pytest.mark.parametrize("mode", ["include", "exclude"])
    def test_returns_the_equivalent_activity_filter(self, mode):
        with pytest.deprecated_call():
            result = EventTypeFilter(event_types=["a1", "a3"], mode=mode)
        assert result == ActivityFilter(activities=["a1", "a3"], mode=mode)

    def test_mode_defaults_to_exclude(self):
        with pytest.deprecated_call():
            result = EventTypeFilter(event_types=["a1"])
        assert result == ActivityFilter(activities=["a1"], mode="exclude")


class TestObjectTypeFilter:
    def test_include_keeps_only_the_given_types(self, make_log: MakeLog):
        log = make_log(**OBJECT_TYPES)
        with log.filter(
            [ObjectTypeFilter(object_types=["order", "customer"], mode="include")]
        ) as filtered:
            assert object_ids(filtered) == {"o1", "c1"}

    def test_exclude_drops_the_given_types(self, make_log: MakeLog):
        log = make_log(**OBJECT_TYPES)
        with log.filter(
            [ObjectTypeFilter(object_types=["order", "customer"], mode="exclude")]
        ) as filtered:
            assert object_ids(filtered) == {"i1"}

    def test_mode_defaults_to_exclude(self, make_log: MakeLog):
        log = make_log(**OBJECT_TYPES)
        with log.filter([ObjectTypeFilter(object_types=["item"])]) as filtered:
            assert object_ids(filtered) == {"o1", "c1"}

    @pytest.mark.parametrize(
        ("mode", "expected"),
        [("include", set()), ("exclude", {"o1", "i1", "c1"})],
        ids=["include-keeps-none", "exclude-keeps-all"],
    )
    def test_unknown_type(self, make_log: MakeLog, mode, expected):
        log = make_log(**OBJECT_TYPES)
        with log.filter(
            [ObjectTypeFilter(object_types=["missing"], mode=mode)]
        ) as filtered:
            assert object_ids(filtered) == expected

    def test_events_only_related_to_dropped_objects_are_removed(
        self, make_log: MakeLog
    ):
        log = make_log(**OBJECT_TYPES)
        with log.filter([ObjectTypeFilter(object_types=["item"])]) as filtered:
            assert event_ids(filtered) == {"e1", "e3"}

    def test_events_related_to_a_kept_object_stay(self, make_log: MakeLog):
        log = make_log(
            objects=[{"id": "o1", "type": "order"}, {"id": "i1", "type": "item"}],
            events=[{"id": "e1", "type": "place"}],
            e2o=[{"source": "e1", "target": "o1"}, {"source": "e1", "target": "i1"}],
        )
        with log.filter([ObjectTypeFilter(object_types=["item"])]) as filtered:
            assert event_ids(filtered) == {"e1"}
            assert e2o_pairs(filtered) == {("e1", "o1")}

    def test_o2o_to_a_dropped_object_is_removed(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "o1", "type": "order"},
                {"id": "i1", "type": "item"},
                {"id": "c1", "type": "customer"},
            ],
            events=[{"id": "e1", "type": "place"}],
            e2o=[{"source": "e1", "target": "o1"}, {"source": "e1", "target": "c1"}],
            o2o=[{"source": "o1", "target": "i1"}, {"source": "c1", "target": "o1"}],
        )
        with log.filter([ObjectTypeFilter(object_types=["item"])]) as filtered:
            assert o2o_pairs(filtered) == {("c1", "o1")}

    def test_source_log_is_unchanged(self, make_log: MakeLog):
        log = make_log(**OBJECT_TYPES)
        before = snapshot(log)
        with log.filter([ObjectTypeFilter(object_types=["item"])]):
            assert snapshot(log) == before
