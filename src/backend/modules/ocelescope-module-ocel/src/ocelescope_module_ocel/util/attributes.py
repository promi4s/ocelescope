"""Attribute summaries, computed entirely in DuckDB.

Every summary reads one *long table* with a fixed shape:
``(id, name, type, attribute_type, timestamp, value)``, one row per attribute value --
a row per event attribute, a row per object change. ``type`` is the activity or object
type, ``attribute_type`` the attribute's stored DuckDB column type, and ``value`` the
value rendered as text, which the summaries cast back to ``attribute_type`` to order.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime
from typing import Literal

import duckdb
from duckdb import (
    CaseExpression,
    ColumnExpression,
    ConstantExpression,
    DuckDBPyRelation,
    Expression,
    FunctionExpression,
)
from duckdb.sqltypes import BIGINT, VARCHAR, DuckDBPyType
from ocelescope.ocel.constants.pm4py import (
    ACTIVITY_COL,
    EID_COL,
    OBJECT_CHANGED_FIELD,
    OID_COL,
    OTYPE_COL,
    TIMESTAMP_COL,
)
from ocelescope.ocel.constants.tables import (
    EVENTS_TABLE,
    OBJECT_CHANGES_TABLE,
    OBJECTS_TABLE,
)
from ocelescope.ocel.util.sql.events import of_activity
from ocelescope.ocel.util.sql.expressions import absent, try_cast
from ocelescope.ocel.util.sql.object_changes import (
    Kind,
    long_object_changes,
    object_values,
    of_attributes,
    of_objects,
)
from ocelescope.ocel.util.sql.objects import of_object_types
from ocelescope.util.sql import ident, literal

from ocelescope import OCEL
from ocelescope_module_ocel.models import (
    AttributeInfo,
    AttributeStats,
    AttributeSummary,
    AttributeValueCount,
    AttributeValues,
    Bin,
)
from ocelescope_module_ocel.models.attributes import ValueType

EntityType = Literal["events", "objects"]

AttributeRows = tuple[DuckDBPyRelation, ValueType]

ORDERED_TYPES = (
    "TINYINT",
    "SMALLINT",
    "INTEGER",
    "BIGINT",
    "HUGEINT",
    "FLOAT",
    "DOUBLE",
    "DATE",
    "TIMESTAMP",
    "TIMESTAMP WITH TIME ZONE",
    "BOOLEAN",
)

_DUCKDB_TO_VALUE_TYPE = {
    "BIGINT": ValueType.INT,
    "DOUBLE": ValueType.FLOAT,
    "BOOLEAN": ValueType.BOOL,
    "DATE": ValueType.DATE,
}

EPOCH = FunctionExpression("make_timestamp", ConstantExpression(0))


def _value_type(duckdb_type: str) -> ValueType:
    base = duckdb_type.upper()
    if base.startswith("TIMESTAMP"):
        return ValueType.DATE
    return _DUCKDB_TO_VALUE_TYPE.get(base, ValueType.STRING)


def _marshal(value: str | None, value_type: ValueType) -> str | int | float:
    if value is None:
        return ""
    if value_type is ValueType.DATE:
        return datetime.fromisoformat(value).isoformat()
    if value_type is ValueType.INT:
        return int(float(value))
    if value_type is ValueType.FLOAT:
        return float(value)
    if value_type is ValueType.BOOL:
        return int(value == "true")
    return value


def _table(ocel: OCEL, entity_type: EntityType) -> DuckDBPyRelation:
    return ocel.con.table(
        EVENTS_TABLE if entity_type == "events" else OBJECT_CHANGES_TABLE
    )


def _column_types(relation: DuckDBPyRelation) -> dict[str, DuckDBPyType]:
    return {
        column: duck_type
        for column, duck_type in zip(relation.columns, relation.types)
        if not column.startswith("ocel:")
    }


def attribute_types(ocel: OCEL, entity_type: EntityType) -> dict[str, ValueType]:
    return {
        name: _value_type(str(duck_type))
        for name, duck_type in _column_types(_table(ocel, entity_type)).items()
    }


def _chain(arms: list[tuple[Expression, Expression]]) -> Expression:
    if not arms:
        return ConstantExpression(None).cast(VARCHAR)
    result = CaseExpression(*arms[0])
    for condition, picked in arms[1:]:
        result = result.when(condition, picked)
    return result


def _long(
    relation: DuckDBPyRelation,
    id: str,
    name: Expression,
    type: str,
    types: dict[str, DuckDBPyType],
) -> DuckDBPyRelation:
    attribute_type = _chain(
        [
            (name == ConstantExpression(n), ConstantExpression(str(t)))
            for n, t in types.items()
        ]
    )
    return relation.select(
        ColumnExpression(id).cast(VARCHAR).alias("id"),
        name.cast(VARCHAR).alias("name"),
        ColumnExpression(type).cast(VARCHAR).alias("type"),
        attribute_type.alias("attribute_type"),
        ColumnExpression(TIMESTAMP_COL).alias("timestamp"),
        ColumnExpression("value").cast(VARCHAR).alias("value"),
    )


def _long_objects(
    changes: DuckDBPyRelation, objects: DuckDBPyRelation
) -> DuckDBPyRelation:
    with_type = long_object_changes(changes).join(
        objects.select(ColumnExpression(OID_COL), ColumnExpression(OTYPE_COL)),
        ident(OID_COL),
    )
    return _long(
        with_type,
        OID_COL,
        ColumnExpression(OBJECT_CHANGED_FIELD),
        OTYPE_COL,
        _column_types(changes),
    )


def _long_events(events: DuckDBPyRelation) -> DuckDBPyRelation:
    types = _column_types(events)
    keys = [ColumnExpression(c) for c in (EID_COL, ACTIVITY_COL, TIMESTAMP_COL)]
    if not types:
        empty = events.filter(ConstantExpression(False)).select(
            *keys,
            ConstantExpression(None).cast(VARCHAR).alias("name"),
            ConstantExpression(None).cast(VARCHAR).alias("value"),
        )
        return _long(empty, EID_COL, ColumnExpression("name"), ACTIVITY_COL, types)

    text = events.select(
        *keys, *(ColumnExpression(c).cast(VARCHAR).alias(c) for c in types)
    )
    unpivoted = text.query(
        "source",
        f"UNPIVOT source ON {', '.join(ident(c) for c in types)} "
        "INTO NAME name VALUE value",
    ).filter(ColumnExpression("value") != ConstantExpression(""))
    return _long(unpivoted, EID_COL, ColumnExpression("name"), ACTIVITY_COL, types)


def long_table(
    ocel: OCEL,
    entity_type: EntityType,
    attribute_names: list[str] | None = None,
    entity_names: list[str] | None = None,
) -> DuckDBPyRelation:
    table = _table(ocel, entity_type)
    names = list(_column_types(table))
    if attribute_names is not None:
        wanted = set(attribute_names)
        names = [name for name in names if name in wanted]

    if entity_type == "events":
        events = table.select(
            *(
                ColumnExpression(c)
                for c in (EID_COL, ACTIVITY_COL, TIMESTAMP_COL, *names)
            )
        )
        if entity_names is not None:
            events = of_activity(events, entity_names)
        return _long_events(events)

    objects = ocel.con.table(OBJECTS_TABLE)
    if entity_names is not None:
        objects = of_object_types(objects, entity_names)
    return _long_objects(of_attributes(table, names), objects).filter(
        ColumnExpression("value").isnotnull()
    )


def _summary(long: DuckDBPyRelation, per_type: bool = False) -> DuckDBPyRelation:
    keys = ["name", "attribute_type", *(["type"] if per_type else [])]
    group = ", ".join(keys)
    value = ColumnExpression("value")
    attribute_type = ColumnExpression("attribute_type")

    def extreme(aggregate: str) -> Expression:
        arms: list[tuple[Expression, Expression]] = []
        for duck_type in ORDERED_TYPES:
            matches = attribute_type == ConstantExpression(duck_type)
            picked = FunctionExpression(
                aggregate, CaseExpression(matches, try_cast(value, duck_type))
            )
            arms.append((matches, picked.cast(VARCHAR)))
        return _chain(arms).otherwise(FunctionExpression(aggregate, value))

    by_value = long.aggregate(
        [
            ColumnExpression("name"),
            attribute_type,
            ColumnExpression("type"),
            value,
            FunctionExpression("count", value).alias("occurrences"),
        ],
        "name, attribute_type, type, value",
    )
    if per_type:
        types = FunctionExpression("list_value", ColumnExpression("type"))
    else:
        by_value = by_value.aggregate(
            [
                ColumnExpression("name"),
                attribute_type,
                value,
                FunctionExpression("sum", ColumnExpression("occurrences")).alias(
                    "occurrences"
                ),
                FunctionExpression("list", ColumnExpression("type")).alias("types"),
            ],
            "name, attribute_type, value",
        )
        types = FunctionExpression(
            "list_sort",
            FunctionExpression(
                "list_distinct",
                FunctionExpression(
                    "flatten", FunctionExpression("list", ColumnExpression("types"))
                ),
            ),
        )

    return by_value.aggregate(
        [
            *(ColumnExpression(key) for key in keys),
            FunctionExpression("sum", ColumnExpression("occurrences"))
            .cast(BIGINT)
            .alias("count"),
            FunctionExpression("count", value).alias("distinct_count"),
            extreme("min").alias("min"),
            extreme("max").alias("max"),
            types.alias("types"),
        ],
        group,
    ).order(group)


def attribute_names(
    ocel: OCEL,
    entity_type: EntityType,
    attribute_names: list[str] | None = None,
    entity_names: list[str] | None = None,
    drop_constant: bool = False,
) -> list[str]:
    summary = _summary(long_table(ocel, entity_type, attribute_names, entity_names))
    if drop_constant:
        summary = summary.filter(
            ColumnExpression("distinct_count") > ConstantExpression(1)
        )
    return [name for (name,) in summary.select(ColumnExpression("name")).fetchall()]


def attribute_stats(
    ocel: OCEL,
    entity_type: EntityType,
    attribute_names: list[str] | None = None,
    entity_names: list[str] | None = None,
    per_type: bool = False,
) -> list[AttributeStats]:
    summary = _summary(
        long_table(ocel, entity_type, attribute_names, entity_names), per_type
    )
    stats: list[AttributeStats] = []
    for row in summary.select(
        "name, attribute_type, distinct_count, min, max, types"
    ).fetchall():
        name, duck_type, distinct, minimum, maximum, types = row
        value_type = _value_type(duck_type)
        stats.append(
            AttributeStats(
                name=name,
                type=value_type,
                min=_marshal(minimum, value_type),
                max=_marshal(maximum, value_type),
                distinct_values=int(distinct or 0),
                entity_types=types,
            )
        )
    return stats


def list_attributes(
    ocel: OCEL,
    entity_type: EntityType,
    entity_names: list[str] | None = None,
) -> list[AttributeInfo]:
    summary = _summary(long_table(ocel, entity_type, entity_names=entity_names))
    return [
        AttributeInfo(name=name, type=_value_type(duck_type), entity_types=types)
        for name, duck_type, types in summary.select(
            "name, attribute_type, types"
        ).fetchall()
    ]


def _present(value: Expression) -> Expression:
    return CaseExpression(absent(value), ConstantExpression(None)).otherwise(value)


def attribute_values(
    ocel: OCEL,
    entity_type: EntityType,
    attribute: str,
    entity_names: list[str] | None = None,
    at: Kind | datetime = "first",
) -> AttributeRows | None:
    value_type = attribute_types(ocel, entity_type).get(attribute)
    if value_type is None:
        return None

    column = ColumnExpression(attribute)

    if entity_type == "events":
        events = ocel.con.table(EVENTS_TABLE)
        if entity_names is not None:
            events = of_activity(events, entity_names)
        return events.select(_present(column).alias("value")), value_type

    objects = ocel.con.table(OBJECTS_TABLE)
    if entity_names is not None:
        objects = of_object_types(objects, entity_names)
    objects = objects.select(ColumnExpression(OID_COL))
    changes = of_objects(
        of_attributes(ocel.con.table(OBJECT_CHANGES_TABLE), [attribute]), objects
    )

    ts = ColumnExpression(TIMESTAMP_COL)
    changed = (~absent(column)) & (ts != EPOCH)
    timestamps = changes.aggregate(
        [
            ColumnExpression(OID_COL),
            FunctionExpression("max", CaseExpression(changed, ts)).alias("timestamp"),
        ],
        ident(OID_COL),
    )
    rows = (
        objects.join(object_values(changes, at), ident(OID_COL), how="left")
        .join(timestamps, ident(OID_COL), how="left")
        .select(_present(column).alias("value"), ColumnExpression("timestamp"))
    )
    return rows, value_type


def _extreme(value: object) -> str | float | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, (int, float)):
        return float(value)
    return str(value)


def attribute_summary(
    rows: DuckDBPyRelation, value_type: ValueType
) -> AttributeSummary:
    dynamic = (
        "coalesce(bool_or(timestamp <> make_timestamp(0)), false)"
        if "timestamp" in rows.columns
        else "false"
    )
    count, missing, distinct, low, high, is_dynamic = rows.aggregate(
        "count(value), count(*) - count(value), count(DISTINCT value), "
        f"min(value), max(value), {dynamic}"
    ).fetchone() or (0, 0, 0, None, None, False)
    return AttributeSummary(
        type=value_type,
        count=count,
        missing=missing,
        distinct_values=distinct,
        min=_extreme(low),
        max=_extreme(high),
        dynamic=bool(is_dynamic),
    )


def attribute_bins(
    rows: duckdb.DuckDBPyRelation, value_type: ValueType, count: int
) -> list[Bin]:
    if value_type not in ("int", "float", "date"):
        return []
    x = "epoch(value)" if value_type == "date" else "value::DOUBLE"
    low, high = rows.query(
        "attribute", f"SELECT min({x}), max({x}) FROM attribute"
    ).fetchone() or (None, None)
    if low is None or high is None:
        return []

    span = high - low
    if value_type == "int":
        width = float(max(1, math.ceil((span + 1) / count)))
        n = int(span // width) + 1
    else:
        n = count if span > 0 else 1
        width = span / n if span > 0 else 1.0

    counts = dict(
        rows.query(
            "attribute",
            f"SELECT least(floor(({x} - {low!r}) / {width!r})::BIGINT, {n - 1}) AS b, "
            f"count(*) FROM attribute WHERE value IS NOT NULL GROUP BY b",
        ).fetchall()
    )

    def bound(value: float) -> float | str:
        if value_type == "date":
            return datetime.fromtimestamp(value, UTC).replace(tzinfo=None).isoformat()
        return value

    return [
        Bin(
            start=bound(low + i * width),
            end=bound(high if i == n - 1 else low + (i + 1) * width),
            count=int(counts.get(i, 0)),
        )
        for i in range(n)
    ]


def attribute_counts(
    rows: duckdb.DuckDBPyRelation,
    regex: str | None = None,
    search: str | None = None,
    listed: list[str] | None = None,
    limit: int = 200,
) -> AttributeValues:
    conditions = ["value IS NOT NULL"]
    if regex is not None:
        conditions.append(f"regexp_matches(value, {literal(regex)})")
    if search:
        conditions.append(f"contains(lower(value), lower({literal(search)}))")
    if listed is not None:
        conditions.append(
            f"value IN ({', '.join(literal(value) for value in listed) or 'NULL'})"
        )
    matched = rows.query(
        "attribute",
        f"SELECT value FROM (SELECT value::VARCHAR AS value FROM attribute) "
        f"WHERE {' AND '.join(conditions)}",
    )
    count, distinct = matched.query(
        "matched", "SELECT count(*), count(DISTINCT value) FROM matched"
    ).fetchone() or (0, 0)
    frequent = matched.query(
        "matched",
        "SELECT value, count(*) AS n FROM matched GROUP BY value "
        f"ORDER BY n DESC, value LIMIT {int(limit)}",
    ).fetchall()
    return AttributeValues(
        count=count,
        distinct_values=distinct,
        values=[AttributeValueCount(value=value, count=n) for value, n in frequent],
    )
