from __future__ import annotations

import pytest
from ocel_testing import (
    KeepIdsFilter,
    LogData,
    MakeLog,
    Mode,
    Queryable,
    event_ids,
    object_ids,
)
from ocelescope.ocel.constants.tables import EVENTS_TABLE, OBJECTS_TABLE
from pydantic import ValidationError

from ocelescope import EventTypeFrequencyFilter, ObjectTypeFrequencyFilter

COUNTS = {"place": 5, "pick": 3, "pay": 1, "cancel": 1}
ALL = set(COUNTS)


def _ids(counts: dict[str, int]) -> list[tuple[str, str]]:
    return [
        (f"{kind}-{n}", kind) for kind, count in counts.items() for n in range(count)
    ]


def _activity_log(counts: dict[str, int]) -> LogData:
    events = _ids(counts)
    return {
        "objects": [{"id": "o1", "type": "order"}],
        "events": [{"id": id, "type": kind} for id, kind in events],
        "e2o": [{"source": id, "target": "o1"} for id, _ in events],
    }


def _object_type_log(counts: dict[str, int]) -> LogData:
    objects = _ids(counts)
    return {
        "objects": [{"id": id, "type": kind} for id, kind in objects],
        "events": [{"id": f"e-{id}", "type": "touch"} for id, _ in objects],
        "e2o": [{"source": f"e-{id}", "target": id} for id, _ in objects],
    }


def kinds(ids: set[str]) -> set[str]:
    return {id.split("-")[0] for id in ids}


def kept_activities(filtered: Queryable) -> set[str]:
    return kinds(event_ids(filtered))


def kept_object_types(filtered: Queryable) -> set[str]:
    return kinds(object_ids(filtered))


INCLUDE = [
    (0.0, ALL),
    (0.1, ALL),
    (0.15, {"place", "pick"}),
    (0.3, {"place", "pick"}),
    (0.31, {"place"}),
    (0.5, {"place"}),
    (0.51, set()),
    (1.0, set()),
]

EXCLUDE = [
    (0.0, set()),
    (0.1, set()),
    (0.15, {"pay", "cancel"}),
    (0.3, {"pay", "cancel"}),
    (0.31, {"pick", "pay", "cancel"}),
    (1.0, ALL),
]


@pytest.mark.parametrize(
    "filter_type", [EventTypeFrequencyFilter, ObjectTypeFrequencyFilter]
)
@pytest.mark.parametrize("threshold", [-0.1, 1.1])
def test_threshold_must_be_a_share(
    filter_type: type[EventTypeFrequencyFilter | ObjectTypeFrequencyFilter],
    threshold: float,
):
    with pytest.raises(ValidationError):
        filter_type(threshold=threshold)


class TestEventTypeFrequencyFilter:
    @pytest.mark.parametrize(("threshold", "expected"), INCLUDE)
    def test_include_keeps_activities_at_or_above_threshold(
        self, make_log: MakeLog, threshold: float, expected: set[str]
    ):
        log = make_log(**_activity_log(COUNTS))
        with log.filter([EventTypeFrequencyFilter(threshold=threshold)]) as filtered:
            assert kept_activities(filtered) == expected

    @pytest.mark.parametrize(("threshold", "expected"), EXCLUDE)
    def test_exclude_keeps_activities_below_threshold(
        self, make_log: MakeLog, threshold: float, expected: set[str]
    ):
        log = make_log(**_activity_log(COUNTS))
        with log.filter(
            [EventTypeFrequencyFilter(threshold=threshold, mode="exclude")]
        ) as filtered:
            assert kept_activities(filtered) == expected

    def test_defaults_keep_everything(self, make_log: MakeLog):
        log = make_log(**_activity_log(COUNTS))
        with log.filter([EventTypeFrequencyFilter()]) as filtered:
            assert kept_activities(filtered) == ALL

    @pytest.mark.parametrize(
        ("mode", "expected"),
        [("include", {"place", "pick"}), ("exclude", set())],
    )
    def test_tied_activities_at_threshold_share_one_fate(
        self, make_log: MakeLog, mode: Mode, expected: set[str]
    ):
        log = make_log(**_activity_log({"place": 2, "pick": 2}))
        with log.filter(
            [EventTypeFrequencyFilter(threshold=0.5, mode=mode)]
        ) as filtered:
            assert kept_activities(filtered) == expected

    def test_shares_count_only_events_kept_by_earlier_filters(self, make_log: MakeLog):
        log = make_log(**_activity_log(COUNTS))
        with log.filter(
            [
                KeepIdsFilter(
                    table=EVENTS_TABLE, ids={"place-0", "pick-0", "pick-1", "pick-2"}
                ),
                EventTypeFrequencyFilter(threshold=0.5),
            ]
        ) as filtered:
            assert kept_activities(filtered) == {"pick"}

    def test_shares_ignore_events_cleaning_will_drop(self, make_log: MakeLog):
        log = make_log(
            objects=[{"id": "o1", "type": "order"}],
            events=[
                {"id": "place-0", "type": "place"},
                {"id": "orphan-0", "type": "orphan"},
                {"id": "orphan-1", "type": "orphan"},
                {"id": "orphan-2", "type": "orphan"},
            ],
            e2o=[{"source": "place-0", "target": "o1"}],
        )
        with log.filter([EventTypeFrequencyFilter(threshold=1.0)]) as filtered:
            assert kept_activities(filtered) == {"place"}


