from __future__ import annotations

import pytest
from ocel_testing import build_log
from ocelescope.ocel.filter import ObjectIdFilter


@pytest.mark.parametrize("use_view", [False, True])
def test_extension_rows_follow_surviving_entities(use_view: bool) -> None:
    with build_log(
        objects=[
            {"id": "keep-object", "type": "item"},
            {"id": "drop-object", "type": "item"},
        ],
        events=[
            {"id": "keep-event", "type": "action"},
            {"id": "drop-event", "type": "action"},
        ],
        e2o=[
            {"source": "keep-event", "target": "keep-object", "qualifier": ""},
            {"source": "drop-event", "target": "drop-object", "qualifier": ""},
        ],
    ) as log:
        log.con.execute("""
            CREATE TABLE "readings" AS
            SELECT
                reading,
                event_id AS "ocel:eid",
                object_id AS "ocel:oid"
            FROM (VALUES
                (1, 'keep-event', 'keep-object'),
                (2, 'keep-event', 'drop-object'),
                (3, 'drop-event', NULL),
                (4, NULL, 'keep-object'),
                (5, NULL, 'drop-object'),
                (6, NULL, NULL)
            ) AS measurements(reading, event_id, object_id)
        """)
        log.con.execute("""
            CREATE TABLE tags AS SELECT "ocel:oid" FROM objects;
            CREATE TABLE plant_info AS SELECT 'north' AS site;
            INSERT INTO quantity_operations VALUES ('drop-event', 'drop-object', 'item', 2);
        """)

        if use_view:
            filtered = log.filter([ObjectIdFilter(object_ids=["keep-object"])])
        else:
            log.con.execute("""DELETE FROM objects WHERE "ocel:oid" = 'drop-object'""")
            log.clean()
            filtered = log

        try:
            assert filtered.sql(
                "SELECT reading FROM readings ORDER BY reading"
            ).fetchall() == [
                (1,),
                (4,),
                (6,),
            ]
            assert filtered.sql("FROM tags").fetchall() == [("keep-object",)]
            assert filtered.sql("FROM plant_info").fetchall() == [("north",)]
            assert filtered.sql(
                'SELECT "ocel:eid" FROM quantity_operations'
            ).fetchall() == [("drop-event",)]
        finally:
            if use_view:
                filtered.close()
