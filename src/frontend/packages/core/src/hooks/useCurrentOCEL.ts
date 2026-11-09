import { useCallback } from "react";
import { OCEL_FORMAT, useCurrentLog } from "./useCurrentLog";

/** The current log's id if it is an OCEL, else `null`. */
export const useCurrentOcel = () => {
  const { log, setCurrentLog } = useCurrentLog();

  const setCurrentOcel = useCallback(
    (id: string) => setCurrentLog({ id, format: OCEL_FORMAT }),
    [setCurrentLog],
  );

  return {
    id: log?.format === OCEL_FORMAT ? log.id : null,
    setCurrentOcel,
  };
};
