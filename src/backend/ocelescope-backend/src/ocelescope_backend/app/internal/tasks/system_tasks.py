import csv
import json
import traceback
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
from ocelescope.ocel import ObjectIdFilter
from ocelescope.util.sql import ident, literal

from ocelescope import OCEL, GenericTable, ResourceBase
from ocelescope_backend.app.internal.config import config
from ocelescope_backend.app.internal.model.upload import (
    UploadExtras,
    XesUploadExtras,
)
from ocelescope_backend.app.internal.tasks.context import task_context
from ocelescope_backend.app.internal.tasks.decorator import task
from ocelescope_backend.app.internal.tasks.outputs import Output, TaskResult
from ocelescope_backend.app.internal.util.archive import (
    ArchiveError,
    classify_archive,
    extract_member,
    validate_archive,
)
from ocelescope_backend.app.sse_manager import ErrorNotification, SystemNotification


def _log_name(file_name: str) -> str:
    name = Path(file_name).stem
    return name[: -len(".ocel")] if name.lower().endswith(".ocel") else name


def _read_log(
    file_path: Path,
    file_name: str,
    xes: bool,
    xes_extras: XesUploadExtras | None = None,
) -> Output:
    name = Path(file_name).stem if xes else _log_name(file_name)
    options = xes_extras or XesUploadExtras()
    ocel = (
        OCEL.read_xes(
            file_path,
            fallback_object_name=options.object_type or "Case",
            type_attribute=options.type_attribute or None,
        )
        if xes
        else OCEL.read(file_path)
    )
    task_context().notify(
        SystemNotification(
            title="XES was uploaded successfully"
            if xes
            else "OCEL successfully uploaded",
            message=f"{name} was uploaded successfully",
            notification_type="info",
        )
    )
    return Output(ocel, name=name)


def _read_resource(file_path: Path, file_name: str) -> Output:
    path = file_path
    if zipfile.is_zipfile(file_path):
        path = file_path.with_suffix(".duckdb")
        with (
            TemporaryDirectory(dir=task_context().work_dir) as tmp,
            zipfile.ZipFile(file_path) as archive,
        ):
            size = sum(member.file_size for member in archive.infolist())
            if size > config.ARCHIVE_MAX_UNCOMPRESSED_BYTES:
                raise ArchiveError("The uploaded resource is too large to unpack")

            manifest = json.loads(archive.read("manifest.json"))
            schema_hash = manifest["schema_hash"]
            con = duckdb.connect(str(path))
            try:
                for table in manifest["tables"]:
                    file = archive.extract(f"{table}.parquet", tmp)
                    con.sql(
                        f"CREATE TABLE {ident(table)} "
                        f"AS FROM read_parquet({literal(file)})"
                    )
            finally:
                con.close()
    else:
        schema_hash = ResourceBase.read_schema_hash(file_path)

    name = Path(file_name).stem
    task_context().notify(
        SystemNotification(
            title="Resource successfully uploaded",
            message=f"{name} uploaded successfully",
            notification_type="info",
        )
    )
    return Output((path, schema_hash), name=name)


_OCEL_CSV_COLUMNS = {"id", "activity", "timestamp"}


def _read_csv(file_path: Path, file_name: str) -> Output:
    with file_path.open(newline="", encoding="utf-8", errors="replace") as file:
        header = next(csv.reader(file), [])
    if _OCEL_CSV_COLUMNS <= set(header) and any(
        column.startswith("ot:") for column in header
    ):
        return _read_log(file_path, file_name, xes=False)

    table = GenericTable.from_csv(file_path)
    name = Path(file_name).stem
    task_context().notify(
        SystemNotification(
            title="Table successfully uploaded",
            message=f"{name} uploaded successfully",
            notification_type="info",
        )
    )
    return Output(table, name=name)


@task(name="importOCEL")
def import_ocel(
    file_path: Path, file_name: str, extras: UploadExtras | None = None
) -> TaskResult:
    return _read_log(file_path, file_name, xes=False)


