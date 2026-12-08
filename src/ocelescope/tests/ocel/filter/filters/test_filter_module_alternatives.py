from __future__ import annotations

import pytest
from ocel_testing import LogData, MakeLog, event_ids, object_ids
from ocelescope.ocel.filter import AttributeCondition, RangeCondition, ValuesCondition
from ocelescope_module_filter.filters import (
    A2OTRelationAlternative,
    A2OTRelationFilter,
    EventAttributeAlternative,
    EventAttributeFilter,
)

PLACES_BY_PRICE_AND_TIER: LogData = {
    "events": [
        {
            "id": "cheap_low",
            "type": "place",
            "attributes": {"price": 5, "tier": "low"},
        },
        {
            "id": "cheap_high",
            "type": "place",
            "attributes": {"price": 5, "tier": "high"},
        },
        {
            "id": "pricey_high",
            "type": "place",
            "attributes": {"price": 500, "tier": "high"},
        },
        {
            "id": "pricey_low",
            "type": "place",
            "attributes": {"price": 500, "tier": "low"},
        },
    ],
    "objects": [{"id": "customer", "type": "customer"}],
    "e2o": [
        {"source": "cheap_low", "target": "customer"},
        {"source": "cheap_high", "target": "customer"},
        {"source": "pricey_high", "target": "customer"},
        {"source": "pricey_low", "target": "customer"},
    ],
}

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


def priced(
    low: float | None, high: float | None, tier: str
) -> EventAttributeAlternative:
    return EventAttributeAlternative(
        conditions={
            "price": AttributeCondition(
                condition=RangeCondition(range=(low, high)), null="exclude"
            ),
            "tier": AttributeCondition(
                condition=ValuesCondition(values=[tier]), null="exclude"
            ),
        }
    )


CHEAP_AND_LOW = priced(None, 10, "low")
PRICEY_AND_HIGH = priced(100, None, "high")

NO_ITEMS = A2OTRelationAlternative(source="place", target="item", range=(0, 0))
TWO_OR_MORE_ITEMS = A2OTRelationAlternative(
    source="place", target="item", range=(2, None)
)


class TestEventAttributeAlternatives:
    @pytest.mark.parametrize(
        ("alternatives", "expected"),
        [
            ([CHEAP_AND_LOW], {"cheap_low"}),
            ([PRICEY_AND_HIGH], {"pricey_high"}),
            ([CHEAP_AND_LOW, PRICEY_AND_HIGH], {"cheap_low", "pricey_high"}),
        ],
    )
    def test_keeps_events_matching_any_alternative(
        self,
        make_log: MakeLog,
        alternatives: list[EventAttributeAlternative],
        expected: set[str],
    ):
        log = make_log(**PLACES_BY_PRICE_AND_TIER)
        with log.filter(
            [EventAttributeFilter(type="event_attribute", filters=alternatives)]
        ) as filtered:
            assert event_ids(filtered) == expected


class TestA2OTRelationAlternatives:
    @pytest.mark.parametrize(
        ("alternatives", "expected"),
        [
            ([NO_ITEMS], {"order_of_no_items"}),
            (
                [TWO_OR_MORE_ITEMS],
                {"order_of_two_items", "pair_item_a", "pair_item_b"},
            ),
            (
                [NO_ITEMS, TWO_OR_MORE_ITEMS],
                {
                    "order_of_no_items",
                    "order_of_two_items",
                    "pair_item_a",
                    "pair_item_b",
                },
            ),
        ],
    )
    def test_keeps_objects_matching_any_alternative(
        self,
        make_log: MakeLog,
        alternatives: list[A2OTRelationAlternative],
        expected: set[str],
    ):
        log = make_log(**PLACES_WITH_0_1_2_ITEMS)
        with log.filter(
            [A2OTRelationFilter(type="a2ot_relation", filters=alternatives)]
        ) as filtered:
            assert object_ids(filtered) == expected
