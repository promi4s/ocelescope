import {
  type ExportOCELMutationVariables,
  getDownloadTaskFileQueryKey,
  TaskState,
  useExportOCEL,
  useGetSystemTasks,
  useGetTaskFiles,
} from "@ocelescope/api-base";
import { useDownloadFile } from "@ocelescope/core";
import { useEffect, useMemo, useState } from "react";

type PendingExport = { taskId: string; ocelId: string };

const runningStates = new Set<TaskState>([
  TaskState.PENDING,
  TaskState.STARTED,
]);

export const useOcelExports = (): {
  exportOCEL: (variables: ExportOCELMutationVariables) => void;
  exportingOcelIds: Set<string>;
} => {
  const [pendingExports, setPendingExports] = useState<PendingExport[]>([]);
  const downloadFile = useDownloadFile();

  const { mutate: exportOCEL } = useExportOCEL({
    mutation: {
      onSuccess: (taskId, { ocelId }) =>
        setPendingExports((current) => [...current, { taskId, ocelId }]),
    },
  });

  const { mutate: downloadTaskFiles } = useGetTaskFiles({
    mutation: {
      onSuccess: (files) => {
        for (const { id } of files) {
          void downloadFile(getDownloadTaskFileQueryKey(id)[0]);
        }
      },
    },
  });

  const taskIds = useMemo(
    () => pendingExports.map(({ taskId }) => taskId),
    [pendingExports],
  );

  const { data: tasks } = useGetSystemTasks(
    { task_ids: taskIds, only_running: false },
    { query: { enabled: taskIds.length > 0, refetchInterval: 500 } },
  );

  useEffect(() => {
    const finishedTasks = (tasks ?? []).filter(
      ({ id, state }) => taskIds.includes(id) && !runningStates.has(state),
    );
    if (finishedTasks.length === 0) {
      return;
    }

    const finishedIds = new Set(finishedTasks.map(({ id }) => id));
    setPendingExports((current) =>
      current.filter(({ taskId }) => !finishedIds.has(taskId)),
    );

    for (const { id, state } of finishedTasks) {
      if (state === TaskState.SUCCESS) {
        downloadTaskFiles({ taskId: id });
      }
    }
  }, [tasks, taskIds, downloadTaskFiles]);

  const exportingOcelIds = useMemo(
    () => new Set(pendingExports.map(({ ocelId }) => ocelId)),
    [pendingExports],
  );

  return { exportOCEL, exportingOcelIds };
};
