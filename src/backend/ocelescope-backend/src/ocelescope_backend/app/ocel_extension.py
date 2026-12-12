from typing import ClassVar

from ocelescope.resource.tabular import Table

from ocelescope import OCEL


def _stored_tables(ocel: OCEL) -> set[str]:
    return {name for (name,) in ocel.con.sql("SHOW TABLES").fetchall()}


class OCELExtension:
    """Schema and optional validation rules for tables stored inside an OCEL."""

    name: ClassVar[str]
    label: ClassVar[str]

    @classmethod
    def _tables(cls) -> dict[str, Table]:
        return {
            name: table
            for name in dir(cls)
            if isinstance(table := getattr(cls, name), Table)
        }

    @classmethod
    def is_present(cls, ocel: OCEL) -> bool:
        """Whether the log has any table of this extension."""
        return not cls._tables().keys().isdisjoint(_stored_tables(ocel))

    @classmethod
    def add_missing_tables(cls, ocel: OCEL) -> None:
        """Create the declared tables the log lacks, empty.

        JSON cannot store an empty table, so it drops them on export.
        """
        stored = _stored_tables(ocel)
        for name, table in cls._tables().items():
            if name not in stored:
                ocel.con.execute(table.ddl)

    @classmethod
    def validate(cls, ocel: OCEL) -> None:
        """Check declared tables. Overrides should call this before custom rules."""
        for table in cls._tables().values():
            table.validate(ocel.con)
