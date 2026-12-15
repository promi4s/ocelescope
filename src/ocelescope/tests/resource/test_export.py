from __future__ import annotations

import zipfile
from collections.abc import Iterator
from pathlib import Path
from xml.etree import ElementTree

import pm4py
import polars as pl
import pytest
from ocelescope.resource.default.petri_net import Arc, Place, Transition

from ocelescope import (
    GenericTable,
    PetriNet,
    Resource,
    ResourceBase,
    Table,
    TabularResource,
    export,
)

SPREADSHEET_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


class Note(Resource):
    text: str = ""


class TextNote(Note):
    @export(suffix=".txt", label="Text")
    def to_txt(self, path: Path) -> Path:
        path.write_text(self.text)
        return path


class ShoutNote(TextNote):
    @export(suffix=".shout", label="Shout")
    def to_shout(self, path: Path) -> Path:
        path.write_text(self.text.upper())
        return path


class SilentNote(TextNote):
    def to_txt(self, path: Path) -> Path:
        return path


class Ledger(TabularResource):
    accounts = Table([("id", "str")])
    transactions_with_a_name_longer_than_excel_allows = Table(
        [("account", "str"), ("amount", "float")], extra_columns="keep"
    )


@pytest.fixture
def ledger() -> Iterator[Ledger]:
    resource = Ledger()
    resource.accounts = pl.DataFrame({"id": ["a", "b"]})
    resource.transactions_with_a_name_longer_than_excel_allows = pl.DataFrame(
        {"account": ["a", "b"], "amount": [1.5, 2.0], "note": ["rent", "food"]}
    )
    yield resource
    resource.close()


@pytest.fixture
def generic_table(tmp_path: Path) -> Iterator[GenericTable]:
    path = tmp_path / "data.csv"
    path.write_text("id,amount\na,1.5\nb,2.0\n")
    resource = GenericTable.from_csv(path)
    yield resource
    resource.close()


def read_xlsx(path: Path) -> dict[str, list[list[str | None]]]:
    with zipfile.ZipFile(path) as zf:
        shared = ElementTree.fromstring(zf.read("xl/sharedStrings.xml"))
        strings = [
            item.findtext("m:t", namespaces=SPREADSHEET_NS)
            for item in shared.iterfind("m:si", SPREADSHEET_NS)
        ]
        workbook = ElementTree.fromstring(zf.read("xl/workbook.xml"))
        sheets: dict[str, list[list[str | None]]] = {}
        for index, sheet in enumerate(
            workbook.iterfind("m:sheets/m:sheet", SPREADSHEET_NS), start=1
        ):
            rows = ElementTree.fromstring(zf.read(f"xl/worksheets/sheet{index}.xml"))
            sheets[sheet.get("name", "")] = [
                [
                    strings[int(cell.findtext("m:v", "", SPREADSHEET_NS))]
                    if cell.get("t") == "s"
                    else cell.findtext("m:v", namespaces=SPREADSHEET_NS)
                    for cell in row.iterfind("m:c", SPREADSHEET_NS)
                ]
                for row in rows.iterfind("m:sheetData/m:row", SPREADSHEET_NS)
            ]
        return sheets


class TestNativeFormat:
    def test_every_resource_lists_the_ocelescope_format(self) -> None:
        assert list(Note.export_methods()) == [".ocelescope"]

    def test_ocelescope_export_round_trips_through_read(self, tmp_path: Path) -> None:
        note = Note(text="hello")

        written = note.write(tmp_path / "note", format=".ocelescope")

        assert written == tmp_path / "note.ocelescope"
        assert Note.read(written) == note


class TestFormatSelection:
    def test_suffix_of_the_path_picks_the_export_method(self, tmp_path: Path) -> None:
        written = ShoutNote(text="hello").write(tmp_path / "note.shout")

        assert written == tmp_path / "note.shout"
        assert written.read_text() == "HELLO"

    def test_format_overrides_the_suffix_of_the_path(self, tmp_path: Path) -> None:
        written = ShoutNote(text="hello").write(tmp_path / "note.txt", format=".shout")

        assert written == tmp_path / "note.txt.shout"
        assert written.read_text() == "HELLO"

    def test_path_without_suffix_gets_the_format_appended(self, tmp_path: Path) -> None:
        written = TextNote(text="hello").write(tmp_path / "note", format=".txt")

        assert written == tmp_path / "note.txt"

    def test_path_without_suffix_or_format_is_written_as_ocelescope(
        self, tmp_path: Path
    ) -> None:
        written = TextNote(text="hello").write(tmp_path / "note")

        assert written == tmp_path / "note.ocelescope"
        assert TextNote.read(written) == TextNote(text="hello")


