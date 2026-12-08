"""Quantity-extension info."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from ocelescope_backend.app.dependencies import ocel_with

from ocelescope import OCEL
from ocelescope_module_ocel.models import QuantityInfo
from ocelescope_module_ocel.qel import QEL

router = APIRouter()
ApiQEL = Annotated[OCEL, Depends(ocel_with(QEL))]


@router.get("/{ocel_id}/quantity/info", operation_id="QuantityInfo")
def get_quantity_info(ocel: ApiQEL) -> QuantityInfo:
    return QuantityInfo.from_ocel(ocel)
