"""Export the OCEL, or a flattened XES log, in a task.

``exportOCEL`` writes the log, and the two XES routes flatten a chosen object type
into a per-object trace log. Each starts a task and returns the task's id.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Query
from ocelescope.ocel.constants.misc import OCELFileExtensions
from ocelescope_backend.app.dependencies import ApiSession
from ocelescope_backend.app.internal.tasks.system_tasks import export_ocel, export_xes

router = APIRouter()


@router.post("/{ocel_id}/export", summary="Export OCEL", operation_id="exportOCEL")
def start_ocel_export(
    session: ApiSession,
    ocel_id: str,
    ext: OCELFileExtensions = ".json",
    ocel_version: Literal["original", "filtered"] | None = "filtered",
) -> str:
    return export_ocel.submit(
        session,
        ocel=session.get_ocel(ocel_id).task_input(
            use_original=ocel_version == "original"
        ),
        file_name=session.get_ocel(ocel_id).name + ext,
    )


@router.post(
    "/{ocel_id}/export/xes",
    summary="Export OCEL as a xes",
    operation_id="exportFlatLog",
)
def start_flat_log_export(
    session: ApiSession, ocel_id: str, object_type_name: str
) -> str:
    return export_xes.submit(
        session,
        ocel=session.get_ocel(ocel_id).task_input(),
        object_type=object_type_name,
        file_name=f"{session.get_ocel(ocel_id).name}_{object_type_name}.xes",
    )


@router.post(
    "/{ocel_id}/objects/variants/export/xes",
    summary="Export selected object variants as a flat XES log",
    description=(
        "Filters the OCEL to the objects of `object_type` that follow any of the "
        "given `variant_ids`, then flattens that sub-log by `object_type` into a "
        "XES file (one trace per object)."
    ),
    operation_id="exportVariantFlatLog",
)
def start_variant_flat_log_export(
    session: ApiSession,
    ocel_id: str,
    object_type: str,
    variant_ids: Annotated[list[str], Query(min_length=1)],
) -> str:
    return export_xes.submit(
        session,
        ocel=session.get_ocel(ocel_id).task_input(),
        object_type=object_type,
        file_name=f"{session.get_ocel(ocel_id).name}_{object_type}.xes",
        variant_ids=variant_ids,
    )
