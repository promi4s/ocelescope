import type { ViewerConfig } from "@r4pm/components";
import dynamic from "next/dynamic";
import type { AreaChartProps } from "./AreaChart";
import type { BarChartProps } from "./BarChart";
import type { HistogramChartProps } from "./HistogramChart";
import type { LineChartProps } from "./LineChart";
import type { PieChartProps } from "./PieChart";
import type { ScatterChartProps } from "./ScatterChart";
import type { SunburstChartProps } from "./SunburstChart";
import type { ChartOptions, SqlChartProps } from "./types";

export type { AreaChartProps } from "./AreaChart";
export type { BarChartProps } from "./BarChart";
export type { HistogramChartProps } from "./HistogramChart";
export type { LineChartProps } from "./LineChart";
export type { PieChartProps } from "./PieChart";
export type { ScatterChartProps } from "./ScatterChart";
export type { SunburstChartProps } from "./SunburstChart";
export type {
  CartesianChartProps,
  ChartOptions,
  ChartProps,
  ChartType,
  Row,
  Series,
  SqlChartProps,
  Table,
} from "./types";

export type OcelChartProps = {
  /** DuckDB SQL over the OCEL's stored tables: `events`, `objects`, `e2o`,
   * `o2o`, `object_changes`. One `SELECT`; the backend refuses anything else. */
  sql: string;
  /** Values bound to the query's `?` placeholders. Bind them here rather than
   * building the SQL by hand. */
  parameters?: unknown[];
  /** Defaults to the filtered log, which is what the rest of the app shows. */
  ocelVersion?: "filtered" | "original";
  /** Hold the query back, e.g. until the user has picked an activity. */
  enabled?: boolean;
} & ChartOptions &
  ViewerConfig;

// Plotly reads `document` while it loads, so every chart is browser-only - the
// same boundary the other r4pm viewers are mounted behind.
const browserOnly = <Props,>(load: () => Promise<React.ComponentType<Props>>) =>
  dynamic<Props>(load, { ssr: false });

export const BarChart = browserOnly<BarChartProps>(() =>
  import("./BarChart").then((module) => module.BarChart),
);

export const HistogramChart = browserOnly<HistogramChartProps>(() =>
  import("./HistogramChart").then((module) => module.HistogramChart),
);

export const LineChart = browserOnly<LineChartProps>(() =>
  import("./LineChart").then((module) => module.LineChart),
);

export const AreaChart = browserOnly<AreaChartProps>(() =>
  import("./AreaChart").then((module) => module.AreaChart),
);

export const ScatterChart = browserOnly<ScatterChartProps>(() =>
  import("./ScatterChart").then((module) => module.ScatterChart),
);

export const PieChart = browserOnly<PieChartProps>(() =>
  import("./PieChart").then((module) => module.PieChart),
);

export const SunburstChart = browserOnly<SunburstChartProps>(() =>
  import("./SunburstChart").then((module) => module.SunburstChart),
);

export const SqlChart = browserOnly<SqlChartProps>(() =>
  import("./SqlChart").then((module) => module.SqlChart),
);

export const OcelChart = browserOnly<OcelChartProps>(() =>
  import("./OcelChart").then((module) => module.OcelChart),
);