@task(name="importXES")
def import_xes(
    file_path: Path, file_name: str, extras: UploadExtras | None = None
) -> TaskResult:
    xes_extras = extras if isinstance(extras, XesUploadExtras) else None
    return _read_log(file_path, file_name, xes=True, xes_extras=xes_extras)


@task(name="importCSV")
def import_csv(
    file_path: Path, file_name: str, extras: UploadExtras | None = None
) -> TaskResult:
    return _read_csv(file_path, file_name)


@task(name="importResource")
def import_resource(
    file_path: Path, file_name: str, extras: UploadExtras | None = None
) -> TaskResult:
    return _read_resource(file_path, file_name)


@task(name="importArchive")
def import_archive(
    file_path: Path, file_name: str, extras: UploadExtras | None = None
) -> TaskResult:
    try:
        archive = zipfile.ZipFile(file_path, "r")
    except zipfile.BadZipFile as exc:
        raise ArchiveError("The uploaded file is not a valid zip archive") from exc

    outputs: list[Output] = []
    work_dir = task_context().work_dir
    with archive:
        contents = classify_archive(
            validate_archive(
                archive,
                max_files=config.ARCHIVE_MAX_FILES,
                max_uncompressed_bytes=config.ARCHIVE_MAX_UNCOMPRESSED_BYTES,
            )
        )
        members = sorted(
            (*contents.log_members, *contents.resource_members),
            key=lambda member: member.header_offset,
        )
        for index, member in enumerate(members):
            member_name = Path(member.filename).name
            lower = member_name.lower()
            suffix = ".xes.gz" if lower.endswith(".xes.gz") else Path(lower).suffix
            member_path = work_dir / f"member_{index}{suffix}"
            try:
                extract_member(
                    archive,
                    member,
                    member_path,
                    max_uncompressed_bytes=config.ARCHIVE_MAX_UNCOMPRESSED_BYTES,
                )
                if suffix == ".ocelescope":
                    outputs.append(_read_resource(member_path, member_name))
                elif suffix == ".csv":
                    outputs.append(_read_csv(member_path, member_name))
                else:
                    outputs.append(
                        _read_log(
                            member_path,
                            member_name,
                            xes=suffix in {".xes", ".xes.gz"},
                        )
                    )
            except Exception as exc:
                task_context().notify(
                    ErrorNotification(
                        type="error",
                        title=f"Could not import {member_name}",
                        message=str(exc),
                        trace=traceback.format_exc(),
                    )
                )
    return outputs


@task(name="exportOCEL")
def export_ocel(ocel: OCEL, file_name: str) -> TaskResult:
    path = task_context().work_dir / f"export{Path(file_name).suffix}"
    ocel.write(path)
    return Output(path, name=file_name)


@task(name="exportXES")
def export_xes(
    ocel: OCEL, object_type: str, file_name: str, variant_ids: list[str] | None = None
) -> TaskResult:
    path = task_context().work_dir / "export.xes"
    if variant_ids is None:
        ocel.write_xes(object_type, path)
    else:
        object_ids = ocel.executions.get_variant_object_ids(object_type, variant_ids)
        if not object_ids:
            raise ValueError("No objects were found for the given variants")
        with ocel.filter([ObjectIdFilter(object_ids=object_ids)]) as variant_ocel:
            variant_ocel.write_xes(object_type, path)
    return Output(path, name=file_name)


@task(name="exportResource")
def export_resource(resource: ResourceBase, file_name: str, format: str) -> TaskResult:
    written = resource.write(task_context().work_dir / "export", format)
    return Output(written, name=file_name.removesuffix(format) + written.suffix)


SYSTEM_TASKS = [
    import_ocel,
    import_xes,
    import_csv,
    import_resource,
    import_archive,
    export_ocel,
    export_xes,
    export_resource,
]
