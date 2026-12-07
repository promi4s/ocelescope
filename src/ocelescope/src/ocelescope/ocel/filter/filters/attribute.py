from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from functools import reduce
from typing import Annotated, Literal, TypeVar

from duckdb import (
    CoalesceOperator,
    ColumnExpression,
    ConstantExpression,
    Expression,
    FunctionExpression,
)
from duckdb.sqltypes import VARCHAR
from pydantic import BaseModel, Field

from ocelescope.ocel.constants.pm4py import ACTIVITY_COL, EID_COL, OID_COL, OTYPE_COL
from ocelescope.ocel.constants.tables import (
    EVENTS_TABLE,
    OBJECT_CHANGES_TABLE,
    OBJECTS_TABLE,
)
from ocelescope.ocel.filter.base import BaseFilter, utc_bound
from ocelescope.ocel.sql import object_changes, objects
from ocelescope.ocel.sql.expressions import absent, isin, try_cast
from ocelescope.ocel.sql.object_changes import ValueAt
from ocelescope.ocel.view.step import Step
from ocelescope.util.sql import ident

Bound = TypeVar("Bound", float, datetime)


def _between(value: Expression, low: Bound | None, high: Bound | None) -> Expression:
    within = value.isnotnull()
    if low is not None:
        within = within & (value >= ConstantExpression(low))
    if high is not None:
        within = within & (value <= ConstantExpression(high))
    return within


class RangeCondition(BaseModel):
    kind: Literal["range"] = "range"
    range: tuple[float | None, float | None]

    def predicate(self, value: Expression) -> Expression:
        return _between(try_cast(value, "DOUBLE"), *self.range)


class TimeRangeCondition(BaseModel):
    kind: Literal["time_range"] = "time_range"
    range: tuple[str | None, str | None]

    def predicate(self, value: Expression) -> Expression:
        low, high = (utc_bound(bound) for bound in self.range)
        return _between(try_cast(value, "TIMESTAMP"), low, high)


class ValuesCondition(BaseModel):
    kind: Literal["values"] = "values"
    values: list[str | int | float]

    def predicate(self, value: Expression) -> Expression:
        if not self.values:
            return ConstantExpression(False)

        if all(isinstance(item, (int, float)) for item in self.values):
            return try_cast(value, "DOUBLE").isin(
                *(ConstantExpression(float(item)) for item in self.values)
            )

        return value.cast(VARCHAR).isin(
            *(ConstantExpression(str(item)) for item in self.values)
        )


class PatternCondition(BaseModel):
    kind: Literal["pattern"] = "pattern"
    regex: str

    def predicate(self, value: Expression) -> Expression:
        return FunctionExpression(
            "regexp_matches", value.cast(VARCHAR), ConstantExpression(self.regex)
        )


Condition = Annotated[
    RangeCondition | TimeRangeCondition | ValuesCondition | PatternCondition,
    Field(discriminator="kind"),
]


class AttributeCondition(BaseModel):
    condition: Condition | None = None
    negate: bool = False
    null: Literal["exclude", "include"] = "include"

    def predicate(self, attribute: str) -> Expression:
        value = ColumnExpression(attribute)
        missing = absent(value)

        present = (
            ConstantExpression(True)
            if self.condition is None
            else CoalesceOperator(
                self.condition.predicate(value), ConstantExpression(False)
            )
        )
        if self.negate:
            present = ~present

        match = ~missing & present
        if self.null == "include":
            return match | missing
        return match


def matches(
    conditions: Mapping[str, AttributeCondition],
    mode: Literal["include", "exclude"],
) -> Expression:
    match = reduce(
        lambda left, right: left & right,
        (condition.predicate(attribute) for attribute, condition in conditions.items()),
    )
    return ~match if mode == "exclude" else match


class EventAttributeFilter(BaseFilter):
    target: list[str] | None = None
    conditions: dict[str, AttributeCondition]
    mode: Literal["include", "exclude"] = "include"

    def build(self, step: Step) -> None:
        if not self.conditions:
            return

        keep = matches(self.conditions, self.mode)
        if self.target is not None:
            keep = ~isin(ACTIVITY_COL, self.target) | keep

        step.keep(
            EVENTS_TABLE,
            step.relation(EVENTS_TABLE).filter(keep).select(ColumnExpression(EID_COL)),
        )


class ObjectAttributeCondition(AttributeCondition):
    value_at: ValueAt | datetime = "first"


class ObjectAttributeFilter(BaseFilter):
    target: list[str] | None = None
    conditions: dict[str, ObjectAttributeCondition]
    mode: Literal["include", "exclude"] = "include"

    def build(self, step: Step) -> None:
        if not self.conditions:
            return

        object_rows = step.relation(OBJECTS_TABLE)
        changes = step.relation(OBJECT_CHANGES_TABLE)
        if self.target is not None:
            targets = objects.filter_by_object_type(object_rows, self.target)
            changes = object_changes.filter_by_objects(changes, targets)

        object_rows = object_rows.set_alias("objects")
        for index, (attribute, condition) in enumerate(self.conditions.items()):
            values = object_changes.attribute_values_at(
                object_changes.select_attributes(changes, [attribute]),
                condition.value_at,
            )
            object_rows = object_rows.join(
                values.set_alias(f"values_{index}"), ident(OID_COL), how="left"
            )

        keep = matches(self.conditions, self.mode)
        if self.target is not None:
            keep = ~isin(OTYPE_COL, self.target) | keep

        step.keep(
            OBJECTS_TABLE, object_rows.filter(keep).select(ColumnExpression(OID_COL))
        )
