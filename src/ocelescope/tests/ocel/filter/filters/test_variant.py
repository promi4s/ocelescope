from __future__ import annotations

import pytest
from ocel_testing import KeepIdsFilter, LogData, MakeLog, Mode, object_ids
from ocelescope.ocel.constants.executions import VARIANT_ACT_LIST_COL
from ocelescope.ocel.constants.tables import OBJECTS_TABLE

from ocelescope import EventTypeFilter, VariantFilter

ORDERS: LogData = {
    "objects": [
        {"id": "order_create_pay", "type": "order"},
        {"id": "order_pay_create", "type": "order"},
        {"id": "order_create", "type": "order"},
        {"id": "order_without_events", "type": "order"},
        {"id": "item_of_create_pay", "type": "item"},
        {"id": "item_of_pay_create", "type": "item"},
    ],
    "events": [
        {"id": "create_1", "type": "create"},
        {"id": "pay_1", "type": "pay"},
        {"id": "pay_2", "type": "pay"},
        {"id": "create_2", "type": "create"},
        {"id": "create_3", "type": "create"},
        {"id": "pick_1", "type": "pick"},
        {"id": "pick_2", "type": "pick"},
    ],
    "e2o": [
        {"source": "create_1", "target": "order_create_pay"},
        {"source": "create_1", "target": "item_of_create_pay"},
        {"source": "pay_1", "target": "order_create_pay"},
        {"source": "pay_2", "target": "order_pay_create"},
        {"source": "create_2", "target": "order_pay_create"},
        {"source": "create_2", "target": "item_of_pay_create"},
        {"source": "create_3", "target": "order_create"},
        {"source": "pick_1", "target": "item_of_create_pay"},
        {"source": "pick_2", "target": "item_of_pay_create"},
    ],
    "o2o": [{"source": "order_without_events", "target": "order_create"}],
}

ALL_OBJECTS = {
    "order_create_pay",
    "order_pay_create",
    "order_create",
    "order_without_events",
    "item_of_create_pay",
    "item_of_pay_create",
}


class TestVariantFilter:
    def test_include_keeps_only_objects_following_the_variant(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [VariantFilter(variants={"order": [["create", "pay"]]})]
        ) as filtered:
            assert object_ids(filtered) == {"order_create_pay"}

    def test_activity_order_matters(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [VariantFilter(variants={"order": [["pay", "create"]]})]
        ) as filtered:
            assert object_ids(filtered) == {"order_pay_create"}

    def test_keeps_objects_following_any_of_the_variants(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [VariantFilter(variants={"order": [["create", "pay"], ["create"]]})]
        ) as filtered:
            assert object_ids(filtered) == {"order_create_pay", "order_create"}

    def test_keeps_objects_of_every_selected_type(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [
                VariantFilter(
                    variants={"order": [["create"]], "item": [["create", "pick"]]}
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {
                "order_create",
                "item_of_create_pay",
                "item_of_pay_create",
            }

    def test_a_variant_matches_only_objects_of_its_type(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [VariantFilter(variants={"order": [["create", "pick"]]})]
        ) as filtered:
            assert object_ids(filtered) == set()

    def test_exclude_drops_only_objects_following_the_variant(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [VariantFilter(variants={"order": [["create", "pay"]]}, mode="exclude")]
        ) as filtered:
            assert object_ids(filtered) == ALL_OBJECTS - {"order_create_pay"}

    def test_objects_without_events_follow_no_variant(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [VariantFilter(variants={"order": [[]]}, mode="exclude")]
        ) as filtered:
            assert object_ids(filtered) == ALL_OBJECTS

    @pytest.mark.parametrize(
        ("mode", "expected"),
        [("include", set()), ("exclude", ALL_OBJECTS)],
        ids=["include_keeps_none", "exclude_keeps_all"],
    )
    @pytest.mark.parametrize(
        "variants", [{}, {"order": []}], ids=["no_types", "no_variants"]
    )
    def test_empty_selection(
        self,
        make_log: MakeLog,
        variants: dict[str, list[list[str]]],
        mode: Mode,
        expected: set[str],
    ):
        log = make_log(**ORDERS)
        with log.filter([VariantFilter(variants=variants, mode=mode)]) as filtered:
            assert object_ids(filtered) == expected


class TestRelatedObjects:
    def test_include_keeps_objects_sharing_an_event_with_a_match(
        self, make_log: MakeLog
    ):
        log = make_log(**ORDERS)
        with log.filter(
            [
                VariantFilter(
                    variants={"order": [["create", "pay"]]},
                    include_related_objects=True,
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"order_create_pay", "item_of_create_pay"}

    def test_exclude_ignores_related_objects(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [
                VariantFilter(
                    variants={"order": [["create", "pay"]]},
                    mode="exclude",
                    include_related_objects=True,
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == ALL_OBJECTS - {"order_create_pay"}

    def test_events_dropped_earlier_relate_nothing(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [
                EventTypeFilter(event_types=["create"]),
                VariantFilter(
                    variants={"order": [["pay"]]}, include_related_objects=True
                ),
            ]
        ) as filtered:
            assert object_ids(filtered) == {"order_create_pay", "order_pay_create"}


class TestFilteredLog:
    def test_variant_is_read_from_the_events_left(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [
                EventTypeFilter(event_types=["pay"]),
                VariantFilter(variants={"order": [["create"]]}),
            ]
        ) as filtered:
            assert object_ids(filtered) == {
                "order_create_pay",
                "order_pay_create",
                "order_create",
            }

    def test_objects_dropped_earlier_stay_dropped(self, make_log: MakeLog):
        log = make_log(**ORDERS)
        with log.filter(
            [
                KeepIdsFilter(table=OBJECTS_TABLE, ids={"order_create_pay"}),
                VariantFilter(
                    variants={"order": [["create", "pay"]]},
                    include_related_objects=True,
                ),
            ]
        ) as filtered:
            assert object_ids(filtered) == {"order_create_pay"}


class TestSimultaneousEvents:
    def test_orders_events_sharing_a_timestamp_like_the_variants(
        self, make_log: MakeLog
    ):
        log = make_log(
            objects=[
                {"id": "ship_listed_first", "type": "order"},
                {"id": "pack_listed_first", "type": "order"},
            ],
            events=[
                {"id": "1_ship", "type": "ship", "time": "2024-01-01"},
                {"id": "2_pack", "type": "pack", "time": "2024-01-01"},
                {"id": "3_pack", "type": "pack", "time": "2024-01-02"},
                {"id": "4_ship", "type": "ship", "time": "2024-01-02"},
            ],
            e2o=[
                {"source": "1_ship", "target": "ship_listed_first"},
                {"source": "2_pack", "target": "ship_listed_first"},
                {"source": "3_pack", "target": "pack_listed_first"},
                {"source": "4_ship", "target": "pack_listed_first"},
            ],
        )
        [variant] = log.executions.get_object_variants()[VARIANT_ACT_LIST_COL]
        with log.filter([VariantFilter(variants={"order": [variant]})]) as filtered:
            assert object_ids(filtered) == {"ship_listed_first", "pack_listed_first"}
