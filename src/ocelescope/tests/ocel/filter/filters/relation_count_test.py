from __future__ import annotations

from ocel_testing import (
    KeepIdsFilter,
    LogData,
    MakeLog,
    event_ids,
    object_ids,
)
from ocelescope.ocel.constants.tables import OBJECTS_TABLE

from ocelescope import E2OCountFilter, O2OCountFilter

PLACES_WITH_0_1_2_ITEMS: LogData = {
    "objects": [
        {"id": "order", "type": "order"},
        {"id": "item_a", "type": "item"},
        {"id": "item_b", "type": "item"},
    ],
    "events": [
        {"id": "no_items", "type": "place"},
        {"id": "one_item", "type": "place"},
        {"id": "two_items", "type": "place"},
    ],
    "e2o": [
        {"source": "no_items", "target": "order"},
        {"source": "one_item", "target": "order"},
        {"source": "one_item", "target": "item_a"},
        {"source": "two_items", "target": "order"},
        {"source": "two_items", "target": "item_a"},
        {"source": "two_items", "target": "item_b"},
    ],
}

ITEMS_IN_0_1_2_PLACES: LogData = {
    "objects": [
        {"id": "in_no_place", "type": "item"},
        {"id": "in_one_place", "type": "item"},
        {"id": "in_two_places", "type": "item"},
    ],
    "events": [
        {"id": "place_a", "type": "place"},
        {"id": "place_b", "type": "place"},
        {"id": "pick", "type": "pick"},
    ],
    "e2o": [
        {"source": "place_a", "target": "in_one_place"},
        {"source": "place_a", "target": "in_two_places"},
        {"source": "place_b", "target": "in_two_places"},
        {"source": "pick", "target": "in_no_place"},
    ],
}


CUSTOMERS_WITH_0_1_2_ORDERS: LogData = {
    "objects": [
        {"id": "no_orders", "type": "customer"},
        {"id": "one_order", "type": "customer"},
        {"id": "two_orders", "type": "customer"},
        {"id": "order_a", "type": "order"},
        {"id": "order_b", "type": "order"},
    ],
    "events": [{"id": "anchor", "type": "touch"}],
    "e2o": [
        {"source": "anchor", "target": "no_orders"},
        {"source": "anchor", "target": "one_order"},
        {"source": "anchor", "target": "two_orders"},
        {"source": "anchor", "target": "order_a"},
        {"source": "anchor", "target": "order_b"},
    ],
    "o2o": [
        {"source": "one_order", "target": "order_a"},
        {"source": "two_orders", "target": "order_a"},
        {"source": "two_orders", "target": "order_b"},
    ],
}

ORDERS_OF_0_1_2_CUSTOMERS: LogData = {
    "objects": [
        {"id": "customer_a", "type": "customer"},
        {"id": "customer_b", "type": "customer"},
        {"id": "no_customers", "type": "order"},
        {"id": "one_customer", "type": "order"},
        {"id": "two_customers", "type": "order"},
    ],
    "events": [{"id": "anchor", "type": "touch"}],
    "e2o": [
        {"source": "anchor", "target": "customer_a"},
        {"source": "anchor", "target": "customer_b"},
        {"source": "anchor", "target": "no_customers"},
        {"source": "anchor", "target": "one_customer"},
        {"source": "anchor", "target": "two_customers"},
    ],
    "o2o": [
        {"source": "customer_a", "target": "one_customer"},
        {"source": "customer_a", "target": "two_customers"},
        {"source": "customer_b", "target": "two_customers"},
    ],
}


