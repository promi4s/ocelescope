from __future__ import annotations

import pytest
from ocel_testing import KeepIdsFilter, LogData, MakeLog, event_ids, object_ids
from ocelescope.ocel.constants.tables import EVENTS_TABLE, OBJECTS_TABLE
from pydantic import ValidationError

from ocelescope import EventTypeFilter, OrFilter, TimeFrameFilter

ORDER_LOG: LogData = {
    "objects": [
        {"id": "order", "type": "order"},
        {"id": "item", "type": "item"},
        {"id": "customer", "type": "customer"},
    ],
    "events": [
        {"id": "place", "type": "place", "time": "2024-01-01"},
        {"id": "pick", "type": "pick", "time": "2024-01-02"},
        {"id": "pay", "type": "pay", "time": "2024-01-03"},
    ],
    "e2o": [
        {"source": "place", "target": "order"},
        {"source": "place", "target": "customer"},
        {"source": "pick", "target": "item"},
        {"source": "pick", "target": "order"},
        {"source": "pay", "target": "order"},
    ],
}


class TestOrFilter:
    def test_keeps_events_any_child_keeps(self, make_log: MakeLog):
        log = make_log(**ORDER_LOG)
        with log.filter(
            [
                OrFilter(
                    filters=[
                        KeepIdsFilter(table=EVENTS_TABLE, ids={"place"}),
                        KeepIdsFilter(table=EVENTS_TABLE, ids={"pay"}),
                    ]
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"place", "pay"}

    def test_keeps_objects_any_child_keeps(self, make_log: MakeLog):
        log = make_log(**ORDER_LOG)
        with log.filter(
            [
                OrFilter(
                    filters=[
                        KeepIdsFilter(table=OBJECTS_TABLE, ids={"item"}),
                        KeepIdsFilter(table=OBJECTS_TABLE, ids={"customer"}),
                    ]
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"item", "customer"}

    def test_combines_different_filter_kinds(self, make_log: MakeLog):
        log = make_log(**ORDER_LOG)
        with log.filter(
            [
                OrFilter(
                    filters=[
                        EventTypeFilter(event_types=["place"], mode="include"),
                        TimeFrameFilter(time_range=("2024-01-03", None)),
                    ]
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"place", "pay"}

    def test_a_single_child_acts_like_the_child(self, make_log: MakeLog):
        log = make_log(**ORDER_LOG)
        with log.filter(
            [OrFilter(filters=[KeepIdsFilter(table=EVENTS_TABLE, ids={"pick"})])]
        ) as filtered:
            assert event_ids(filtered) == {"pick"}

    def test_excluding_children_keep_what_any_one_keeps(self, make_log: MakeLog):
        log = make_log(**ORDER_LOG)
        with log.filter(
            [
                OrFilter(
                    filters=[
                        EventTypeFilter(event_types=["place", "pick"]),
                        EventTypeFilter(event_types=["pick", "pay"]),
                    ]
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"place", "pay"}

    def test_a_table_one_child_leaves_alone_is_kept_whole(self, make_log: MakeLog):
        log = make_log(**ORDER_LOG)
        with log.filter(
            [
                OrFilter(
                    filters=[
                        KeepIdsFilter(table=EVENTS_TABLE, ids={"place"}),
                        KeepIdsFilter(table=OBJECTS_TABLE, ids={"item"}),
                    ]
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"place", "pick", "pay"}
            assert object_ids(filtered) == {"order", "item", "customer"}

    def test_does_not_bring_back_what_an_earlier_filter_dropped(
        self, make_log: MakeLog
    ):
        log = make_log(**ORDER_LOG)
        with log.filter(
            [
                KeepIdsFilter(table=EVENTS_TABLE, ids={"place", "pick"}),
                OrFilter(
                    filters=[
                        KeepIdsFilter(table=EVENTS_TABLE, ids={"place"}),
                        KeepIdsFilter(table=EVENTS_TABLE, ids={"pay"}),
                    ]
                ),
            ]
        ) as filtered:
            assert event_ids(filtered) == {"place"}

    def test_later_filters_read_what_it_kept(self, make_log: MakeLog):
        log = make_log(**ORDER_LOG)
        with log.filter(
            [
                OrFilter(
                    filters=[
                        KeepIdsFilter(table=EVENTS_TABLE, ids={"place"}),
                        KeepIdsFilter(table=EVENTS_TABLE, ids={"pay"}),
                    ]
                ),
                KeepIdsFilter(table=EVENTS_TABLE, ids={"pick", "pay"}),
            ]
        ) as filtered:
            assert event_ids(filtered) == {"pay"}

    def test_nests(self, make_log: MakeLog):
        log = make_log(**ORDER_LOG)
        with log.filter(
            [
                OrFilter(
                    filters=[
                        KeepIdsFilter(table=EVENTS_TABLE, ids={"place"}),
                        OrFilter(
                            filters=[
                                KeepIdsFilter(table=EVENTS_TABLE, ids={"pick"}),
                                KeepIdsFilter(table=EVENTS_TABLE, ids={"pay"}),
                            ]
                        ),
                    ]
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"place", "pick", "pay"}

    def test_needs_at_least_one_child(self):
        with pytest.raises(ValidationError):
            OrFilter(filters=[])

    def test_dumps_its_children(self):
        child = KeepIdsFilter(table=EVENTS_TABLE, ids={"place"})
        dumped = OrFilter(filters=[child]).model_dump()
        assert dumped["filters"] == [{"table": EVENTS_TABLE, "ids": {"place"}}]
