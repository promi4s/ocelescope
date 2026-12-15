import functools
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any, ClassVar, Literal, Self, overload

import duckdb
import xlsxwriter
from duckdb import (
    CatalogException,
    DuckDBPyConnection,
    DuckDBPyRelation,
    InvalidInputException,
)
from duckdb.sqltypes import DuckDBPyType
from pydantic_core import to_json

from ocelescope.resource.base import (
    EXCHANGE_SUFFIX,
    ResourceBase,
    ResourceMeta,
    ResourceResolver,
)
from ocelescope.resource.export import export
from ocelescope.util.sql import ident, literal

COLUMN_TYPE = Literal[
    "int",
    "float",
    "str",
    "timestamp",
    "bool",
    "date",
]

COLUMN_TYPES_TO_MAP: dict[COLUMN_TYPE, DuckDBPyType] = {
    "int": DuckDBPyType(int),
    "float": DuckDBPyType(float),
    "str": DuckDBPyType(str),
    "timestamp": DuckDBPyType("TIMESTAMP"),
    "bool": DuckDBPyType(bool),
    "date": DuckDBPyType("DATE"),
}

INT_DUCKDB_TYPES = {
    "tinyint",
    "smallint",
    "integer",
    "bigint",
    "hugeint",
    "utinyint",
    "usmallint",
    "uinteger",
    "ubigint",
    "uhugeint",
}
FLOAT_DUCKDB_TYPES = {"float", "double", "decimal"}

MANIFEST_FILE = "manifest.json"
SET_VIEW = "_ocelescope_set"
MAX_SHEET_NAME = 31


def _to_column_type(duckdb_type: DuckDBPyType) -> COLUMN_TYPE:
    type_id = duckdb_type.id
    if type_id in INT_DUCKDB_TYPES:
        return "int"
    if type_id in FLOAT_DUCKDB_TYPES:
        return "float"
    if type_id == "boolean":
        return "bool"
    if type_id == "date":
        return "date"
    if type_id.startswith("timestamp"):
        return "timestamp"
    return "str"


class TabularResourceError(Exception):
    pass


class TableNotFoundException(TabularResourceError):
    def __init__(self, table_name: str):
        super().__init__(f"Table {table_name} not found")


class InvalidSchemaException(TabularResourceError):
    def __init__(
        self,
        table_name: str,
        table_ddl: set[tuple[str, DuckDBPyType]],
        schema_ddl: set[tuple[str, DuckDBPyType]],
    ):
        super().__init__(
            f"Table {table_name} has a incompatible schema ({table_ddl}) of the given Table definition ({schema_ddl})"
        )


class Table:
    def __init__(
        self,
        schema: list[tuple[str, COLUMN_TYPE]],
        extra_columns: Literal["ignore", "keep", "raise"] = "ignore",
    ):
        self.schema = schema
        self.extra_columns = extra_columns

    def __set_name__(self, owner, name):
        self.table_name = name

    @property
    def ddl(self) -> str:
        columns = ", ".join(
            f"{ident(col_name)} {COLUMN_TYPES_TO_MAP[col_type]}"
            for (col_name, col_type) in self.schema
        )

        return f"CREATE TABLE {ident(self.table_name)} ({columns})"

    def validate(self, con: DuckDBPyConnection):
        schema = {
            (col_name, COLUMN_TYPES_TO_MAP[col_type])
            for (col_name, col_type) in self.schema
        }

        try:
            table_desc = {
                (column[0], column[1])
                for column in con.table(self.table_name).description
            }
        except CatalogException:
            raise TableNotFoundException(self.table_name)

        is_valid = (
            schema == table_desc
            if self.extra_columns == "raise"
            else schema <= table_desc
        )
        if not is_valid:
            raise InvalidSchemaException(
                table_name=self.table_name, table_ddl=table_desc, schema_ddl=schema
            )

    def get_extra_columns(
        self, con: DuckDBPyConnection
    ) -> list[tuple[str, COLUMN_TYPE]]:
        """The columns beyond the schema, with their types, if this table keeps any."""
        if self.extra_columns != "keep":
            return []
        declared = {col_name for col_name, _ in self.schema}
        return [
            (column[0], _to_column_type(column[1]))
            for column in con.table(self.table_name).description
            if column[0] not in declared
        ]

    @overload
    def __get__(self, obj: None, owner: type | None = None) -> Self: ...

    @overload
    def __get__(
        self, obj: "TabularResource", owner: type | None = None
    ) -> DuckDBPyRelation: ...

    def __get__(
        self, obj: "TabularResource | None", owner: type | None = None
    ) -> "Self | DuckDBPyRelation":
        if obj is None:
            return self
        return obj.con.table(self.table_name)

    def __set__(self, obj: "TabularResource", value: Any):
        """Replace the table's contents with ``value``.

        ``value`` can be anything DuckDB can scan: a pandas or polars DataFrame,
        an Arrow table or a ``DuckDBPyRelation``. Its schema columns are cast to
        the declared types; any other columns are dropped, unless ``extra_columns``
        is ``"keep"``.
        """
        try:
            obj.con.register(SET_VIEW, value)
        except InvalidInputException:
            if not isinstance(value, DuckDBPyRelation):
                raise
            obj.con.register(SET_VIEW, value.arrow())

        columns = [
            f"CAST({ident(col_name)} AS {COLUMN_TYPES_TO_MAP[col_type]}) AS {ident(col_name)}"
            for (col_name, col_type) in self.schema
        ]
        try:
            if self.extra_columns == "keep":
                declared = {col_name for col_name, _ in self.schema}
                columns += [
                    ident(col_name)
                    for col_name in obj.con.sql(f"FROM {SET_VIEW}").columns
                    if col_name not in declared
                ]
            obj.con.sql(
                f"CREATE OR REPLACE TABLE {ident(self.table_name)} AS SELECT {', '.join(columns)} FROM {SET_VIEW}"
            )
        finally:
            obj.con.unregister(SET_VIEW)


