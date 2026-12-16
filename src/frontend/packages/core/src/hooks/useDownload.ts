import { hideNotification, showNotification } from "@mantine/notifications";
import {
  getDownloadTaskFileQueryKey,
  TaskState,
  useDownloadArtifact,
  useGetSystemTasks,
  useGetTaskFiles,
} from "@ocelescope/api-base";
import { env, useSessionStore } from "@ocelescope/api-client";
import { parse } from "content-disposition-attachment";
import FileSaver from "file-saver";
import { useCallback, useEffect, useRef, useState } from "react";

export const useDownloadFile = () => {
  const { sessionId } = useSessionStore();

  const downloadFile = async (path: string) => {
    try {
      const response = await fetch(path, {
        method: "GET",
        headers: { [env.session_id]: sessionId ?? "" },
      });

      if (!response.ok) {
        throw new Error("Failed to download file");
      }

      const blob = await response.blob();

      const contentDisposition = parse(
        response.headers.get("Content-Disposition") ?? "",
      );

      const fileName = contentDisposition.attachment
        ? contentDisposition.filename
        : "fileName";

      FileSaver.saveAs(blob, fileName);
    } catch {
      showNotification({ color: "red", message: "Download failed." });
    }
  };

  return downloadFile;
};

const runningStates = new Set<TaskState>([
  TaskState.PENDING,
  TaskState.STARTED,
]);

const taskNotificationId = (taskId: string) => `task-download-${taskId}`;

export const useDownloadTaskFiles = (): {
  downloadTaskFiles: (taskId: string) => void;
} => {
  const [taskIds, setTaskIds] = useState<string[]>([]);
  const pendingTaskIds = useRef<string[]>([]);
  const downloadFile = useDownloadFile();

  useEffect(() => {
    pendingTaskIds.current = taskIds;
  }, [taskIds]);

  useEffect(
    () => () => {
      for (const id of pendingTaskIds.current) {
        hideNotification(taskNotificationId(id));
      }
    },
    [],
  );

  const { mutate: downloadFinishedTaskFiles } = useGetTaskFiles({
    mutation: {
      onSuccess: (files) => {
        for (const { id } of files) {
          void downloadFile(getDownloadTaskFileQueryKey(id)[0]);
        }
      },
    },
  });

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
    setTaskIds((current) => current.filter((id) => !finishedIds.has(id)));
    for (const id of finishedIds) {
      hideNotification(taskNotificationId(id));
    }

    for (const { id, state } of finishedTasks) {
      if (state === TaskState.SUCCESS) {
        downloadFinishedTaskFiles({ taskId: id });
      }
    }
  }, [tasks, taskIds, downloadFinishedTaskFiles]);

  const downloadTaskFiles = useCallback((taskId: string) => {
    showNotification({
      id: taskNotificationId(taskId),
      loading: true,
      autoClose: false,
      withCloseButton: false,
      title: "Preparing download",
      message: "The download starts once the task is done.",
    });
    setTaskIds((current) => [...current, taskId]);
  }, []);

  return { downloadTaskFiles };
};

export const useArtifactDownload = (): {
  download: (artifactId: string, format: string) => void;
} => {
  const { downloadTaskFiles } = useDownloadTaskFiles();
  const { mutate: startDownload } = useDownloadArtifact({
    mutation: { onSuccess: downloadTaskFiles },
  });

  const download = useCallback(
    (artifactId: string, format: string) =>
      startDownload({ artifactId, params: { format } }),
    [startDownload],
  );

  return { download };
};
