from __future__ import annotations

import pytest
from ocel_testing import (
    KeepIdsFilter,
    LogData,
    MakeLog,
    Spy,
    e2o_pairs,
    event_ids,
    object_ids,
    snapshot,
)
from ocelescope.ocel.constants.tables import EVENTS_TABLE, OBJECTS_TABLE

ORDERS: LogData = {
    "objects": [
        {"id": "o1", "type": "order"},
        {"id": "o2", "type": "order"},
        {"id": "o3", "type": "order"},
    ],
    "events": [
        {"id": "e1", "type": "place"},
        {"id": "e2", "type": "place"},
        {"id": "e3", "type": "place"},
    ],
    "e2o": [
        {"source": "e1", "target": "o1"},
        {"source": "e2", "target": "o2"},
        {"source": "e3", "target": "o3"},
    ],
}


class TestPipelineOrder:
    def test_empty_pipeline_leaves_a_clean_log_unchanged(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter([]) as filtered:
            assert snapshot(filtered) == snapshot(log)

    def test_each_filter_narrows_what_the_previous_left(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [
                KeepIdsFilter(table=EVENTS_TABLE, ids={"e1", "e2"}),
                KeepIdsFilter(table=EVENTS_TABLE, ids={"e2", "e3"}),
            ]
        ) as filtered:
            assert event_ids(filtered) == {"e2"}

    def test_a_filter_sees_only_what_earlier_filters_kept(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        before, after = Spy(), Spy()
        with log.filter([before, KeepIdsFilter(table=EVENTS_TABLE, ids={"e1"}), after]):
            assert before.events == {"e1", "e2", "e3"}
            assert after.events == {"e1"}


class TestCleanOnceAtEnd:
    def test_later_filters_still_see_orphaned_objects(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        spy = Spy()
        with log.filter([KeepIdsFilter(table=EVENTS_TABLE, ids={"e1"}), spy]):
            assert spy.objects == {"o1", "o2", "o3"}

    def test_later_filters_still_see_orphaned_events(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        spy = Spy()
        with log.filter([KeepIdsFilter(table=OBJECTS_TABLE, ids={"o1"}), spy]):
            assert spy.events == {"e1", "e2", "e3"}

    def test_result_is_cleaned(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter([KeepIdsFilter(table=EVENTS_TABLE, ids={"e1"})]) as filtered:
            assert event_ids(filtered) == {"e1"}
            assert object_ids(filtered) == {"o1"}
            assert e2o_pairs(filtered) == {("e1", "o1")}

    def test_empty_pipeline_still_cleans(self, make_log: MakeLog):
        log = make_log(
            objects=[{"id": "o1", "type": "order"}],
            events=[{"id": "e1", "type": "place"}, {"id": "e2", "type": "place"}],
            e2o=[{"source": "e1", "target": "o1"}],
        )
        with log.filter([]) as filtered:
            assert event_ids(filtered) == {"e1"}


@pytest.mark.parametrize("on_disk", [False, True], ids=["memory", "file"])
class TestResultAndSource:
    def test_source_log_is_unchanged(self, make_log: MakeLog, on_disk: bool):
        log = make_log(**ORDERS, on_disk=on_disk)
        before = snapshot(log)
        with log.filter([KeepIdsFilter(table=EVENTS_TABLE, ids={"e1"})]):
            assert snapshot(log) == before

    def test_result_outlives_the_source(self, make_log: MakeLog, on_disk: bool):
        log = make_log(**ORDERS, on_disk=on_disk)
        with log.filter([KeepIdsFilter(table=EVENTS_TABLE, ids={"e1"})]) as filtered:
            log.close()
            assert event_ids(filtered) == {"e1"}
