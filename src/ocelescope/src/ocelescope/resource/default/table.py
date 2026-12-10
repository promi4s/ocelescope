from pathlib import Path
from typing import Self

import duckdb

from ocelescope.resource.tabular import Table, TabularResource
from ocelescope.util.sql import ident, literal


class TableResource(TabularResource):
    label = "Table"
    description = "A single table with any columns"

    table = Table([], extra_columns="keep")

    @classmethod
    def from_csv(cls, path: str | Path) -> Self:
        con = duckdb.connect(":memory:")
        try:
            con.sql(
                f"CREATE TABLE {ident(cls.table.table_name)} AS "
                f"FROM read_csv({literal(str(path))}, header = true)"
            )
        except duckdb.Error as error:
            con.close()
            raise ValueError(f"Not a readable CSV: {error}") from error
        return cls(con)
