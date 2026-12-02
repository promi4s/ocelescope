import { env } from "@ocelescope/api-client";
import { create } from "zustand";
import { persist } from "zustand/middleware";

/** The log users work on: an OCEL (`format: "ocel"`) or a log of a module format. */
export type CurrentLog = { id: string; format: string };

type CurrentLogStore = {
  log: CurrentLog | null;
  setLog: (log: CurrentLog) => void;
  clearLog: () => void;
};

const useCurrentLogStore = create<CurrentLogStore>()(
  persist(
    (set) => ({
      log: null,
      setLog: (log) => set({ log }),
      clearLog: () => set({ log: null }),
    }),
    // TODO: Get this from the environment variables
    { name: env.current_ocel_id },
  ),
);

export default useCurrentLogStore;