class TestObjectTypeFrequencyFilter:
    @pytest.mark.parametrize(("threshold", "expected"), INCLUDE)
    def test_include_keeps_types_at_or_above_threshold(
        self, make_log: MakeLog, threshold: float, expected: set[str]
    ):
        log = make_log(**_object_type_log(COUNTS))
        with log.filter([ObjectTypeFrequencyFilter(threshold=threshold)]) as filtered:
            assert kept_object_types(filtered) == expected

    @pytest.mark.parametrize(("threshold", "expected"), EXCLUDE)
    def test_exclude_keeps_types_below_threshold(
        self, make_log: MakeLog, threshold: float, expected: set[str]
    ):
        log = make_log(**_object_type_log(COUNTS))
        with log.filter(
            [ObjectTypeFrequencyFilter(threshold=threshold, mode="exclude")]
        ) as filtered:
            assert kept_object_types(filtered) == expected

    def test_defaults_keep_everything(self, make_log: MakeLog):
        log = make_log(**_object_type_log(COUNTS))
        with log.filter([ObjectTypeFrequencyFilter()]) as filtered:
            assert kept_object_types(filtered) == ALL

    @pytest.mark.parametrize(
        ("mode", "expected"),
        [("include", {"place", "pick"}), ("exclude", set())],
    )
    def test_tied_types_at_threshold_share_one_fate(
        self, make_log: MakeLog, mode: Mode, expected: set[str]
    ):
        log = make_log(**_object_type_log({"place": 2, "pick": 2}))
        with log.filter(
            [ObjectTypeFrequencyFilter(threshold=0.5, mode=mode)]
        ) as filtered:
            assert kept_object_types(filtered) == expected

    def test_shares_count_only_objects_kept_by_earlier_filters(self, make_log: MakeLog):
        log = make_log(**_object_type_log(COUNTS))
        with log.filter(
            [
                KeepIdsFilter(
                    table=OBJECTS_TABLE, ids={"place-0", "pick-0", "pick-1", "pick-2"}
                ),
                ObjectTypeFrequencyFilter(threshold=0.5),
            ]
        ) as filtered:
            assert kept_object_types(filtered) == {"pick"}

    def test_shares_ignore_objects_cleaning_will_drop(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "place-0", "type": "place"},
                {"id": "orphan-0", "type": "orphan"},
                {"id": "orphan-1", "type": "orphan"},
                {"id": "orphan-2", "type": "orphan"},
            ],
            events=[{"id": "e1", "type": "touch"}],
            e2o=[{"source": "e1", "target": "place-0"}],
        )
        with log.filter([ObjectTypeFrequencyFilter(threshold=1.0)]) as filtered:
            assert kept_object_types(filtered) == {"place"}
