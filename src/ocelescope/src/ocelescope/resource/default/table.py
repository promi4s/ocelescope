from pathlib import Path
from typing import Self

import duckdb

from ocelescope.resource.tabular import Table, TabularResource


class GenericTable(TabularResource):
    label = "Table"
    description = "A single table with any columns"

    table = Table([], extra_columns="keep")

    @classmethod
    def from_csv(cls, path: str | Path) -> Self:
        con = duckdb.connect(":memory:")
        try:
            con.read_csv(str(path), header=True).create(cls.table.table_name)
        except duckdb.Error as error:
            con.close()
            raise ValueError(f"Not a readable CSV: {error}") from error
        return cls(con)