class TestE2OCountFilterOnEvents:
    def test_include_keeps_events_with_a_count_in_range(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [E2OCountFilter(source="place", target="item", range=(1, 2))]
        ) as filtered:
            assert event_ids(filtered) == {"one_item", "two_items"}

    def test_exclude_keeps_events_with_a_count_out_of_range(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [
                E2OCountFilter(
                    source="place", target="item", range=(1, 2), mode="exclude"
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"no_items"}

    def test_exact_count_drops_fewer_and_more(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [E2OCountFilter(source="place", target="item", range=(1, 1))]
        ) as filtered:
            assert event_ids(filtered) == {"one_item"}

    def test_events_without_relations_count_as_zero(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [E2OCountFilter(source="place", target="item", range=(0, 0))]
        ) as filtered:
            assert event_ids(filtered) == {"no_items"}

    def test_open_upper_bound(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [E2OCountFilter(source="place", target="item", range=(1, None))]
        ) as filtered:
            assert event_ids(filtered) == {"one_item", "two_items"}

    def test_open_lower_bound(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [E2OCountFilter(source="place", target="item", range=(None, 1))]
        ) as filtered:
            assert event_ids(filtered) == {"no_items", "one_item"}

    def test_fully_open_range_keeps_all(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [E2OCountFilter(source="place", target="item", range=(None, None))]
        ) as filtered:
            assert event_ids(filtered) == {"no_items", "one_item", "two_items"}

    def test_excluding_a_fully_open_range_drops_all(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [
                E2OCountFilter(
                    source="place", target="item", range=(None, None), mode="exclude"
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == set()

    def test_events_of_other_activities_are_kept(self, make_log: MakeLog):
        log = make_log(
            objects=[{"id": "item", "type": "item"}],
            events=[{"id": "place", "type": "place"}, {"id": "pick", "type": "pick"}],
            e2o=[
                {"source": "place", "target": "item"},
                {"source": "pick", "target": "item"},
            ],
        )
        with log.filter(
            [E2OCountFilter(source="place", target="item", range=(0, 0))]
        ) as filtered:
            assert event_ids(filtered) == {"pick"}

    def test_relations_to_other_object_types_do_not_count(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "item", "type": "item"},
                {"id": "order_a", "type": "order"},
                {"id": "order_b", "type": "order"},
            ],
            events=[{"id": "place", "type": "place"}],
            e2o=[
                {"source": "place", "target": "item"},
                {"source": "place", "target": "order_a"},
                {"source": "place", "target": "order_b"},
            ],
        )
        with log.filter(
            [E2OCountFilter(source="place", target="item", range=(1, 1))]
        ) as filtered:
            assert event_ids(filtered) == {"place"}

    def test_qualifier_counts_only_relations_with_it(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "item_a", "type": "item"},
                {"id": "item_b", "type": "item"},
            ],
            events=[
                {"id": "one_gift", "type": "place"},
                {"id": "no_gift", "type": "place"},
            ],
            e2o=[
                {"source": "one_gift", "target": "item_a", "qualifier": "gift"},
                {"source": "one_gift", "target": "item_b"},
                {"source": "no_gift", "target": "item_a"},
                {"source": "no_gift", "target": "item_b"},
            ],
        )
        with log.filter(
            [
                E2OCountFilter(
                    source="place", target="item", range=(1, 1), qualifier="gift"
                )
            ]
        ) as filtered:
            assert event_ids(filtered) == {"one_gift"}

    def test_relations_to_objects_dropped_earlier_do_not_count(self, make_log: MakeLog):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [
                KeepIdsFilter(table=OBJECTS_TABLE, ids={"order", "item_a"}),
                E2OCountFilter(source="place", target="item", range=(1, 1)),
            ]
        ) as filtered:
            assert event_ids(filtered) == {"one_item", "two_items"}