class TabularResource(ResourceBase):
    """A resource whose data lives in DuckDB tables declared as ``Table`` attributes.

    Internal storage is a single ``.duckdb`` file written by :meth:`dump` and
    opened lazily via :meth:`open` or copied into memory by :meth:`load`;
    the exchange format is a zip of Parquet files (one per table) plus a
    ``manifest.json``, written by :meth:`write` and read by :meth:`read`.
    """

    tables: ClassVar[dict[str, Table]] = {}

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        cls.tables = {
            name: attr
            for base in reversed(cls.__mro__)
            for name, attr in vars(base).items()
            if isinstance(attr, Table)
        }

    def __init__(self, con: DuckDBPyConnection | None = None):
        self._con = con or duckdb.connect(":memory:")

        for table in self.tables.values():
            try:
                table.validate(self._con)
            except TableNotFoundException:
                if not table.schema:
                    raise
                self._con.sql(table.ddl)

    @property
    def con(self) -> DuckDBPyConnection:
        return self._con

    @classmethod
    @functools.cache
    def get_schema_hash(cls) -> str:
        schema = {name: table.schema for name, table in sorted(cls.tables.items())}
        return hashlib.sha256(json.dumps(schema).encode()).hexdigest()

    @classmethod
    def open(
        cls,
        path: str | Path,
        resolve: ResourceResolver | None = None,
        read_only: bool = True,
    ) -> Self:
        """Open a file written by :meth:`dump` without loading it into memory."""
        return cls(duckdb.connect(str(path), read_only=read_only))

    @classmethod
    def load(
        cls,
        path: str | Path,
        resolve: ResourceResolver | None = None,
        con: DuckDBPyConnection | None = None,
    ) -> Self:
        """Copy the tables of a file written by :meth:`dump` into ``con`` (in-memory by default)."""
        con = con or duckdb.connect(":memory:")
        con.sql(f"ATTACH {literal(str(path))} AS _load (READ_ONLY)")
        try:
            for name in cls.tables:
                con.sql(f"CREATE TABLE {ident(name)} AS FROM _load.{ident(name)}")
        finally:
            con.sql("DETACH _load")
        return cls(con)

    def dump(self, path: str | Path) -> Path:
        """Persist all tables into a new ``.duckdb`` file."""
        path = Path(path)
        self.con.sql(f"ATTACH {literal(str(path))} AS _save")
        try:
            for name in self.tables:
                self.con.sql(f"CREATE TABLE _save.{ident(name)} AS FROM {ident(name)}")
        finally:
            self.con.sql("DETACH _save")
        return path

    @export(suffix=EXCHANGE_SUFFIX, label="Ocelescope")
    def to_ocelescope(self, path: Path) -> Path:
        """Write the exchange format: a single zip file with ``manifest.json`` + ``<table>.parquet``."""
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path, "w") as zf:
            for name in self.tables:
                file = Path(tmp) / f"{name}.parquet"
                self.con.sql(
                    f"COPY {ident(name)} TO {literal(str(file))} (FORMAT parquet)"
                )
                zf.write(file, file.name)

            zf.writestr(
                MANIFEST_FILE,
                to_json(
                    {
                        "resource": type(self).__name__,
                        "schema_hash": self.get_schema_hash(),
                        "tables": list(self.tables),
                    }
                ),
            )
        return path

    @classmethod
    def detect_schema_hash(cls, path: Path) -> str | None:
        if not zipfile.is_zipfile(path):
            return None

        with zipfile.ZipFile(path) as zf:
            if MANIFEST_FILE not in zf.namelist():
                return None
            return ResourceMeta.model_validate_json(zf.read(MANIFEST_FILE)).schema_hash

    @classmethod
    def read(
        cls,
        path: str | Path,
        resolve: ResourceResolver | None = None,
        con: DuckDBPyConnection | None = None,
    ) -> Self:
        """Read the exchange format into ``con`` (in-memory by default)."""
        path = Path(path)
        con = con or duckdb.connect(":memory:")

        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as zf:
            meta = ResourceMeta.model_validate_json(zf.read(MANIFEST_FILE))
            cls.check_schema_hash(meta.schema_hash, path)

            for name in cls.tables:
                file = Path(zf.extract(f"{name}.parquet", tmp))
                con.sql(
                    f"CREATE TABLE {ident(name)} AS FROM read_parquet({literal(str(file))})"
                )
        return cls(con)

    def close(self) -> None:
        self._con.close()

    @export(suffix=".csv", label="CSV")
    def to_csv(self, path: Path) -> Path:
        """One ``.csv`` for a single table, else a ``.zip`` with one ``.csv`` per table."""
        if len(self.tables) == 1:
            [name] = self.tables
            self.con.table(name).to_csv(str(path))
            return path

        target = path.with_suffix(".zip")
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(target, "w") as zf:
            for name in self.tables:
                file = Path(tmp) / f"{name}.csv"
                self.con.table(name).to_csv(str(file))
                zf.write(file, file.name)
        return target

    @export(suffix=".xlsx", label="Excel")
    def to_xlsx(self, path: Path) -> Path:
        """One workbook with a sheet per table."""
        with xlsxwriter.Workbook(str(path), {"remove_timezone": True}) as workbook:
            for name in self.tables:
                self.con.table(name).pl().write_excel(
                    workbook, worksheet=name[:MAX_SHEET_NAME]
                )
        return path
