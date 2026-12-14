from __future__ import annotations

from pathlib import Path

import pytest
from ocelescope.resource.tabular import TableNotFoundException

from ocelescope import GenericTable


@pytest.fixture
def csv_path(tmp_path: Path) -> Path:
    path = tmp_path / "data.csv"
    path.write_text("id,amount,paid\na,1.5,true\nb,2.0,false\n")
    return path


def test_csv_keeps_every_column_with_its_type(csv_path: Path) -> None:
    resource = GenericTable.from_csv(csv_path)

    assert GenericTable.table.get_extra_columns(resource.con) == [
        ("id", "str"),
        ("amount", "float"),
        ("paid", "bool"),
    ]
    assert resource.table.order("id").fetchall() == [
        ("a", 1.5, True),
        ("b", 2.0, False),
    ]


def test_csv_resource_survives_the_exchange_format(
    csv_path: Path, tmp_path: Path
) -> None:
    resource = GenericTable.from_csv(csv_path)

    read = GenericTable.read(resource.write(tmp_path / "data"))

    assert read.table.order("id").fetchall() == resource.table.order("id").fetchall()


def test_unreadable_csv_is_rejected(tmp_path: Path) -> None:
    binary = tmp_path / "binary.csv"
    binary.write_bytes(b"\x00\x01\xff")

    with pytest.raises(ValueError):
        GenericTable.from_csv(binary)


def test_resource_needs_a_table() -> None:
    with pytest.raises(TableNotFoundException):
        GenericTable()