class TestE2OCountFilterOnObjects:
    def test_include_keeps_objects_with_a_count_in_range(self, make_log: MakeLog):
        log = make_log(**ITEMS_IN_0_1_2_PLACES)
        with log.filter(
            [
                E2OCountFilter(
                    source="place", target="item", range=(1, 1), direction="target"
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"in_one_place"}

    def test_exclude_keeps_objects_with_a_count_out_of_range(self, make_log: MakeLog):
        log = make_log(**ITEMS_IN_0_1_2_PLACES)
        with log.filter(
            [
                E2OCountFilter(
                    source="place",
                    target="item",
                    range=(1, 1),
                    direction="target",
                    mode="exclude",
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"in_no_place", "in_two_places"}

    def test_relations_from_other_activities_do_not_count(self, make_log: MakeLog):
        log = make_log(**ITEMS_IN_0_1_2_PLACES)
        with log.filter(
            [
                E2OCountFilter(
                    source="place", target="item", range=(0, 0), direction="target"
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"in_no_place"}

    def test_objects_of_other_types_are_kept(self, make_log: MakeLog):
        log = make_log(
            objects=[{"id": "item", "type": "item"}, {"id": "order", "type": "order"}],
            events=[{"id": "place", "type": "place"}],
            e2o=[
                {"source": "place", "target": "item"},
                {"source": "place", "target": "order"},
            ],
        )
        with log.filter(
            [
                E2OCountFilter(
                    source="place", target="item", range=(0, 0), direction="target"
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"order"}

    def test_qualifier_counts_only_relations_with_it(self, make_log: MakeLog):
        log = make_log(
            objects=[{"id": "gift", "type": "item"}, {"id": "plain", "type": "item"}],
            events=[{"id": "place", "type": "place"}],
            e2o=[
                {"source": "place", "target": "gift", "qualifier": "gift"},
                {"source": "place", "target": "plain"},
            ],
        )
        with log.filter(
            [
                E2OCountFilter(
                    source="place",
                    target="item",
                    range=(1, 1),
                    qualifier="gift",
                    direction="target",
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"gift"}


class TestO2OCountFilterOnSources:
    def test_include_keeps_sources_with_a_count_in_range(self, make_log: MakeLog):
        log = make_log(**CUSTOMERS_WITH_0_1_2_ORDERS)
        with log.filter(
            [O2OCountFilter(source="customer", target="order", range=(1, 1))]
        ) as filtered:
            assert object_ids(filtered) == {"one_order", "order_a", "order_b"}

    def test_exclude_keeps_sources_with_a_count_out_of_range(self, make_log: MakeLog):
        log = make_log(**CUSTOMERS_WITH_0_1_2_ORDERS)
        with log.filter(
            [
                O2OCountFilter(
                    source="customer", target="order", range=(1, 1), mode="exclude"
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {
                "no_orders",
                "two_orders",
                "order_a",
                "order_b",
            }

    def test_relations_to_other_target_types_do_not_count(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "customer", "type": "customer"},
                {"id": "order", "type": "order"},
                {"id": "invoice", "type": "invoice"},
            ],
            events=[{"id": "anchor", "type": "touch"}],
            e2o=[
                {"source": "anchor", "target": "customer"},
                {"source": "anchor", "target": "order"},
                {"source": "anchor", "target": "invoice"},
            ],
            o2o=[
                {"source": "customer", "target": "order"},
                {"source": "customer", "target": "invoice"},
            ],
        )
        with log.filter(
            [O2OCountFilter(source="customer", target="order", range=(1, 1))]
        ) as filtered:
            assert object_ids(filtered) == {"customer", "order", "invoice"}

    def test_qualifier_counts_only_relations_with_it(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "vip_customer", "type": "customer"},
                {"id": "plain_customer", "type": "customer"},
                {"id": "order_a", "type": "order"},
                {"id": "order_b", "type": "order"},
            ],
            events=[{"id": "anchor", "type": "touch"}],
            e2o=[
                {"source": "anchor", "target": "vip_customer"},
                {"source": "anchor", "target": "plain_customer"},
                {"source": "anchor", "target": "order_a"},
                {"source": "anchor", "target": "order_b"},
            ],
            o2o=[
                {"source": "vip_customer", "target": "order_a", "qualifier": "vip"},
                {"source": "vip_customer", "target": "order_b"},
                {"source": "plain_customer", "target": "order_a"},
                {"source": "plain_customer", "target": "order_b"},
            ],
        )
        with log.filter(
            [
                O2OCountFilter(
                    source="customer", target="order", range=(1, 1), qualifier="vip"
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"vip_customer", "order_a", "order_b"}

    def test_relations_to_objects_dropped_earlier_do_not_count(self, make_log: MakeLog):
        log = make_log(**CUSTOMERS_WITH_0_1_2_ORDERS)
        with log.filter(
            [
                KeepIdsFilter(
                    table=OBJECTS_TABLE,
                    ids={"no_orders", "one_order", "two_orders", "order_a"},
                ),
                O2OCountFilter(source="customer", target="order", range=(1, 1)),
            ]
        ) as filtered:
            assert object_ids(filtered) == {"one_order", "two_orders", "order_a"}


class TestO2OCountFilterOnTargets:
    def test_include_keeps_targets_with_a_count_in_range(self, make_log: MakeLog):
        log = make_log(**ORDERS_OF_0_1_2_CUSTOMERS)
        with log.filter(
            [
                O2OCountFilter(
                    source="customer", target="order", range=(1, 1), direction="target"
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"customer_a", "customer_b", "one_customer"}

    def test_exclude_keeps_targets_with_a_count_out_of_range(self, make_log: MakeLog):
        log = make_log(**ORDERS_OF_0_1_2_CUSTOMERS)
        with log.filter(
            [
                O2OCountFilter(
                    source="customer",
                    target="order",
                    range=(1, 1),
                    direction="target",
                    mode="exclude",
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {
                "customer_a",
                "customer_b",
                "no_customers",
                "two_customers",
            }

    def test_relations_from_other_source_types_do_not_count(self, make_log: MakeLog):
        log = make_log(
            objects=[
                {"id": "customer", "type": "customer"},
                {"id": "supplier", "type": "supplier"},
                {"id": "order", "type": "order"},
            ],
            events=[{"id": "anchor", "type": "touch"}],
            e2o=[
                {"source": "anchor", "target": "customer"},
                {"source": "anchor", "target": "supplier"},
                {"source": "anchor", "target": "order"},
            ],
            o2o=[
                {"source": "customer", "target": "order"},
                {"source": "supplier", "target": "order"},
            ],
        )
        with log.filter(
            [
                O2OCountFilter(
                    source="customer", target="order", range=(1, 1), direction="target"
                )
            ]
        ) as filtered:
            assert object_ids(filtered) == {"customer", "supplier", "order"}
