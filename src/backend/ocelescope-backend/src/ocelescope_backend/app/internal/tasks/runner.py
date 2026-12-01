from __future__ import annotations

import multiprocessing
import os
import shutil
import signal
import tempfile
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from multiprocessing.process import BaseProcess
from pathlib import Path
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from ocelescope_backend.app.internal.config import config
from ocelescope_backend.app.internal.registry import log_registry, resource_registry
from ocelescope_backend.app.internal.tasks import child
from ocelescope_backend.app.internal.tasks.child import WrittenOutput
from ocelescope_backend.app.internal.tasks.inputs import copy_files
from ocelescope_backend.app.internal.tasks.store import (
    TaskRecord,
    TaskState,
    task_store,
)
from ocelescope_backend.app.sse_manager import (
    ErrorNotification,
    InvalidationRequest,
    sse_manager,
)

if TYPE_CHECKING:
    from ocelescope_backend.app.internal.session import Session

PRELOAD = ["ocelescope", "ocelescope_backend.app.internal.tasks.child"]
KILL_TIMEOUT = 5.0

Outcome = tuple[Any, ...] | None


def _now() -> str:
    return datetime.now(tz=UTC).isoformat()


def _signal_group(process: BaseProcess, sig: signal.Signals) -> None:
    if process.pid is None:
        return
    try:
        os.killpg(process.pid, sig)
    except ProcessLookupError:
        if process.is_alive():
            os.kill(process.pid, sig)


def _stop(process: BaseProcess) -> None:
    _signal_group(process, signal.SIGTERM)
    process.join(KILL_TIMEOUT)
    if process.is_alive():
        _signal_group(process, signal.SIGKILL)


