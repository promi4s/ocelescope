from __future__ import annotations

import pytest
from ocel_testing import LogData, MakeLog, event_ids

from ocelescope import TimeFrameFilter

TIMED: LogData = {
    "objects": [{"id": "o1", "type": "order"}],
    "events": [
        {"id": "e1", "type": "place", "time": "2024-01-01T10:00:00"},
        {"id": "e2", "type": "pick", "time": "2024-01-02T10:00:00"},
        {"id": "e3", "type": "ship", "time": "2024-01-03T10:00:00"},
    ],
    "e2o": [
        {"source": "e1", "target": "o1"},
        {"source": "e2", "target": "o1"},
        {"source": "e3", "target": "o1"},
    ],
}


class TestTimeFrameFilter:
    def test_include_keeps_events_within_the_range(self, make_log: MakeLog):
        log = make_log(**TIMED)
        with log.filter(
            [TimeFrameFilter(time_range=("2024-01-02T00:00:00", "2024-01-02T23:59:59"))]
        ) as filtered:
            assert event_ids(filtered) == {"e2"}

    def test_exclude_drops_events_within_the_range(self, make_log: MakeLog):
        log = make_log(**TIMED)
        with log.filter(
            [
                TimeFrameFilter(
                    time_range=("2024-01-02T00:00:00", "2024-01-02T23:59:59"),
                    mode="exclude",
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"e1", "e3"}

    def test_bounds_are_inclusive(self, make_log: MakeLog):
        log = make_log(**TIMED)
        with log.filter(
            [TimeFrameFilter(time_range=("2024-01-01T10:00:00", "2024-01-02T10:00:00"))]
        ) as filtered:
            assert event_ids(filtered) == {"e1", "e2"}

    @pytest.mark.parametrize(
        ("time_range", "expected"),
        [
            ((None, "2024-01-02T10:00:00"), {"e1", "e2"}),
            (("2024-01-02T10:00:00", None), {"e2", "e3"}),
            ((None, None), {"e1", "e2", "e3"}),
        ],
        ids=["open-start", "open-end", "fully-open"],
    )
    def test_open_ends(
        self,
        make_log: MakeLog,
        time_range: tuple[str | None, str | None],
        expected: set[str],
    ):
        log = make_log(**TIMED)
        with log.filter([TimeFrameFilter(time_range=time_range)]) as filtered:
            assert event_ids(filtered) == expected

    def test_exclude_with_fully_open_range_drops_everything(self, make_log: MakeLog):
        log = make_log(**TIMED)
        with log.filter(
            [TimeFrameFilter(time_range=(None, None), mode="exclude")]
        ) as filtered:
            assert event_ids(filtered) == set()

    def test_offset_bounds_are_converted_to_utc(self, make_log: MakeLog):
        log = make_log(**TIMED)
        with log.filter(
            [
                TimeFrameFilter(
                    time_range=(
                        "2024-01-02T12:00:00+02:00",
                        "2024-01-02T12:00:00+02:00",
                    )
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"e2"}
