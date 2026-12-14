import { defineConfig } from "@ocelescope/api-config";

export default defineConfig({
  base: {
    output: {
      target: "./src/api/base/index.ts",
      override: {
        operations: {
          getComputedValues: { query: { useQuery: true } },
          getTaskFiles: { query: { useMutation: true } },
        },
      },
    },
  },
  ocel: {
    input: "./ocel.openapi.json",
    output: {
      target: "./src/api/ocel/index.ts",
      override: {
        operations: {
          runSqlQuery: { query: { useQuery: true } },
        },
      },
    },
  },
});
