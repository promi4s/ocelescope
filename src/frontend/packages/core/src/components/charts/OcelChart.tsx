import { AsyncBoundary, EmptyState } from "@r4pm/components";
import { useOcelQuery } from "../../hooks/useOcelQuery";
import type { OcelChartProps } from ".";
import { SqlChart } from "./SqlChart";

export const OcelChart = ({
  sql,
  parameters,
  ocelVersion = "filtered",
  enabled = true,
  height = 320,
  ...chart
}: OcelChartProps) => {
  const query = useOcelQuery({ sql, parameters, ocelVersion, enabled });

  return (
    <div style={{ height, width: "100%" }}>
      {query.ocelId ? (
        <AsyncBoundary
          status={query}
          loadingLabel="Querying the OCEL…"
          errorTitle="The query failed"
          onRetry={() => void query.refetch()}
        >
          {(data) => <SqlChart {...chart} data={data} />}
        </AsyncBoundary>
      ) : (
        <EmptyState
          title="No OCEL selected"
          description="Import or select an OCEL to run this chart's query."
        />
      )}
    </div>
  );
};
