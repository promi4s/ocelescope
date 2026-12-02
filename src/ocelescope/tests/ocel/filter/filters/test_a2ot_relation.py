from __future__ import annotations

from ocel_testing import KeepIdsFilter, LogData, MakeLog, object_ids
from ocelescope.ocel.constants.tables import OBJECTS_TABLE

from ocelescope import A2OTRelationFilter

PLACES_WITH_0_1_2_ITEMS: LogData = {
    "objects": [
        {"id": "order_of_no_items", "type": "order"},
        {"id": "order_of_one_item", "type": "order"},
        {"id": "order_of_two_items", "type": "order"},
        {"id": "single_item", "type": "item"},
        {"id": "pair_item_a", "type": "item"},
        {"id": "pair_item_b", "type": "item"},
    ],
    "events": [
        {"id": "place_no_items", "type": "place"},
        {"id": "place_one_item", "type": "place"},
        {"id": "place_two_items", "type": "place"},
    ],
    "e2o": [
        {"source": "place_no_items", "target": "order_of_no_items"},
        {"source": "place_one_item", "target": "order_of_one_item"},
        {"source": "place_one_item", "target": "single_item"},
        {"source": "place_two_items", "target": "order_of_two_items"},
        {"source": "place_two_items", "target": "pair_item_a"},
        {"source": "place_two_items", "target": "pair_item_b"},
    ],
}


class TestA2OTRelationFilter:
    def test_include_keeps_objects_of_events_with_a_count_in_range(
        self, make_log: MakeLog
    ):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [A2OTRelationFilter(source="place", target="item", range=(2, None))]
        ) as filtered:
            assert object_ids(filtered) == {
                "order_of_two_items",
                "pair_item_a",
                "pair_item_b",
            }

    def test_exclude_keeps_objects_of_no_such_event(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [
                A2OTRelationFilter(
                    source="place", target="item", range=(2, None), mode="exclude"
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {
                "order_of_no_items",
                "order_of_one_item",
                "single_item",
            }

    def test_events_without_target_objects_count_as_zero(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [A2OTRelationFilter(source="place", target="item", range=(0, 0))]
        ) as filtered:
            assert object_ids(filtered) == {"order_of_no_items"}

    def test_exact_count_drops_fewer_and_more(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [A2OTRelationFilter(source="place", target="item", range=(1, 1))]
        ) as filtered:
            assert object_ids(filtered) == {"order_of_one_item", "single_item"}

    def test_events_of_other_activities_do_not_match(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "placed_item", "type": "item"},
                {"id": "picked_item", "type": "item"},
            ],
            events=[
                {"id": "place", "type": "place"},
                {"id": "pick", "type": "pick"},
            ],
            e2o=[
                {"source": "place", "target": "placed_item"},
                {"source": "pick", "target": "picked_item"},
            ],
        )
        with log.filter(
            [A2OTRelationFilter(source="place", target="item", range=(1, 1))]
        ) as filtered:
            assert object_ids(filtered) == {"placed_item"}

    def test_object_kept_if_any_of_its_events_matches(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "shared_order", "type": "order"},
                {"id": "item_a", "type": "item"},
                {"id": "item_b", "type": "item"},
            ],
            events=[
                {"id": "place_one_item", "type": "place"},
                {"id": "place_two_items", "type": "place"},
            ],
            e2o=[
                {"source": "place_one_item", "target": "shared_order"},
                {"source": "place_one_item", "target": "item_a"},
                {"source": "place_two_items", "target": "shared_order"},
                {"source": "place_two_items", "target": "item_a"},
                {"source": "place_two_items", "target": "item_b"},
            ],
        )
        with log.filter(
            [A2OTRelationFilter(source="place", target="item", range=(1, 1))]
        ) as filtered:
            assert object_ids(filtered) == {"shared_order", "item_a"}

    def test_qualifier_counts_only_relations_with_it(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "gift_order", "type": "order"},
                {"id": "plain_order", "type": "order"},
                {"id": "gift", "type": "item"},
                {"id": "plain_item", "type": "item"},
            ],
            events=[
                {"id": "place_with_gift", "type": "place"},
                {"id": "place_without_gift", "type": "place"},
            ],
            e2o=[
                {"source": "place_with_gift", "target": "gift_order"},
                {"source": "place_with_gift", "target": "gift", "qualifier": "gift"},
                {"source": "place_without_gift", "target": "plain_order"},
                {"source": "place_without_gift", "target": "plain_item"},
            ],
        )
        with log.filter(
            [
                A2OTRelationFilter(
                    source="place", target="item", range=(1, None), qualifier="gift"
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"gift_order", "gift"}

    def test_objects_dropped_earlier_do_not_count(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [
                KeepIdsFilter(
                    table=OBJECTS_TABLE,
                    ids={
                        "order_of_one_item",
                        "order_of_two_items",
                        "single_item",
                        "pair_item_a",
                    },
                ),
                A2OTRelationFilter(source="place", target="item", range=(1, 1)),
            ]
        ) as filtered:
            assert object_ids(filtered) == {
                "order_of_one_item",
                "single_item",
                "order_of_two_items",
                "pair_item_a",
            }