class TestExportDecorator:
    def test_decorated_class_exports_with_its_format(self, tmp_path: Path) -> None:
        written = TextNote(text="hello").write(tmp_path / "note", format=".txt")

        assert written == tmp_path / "note.txt"
        assert written.read_text() == "hello"

    def test_subclass_inherits_the_formats_of_its_base(self) -> None:
        assert list(ShoutNote.export_methods()) == [
            ".ocelescope",
            ".txt",
            ".shout",
        ]

    def test_decorating_a_subclass_leaves_its_bases_unchanged(self) -> None:
        assert list(TextNote.export_methods()) == [".ocelescope", ".txt"]
        assert list(Note.export_methods()) == [".ocelescope"]
        assert list(ResourceBase.export_methods()) == []

    def test_undecorated_override_removes_the_format(self) -> None:
        assert list(SilentNote.export_methods()) == [".ocelescope"]

    def test_tabular_resources_list_csv_and_excel(self) -> None:
        assert list(GenericTable.export_methods()) == [
            ".ocelescope",
            ".csv",
            ".xlsx",
        ]

    def test_labels_come_from_the_decorator(self) -> None:
        assert {
            name: method.label for name, method in PetriNet.export_methods().items()
        } == {".ocelescope": "Ocelescope", ".pnml": "PNML"}


class TestUnknownFormat:
    @pytest.mark.parametrize(
        ("resource", "format_name"),
        [(TextNote(), ".shout"), (Note(), ".pdf")],
        ids=["subclass-format-on-base", "unknown-name"],
    )
    def test_export_rejects_a_format_the_class_lacks(
        self, resource: Note, format_name: str, tmp_path: Path
    ) -> None:
        with pytest.raises(ValueError):
            resource.write(tmp_path / f"note{format_name}")


class TestCsvExport:
    def test_single_table_is_written_as_one_csv(
        self, generic_table: GenericTable, tmp_path: Path
    ) -> None:
        written = generic_table.write(tmp_path / "data", format=".csv")

        assert written == tmp_path / "data.csv"
        assert written.read_text() == "id,amount\na,1.5\nb,2.0\n"

    def test_several_tables_are_zipped_as_one_csv_each(
        self, ledger: Ledger, tmp_path: Path
    ) -> None:
        written = ledger.write(tmp_path / "ledger", format=".csv")

        assert written == tmp_path / "ledger.zip"
        with zipfile.ZipFile(written) as zf:
            assert sorted(zf.namelist()) == [
                "accounts.csv",
                "transactions_with_a_name_longer_than_excel_allows.csv",
            ]
            assert zf.read("accounts.csv").decode() == "id\na\nb\n"
            assert (
                zf.read(
                    "transactions_with_a_name_longer_than_excel_allows.csv"
                ).decode()
                == "account,amount,note\na,1.5,rent\nb,2.0,food\n"
            )


class TestExcelExport:
    def test_each_table_becomes_a_sheet_with_its_rows(
        self, ledger: Ledger, tmp_path: Path
    ) -> None:
        written = ledger.write(tmp_path / "ledger", format=".xlsx")

        assert written == tmp_path / "ledger.xlsx"
        assert read_xlsx(written) == {
            "accounts": [["id"], ["a"], ["b"]],
            "transactions_with_a_name_longer": [
                ["account", "amount", "note"],
                ["a", "1.5", "rent"],
                ["b", "2", "food"],
            ],
        }

    def test_timezone_aware_timestamps_are_written(self, tmp_path: Path) -> None:
        path = tmp_path / "times.csv"
        path.write_text("at\n2024-01-01 10:00:00+02:00\n")
        resource = GenericTable.from_csv(path)

        written = resource.write(tmp_path / "times", format=".xlsx")
        resource.close()

        [header, row] = read_xlsx(written)["table"]
        assert header == ["at"]
        assert 45291 <= float(row[0] or "nan") < 45293


class TestPnmlExport:
    def test_pnml_is_readable_by_pm4py(self, tmp_path: Path) -> None:
        petri_net = PetriNet(
            places=[
                Place(name="start", object_type="order"),
                Place(name="end", object_type="order"),
            ],
            transitions=[Transition(name="t", label="ship")],
            arcs=[Arc(source="start", target="t"), Arc(source="t", target="end")],
            initial_marking={"start": 1},
            final_marking={"end": 1},
        )

        written = petri_net.write(tmp_path / "net", format=".pnml")

        assert written == tmp_path / "net.pnml"
        net, initial_marking, final_marking = pm4py.read_pnml(str(written))
        assert {place.name for place in net.places} == {"start", "end"}
        assert {transition.label for transition in net.transitions} == {"ship"}
        assert {(arc.source.name, arc.target.name) for arc in net.arcs} == {
            ("start", "t"),
            ("t", "end"),
        }
        assert {place.name: tokens for place, tokens in initial_marking.items()} == {
            "start": 1
        }
        assert {place.name: tokens for place, tokens in final_marking.items()} == {
            "end": 1
        }
