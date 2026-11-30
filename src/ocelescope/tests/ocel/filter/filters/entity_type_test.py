from __future__ import annotations

import pytest
from ocel_testing import (
    LogData,
    MakeLog,
    Mode,
    event_ids,
    object_ids,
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
    def test_unknown_activity(self, make_log: MakeLog, mode: Mode, expected: set[str]):
        log = make_log(**ACTIVITIES)
        with log.filter(
            [ActivityFilter(activities=["missing"], mode=mode)]
        ) as filtered:
            assert event_ids(filtered) == expected


class TestEventTypeFilter:
    @pytest.mark.parametrize("mode", ["include", "exclude"])
    def test_returns_the_equivalent_activity_filter(self, mode: Mode):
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
    def test_unknown_type(self, make_log: MakeLog, mode: Mode, expected: set[str]):
        log = make_log(**OBJECT_TYPES)
        with log.filter(
            [ObjectTypeFilter(object_types=["missing"], mode=mode)]
        ) as filtered:
            assert object_ids(filtered) == expected
