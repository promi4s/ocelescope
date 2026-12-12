from ocelescope.ocel.constants.pm4py import EID_COL, OID_COL
from ocelescope.ocel.constants.quantity import (
    QEL_ITEM_TYPE,
    QEL_QUANTITY,
    QUANTITY_TABLES,
)
from ocelescope.resource.tabular import Table
from ocelescope.util.sql import ident
from ocelescope_backend.app.modules import OCELExtension

from ocelescope import OCEL


class QEL(OCELExtension):
    name = "qel"
    label = "QEL"

    quantities = Table(
        [(OID_COL, "str"), (QEL_ITEM_TYPE, "str"), (QEL_QUANTITY, "float")]
    )
    quantity_operations = Table(
        [
            (EID_COL, "str"),
            (OID_COL, "str"),
            (QEL_ITEM_TYPE, "str"),
            (QEL_QUANTITY, "float"),
        ]
    )
    quantity_item_properties = Table([(QEL_ITEM_TYPE, "str")])

    @classmethod
    def is_present(cls, ocel: OCEL) -> bool:
        # Every OCEL has the quantity tables, so only rows mark a QEL.
        return any(
            ocel.sql(f"SELECT 1 FROM {ident(table)} LIMIT 1").fetchone() is not None
            for table in QUANTITY_TABLES
        )

    @classmethod
    def validate(cls, ocel: OCEL) -> None:
        super().validate(ocel)
        for table in (cls.quantities, cls.quantity_operations):
            missing = " OR ".join(
                f"{ident(column)} IS NULL" for column, _ in table.schema
            )
            if ocel.sql(
                f"SELECT 1 FROM {ident(table.table_name)} WHERE {missing} LIMIT 1"
            ).fetchone():
                raise ValueError(
                    f"{table.table_name} has a row without an event, object, item type or quantity"
                )
