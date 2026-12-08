from __future__ import annotations

from pathlib import Path

import pytest
from ocel_testing import build_log
from ocelescope.ocel.constants.tables import EVENTS_TABLE
from ocelescope.util.sql import ident

from ocelescope import OCEL

EXTRA_TABLE = "extra"


@pytest.mark.parametrize("suffix", [".json", ".sqlite", ".xml"])
def test_read_only_log_is_written_with_its_extra_tables(
    tmp_path: Path, suffix: str
) -> None:
    db_path = tmp_path / "log.duckdb"
    with build_log(
        objects=[
            {"id": "order", "type": "order", "attributes": {"price": 1.0}},
            {"id": "item", "type": "item"},
        ],
        events=[{"id": "place", "type": "place"}],
        e2o=[{"source": "place", "target": "order", "qualifier": "placed"}],
        o2o=[{"source": "order", "target": "item", "qualifier": "contains"}],
    ) as log:
        log.con.execute(f"CREATE TABLE {ident(EXTRA_TABLE)} AS SELECT 1 AS value")
        log.con.execute("CREATE TABLE empty_extra (value DOUBLE)")
        log.to_duckdb(db_path)

    target = tmp_path / f"log{suffix}"
    with OCEL.read_duckdb(db_path, read_only=True) as log:
        log.write(target)

    with OCEL.read(target) as written:
        events = written.con.execute(f"SELECT count(*) FROM {ident(EVENTS_TABLE)}")
        assert events.fetchone() == (1,)
        extra = written.con.execute(f"SELECT value FROM {ident(EXTRA_TABLE)}")
        assert extra.fetchall() == [(1,)]
        if suffix == ".json":
            assert ("empty_extra",) not in written.sql("SHOW TABLES").fetchall()
        else:
            assert written.sql("FROM empty_extra").types == ["DOUBLE"]
            assert written.sql("FROM empty_extra").fetchall() == []
