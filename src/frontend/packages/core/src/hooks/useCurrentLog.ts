import { useGetOcels, useLogs } from "@ocelescope/api-base";
import { useEffect, useMemo } from "react";
import useCurrentLogStore, { type CurrentLog } from "../store/currentOcelStore";

export const OCEL_FORMAT = "ocel";

/** All logs of the session, OCELs first, as `{ id, format }`. */
const useSessionLogs = () => {
  const { data: ocels = [], isSuccess: ocelsLoaded } = useGetOcels();
  const { data: logs = [], isSuccess: logsLoaded } = useLogs();

  const all = useMemo<CurrentLog[]>(
    () => [
      ...ocels.map(({ id }) => ({ id, format: OCEL_FORMAT })),
      ...logs.map(({ id, format }) => ({ id, format })),
    ],
    [ocels, logs],
  );

  return { logs: all, isSuccess: ocelsLoaded && logsLoaded };
};

/** The log selected in the header, keeping it valid as logs come and go. */
export const useCurrentLog = () => {
  const { logs, isSuccess } = useSessionLogs();
  const { log, setLog, clearLog } = useCurrentLogStore();

  useEffect(() => {
    if (!isSuccess) {
      return;
    }

    const current = log && logs.find(({ id }) => id === log.id);
    if (current) {
      return;
    }

    if (logs[0]) {
      setLog(logs[0]);
    } else if (log) {
      clearLog();
    }
  }, [log, logs, isSuccess, setLog, clearLog]);

  return { log, setCurrentLog: setLog };
};