class TaskRunner:
    def __init__(self, max_concurrent: int) -> None:
        self._mp = multiprocessing.get_context("forkserver")
        self._mp.set_forkserver_preload(PRELOAD)
        self._pool = ThreadPoolExecutor(
            max_workers=max_concurrent, thread_name_prefix="task"
        )
        self._processes: dict[str, BaseProcess] = {}
        self._cancelled: set[str] = set()
        self._task_dirs: set[Path] = set()
        self._lock = threading.Lock()

    def submit(
        self,
        session: Session,
        *,
        function_ref: str,
        name: str,
        arguments: dict[str, Any],
        hidden: bool = False,
        dedupe_key: str | None = None,
    ) -> str:
        task_id = str(uuid4())
        task_dir = Path(tempfile.mkdtemp(prefix=f"ocelescope_task_{task_id}_"))
        try:
            arguments = copy_files(arguments, task_dir)
        except Exception:
            shutil.rmtree(task_dir, ignore_errors=True)
            raise
        record = TaskRecord(
            id=task_id,
            session_id=session.id,
            name=name,
            arguments=arguments,
            dedupe_key=dedupe_key,
        )
        if (stored := task_store.add(record)) is not record:
            shutil.rmtree(task_dir, ignore_errors=True)
            return stored.id
        with self._lock:
            self._task_dirs.add(task_dir)
        self._pool.submit(
            self._supervise, session, record, function_ref, hidden, task_dir
        )
        self._invalidate(session.id)
        return record.id

    def cancel(self, task_id: str) -> None:
        record = task_store.get(task_id)
        if record is None or record.state not in (TaskState.PENDING, TaskState.STARTED):
            return
        with self._lock:
            self._cancelled.add(task_id)
            process = self._processes.get(task_id)
        if process is not None:
            threading.Thread(target=_stop, args=(process,), daemon=True).start()
        record = task_store.get(task_id)
        if record is not None and record.state == TaskState.PENDING:
            task_store.update(task_id, state=TaskState.CANCELLED, finished_at=_now())
            self._invalidate(record.session_id)

    def cancel_session(self, session_id: str) -> None:
        for record in task_store.query(session_id):
            self.cancel(record.id)
        task_store.drop_session(session_id)

    def shutdown(self) -> None:
        with self._lock:
            processes = list(self._processes.values())
            task_dirs = list(self._task_dirs)
        for process in processes:
            _signal_group(process, signal.SIGKILL)
        self._pool.shutdown(wait=False, cancel_futures=True)
        for task_dir in task_dirs:
            shutil.rmtree(task_dir, ignore_errors=True)

    def _is_cancelled(self, task_id: str) -> bool:
        with self._lock:
            return task_id in self._cancelled

    def _invalidate(self, session_id: str) -> None:
        sse_manager.send_safe(session_id, InvalidationRequest(routes=["tasks"]))

    def _supervise(
        self,
        session: Session,
        record: TaskRecord,
        function_ref: str,
        hidden: bool,
        task_dir: Path,
    ) -> None:
        try:
            if self._is_cancelled(record.id):
                return
            outcome, exitcode = self._run_process(
                session, record, function_ref, task_dir
            )
            self._finish(session, record, outcome, exitcode, hidden)
        finally:
            shutil.rmtree(task_dir, ignore_errors=True)
            with self._lock:
                self._task_dirs.discard(task_dir)
                self._cancelled.discard(record.id)
            self._invalidate(session.id)

    def _run_process(
        self,
        session: Session,
        record: TaskRecord,
        function_ref: str,
        task_dir: Path,
    ) -> tuple[Outcome, int | None]:
        reader, writer = self._mp.Pipe(duplex=False)
        process = self._mp.Process(
            target=child.run,
            args=(
                function_ref,
                record.id,
                record.name,
                record.arguments,
                task_dir,
                writer,
            ),
        )
        with self._lock:
            if record.id in self._cancelled:
                return None, None
            process.start()
            self._processes[record.id] = process
        writer.close()
        task_store.update(record.id, state=TaskState.STARTED, started_at=_now())
        self._invalidate(session.id)

        outcome: Outcome = None
        try:
            while outcome is None:
                try:
                    message = reader.recv()
                except EOFError:
                    break
                if message[0] != "notify":
                    outcome = message
                else:
                    sse_manager.send_safe(session.id, message[1])
        finally:
            reader.close()
            process.join()
            with self._lock:
                self._processes.pop(record.id, None)
        return outcome, process.exitcode

    def _finish(
        self,
        session: Session,
        record: TaskRecord,
        outcome: Outcome,
        exitcode: int | None,
        hidden: bool,
    ) -> None:
        if self._is_cancelled(record.id):
            task_store.update(record.id, state=TaskState.CANCELLED, finished_at=_now())
            return
        if outcome is None:
            self._fail(
                session,
                record,
                f"The task process exited unexpectedly (exit code {exitcode})",
                "",
            )
            return
        if outcome[0] == "failed":
            self._fail(session, record, outcome[1], outcome[2])
            return
        try:
            self._commit(session, record, outcome[1], hidden)
        except Exception as exc:
            self._fail(session, record, str(exc), traceback.format_exc())
            return

        task_store.update(record.id, state=TaskState.SUCCESS, finished_at=_now())

    def _fail(
        self, session: Session, record: TaskRecord, message: str, trace: str
    ) -> None:
        task_store.update(record.id, state=TaskState.FAILURE, finished_at=_now())
        sse_manager.send_safe(
            session.id,
            ErrorNotification(
                type="error",
                title=f"Task '{record.name}' failed",
                message=message,
                trace=trace,
            ),
        )

    def _commit(
        self,
        session: Session,
        record: TaskRecord,
        written: list[WrittenOutput],
        hidden: bool,
    ) -> None:
        added: list[WrittenOutput] = []
        try:
            for output in written:
                if output.kind == "ocel":
                    session.register_ocel(
                        output.id,
                        output.path,
                        output.name,
                        source_id=record.id,
                        hidden=hidden,
                    )
                elif output.kind == "log":
                    if output.log_format is None:
                        raise ValueError(f"Output {output.name!r} has no log format")
                    log_registry.get_class(output.log_format)
                    session.register_log(
                        output.id,
                        output.path,
                        output.name,
                        output.log_format,
                        source_id=record.id,
                        hidden=hidden,
                    )
                else:
                    if output.schema_hash is None:
                        raise ValueError(f"Output {output.name!r} has no schema hash")
                    resource_class = resource_registry.get_class(output.schema_hash)
                    if output.imported:
                        with resource_class.open(
                            output.path, resolve=resource_registry.get_class
                        ):
                            pass
                    session.register_resource(
                        output.id,
                        output.path,
                        output.name,
                        output.schema_hash,
                        source_id=record.id,
                        hidden=hidden,
                    )
                added.append(output)
        except Exception:
            for output in added:
                if output.kind == "ocel":
                    session.delete_ocel(output.id)
                elif output.kind == "log":
                    session.delete_log(output.id)
                else:
                    session.delete_resource(output.id)
            raise


task_runner = TaskRunner(config.MAX_CONCURRENT_TASKS)
