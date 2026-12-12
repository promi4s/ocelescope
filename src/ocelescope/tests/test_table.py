import duckdb
import pytest
from ocelescope.resource.tabular import InvalidSchemaException, Table


class Readings:
    readings = Table([("sensor", "str"), ("value", "float")])


@pytest.mark.parametrize("value", ["2", "2.5", "2.5::FLOAT"])
def test_float_column_takes_any_number(value: str) -> None:
    con = duckdb.connect()
    con.execute(f"CREATE TABLE readings AS SELECT 'a' AS sensor, {value} AS value")
    Readings.readings.validate(con)


def test_int_column_rejects_floats() -> None:
    class Counts:
        counts = Table([("value", "int")])

    con = duckdb.connect()
    con.execute("CREATE TABLE counts AS SELECT 2.5 AS value")
    with pytest.raises(InvalidSchemaException):
        Counts.counts.validate(con)
