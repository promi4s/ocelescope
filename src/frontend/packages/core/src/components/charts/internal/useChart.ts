import { colorForSeed, useViewerConfig } from "@r4pm/components";
import type { ChartProps } from "../types";

export type ColorOfName = (name: string) => string;
export type SelectName = (name: string, point: unknown) => void;

export type Drawn = Pick<ChartProps, "rows" | "x" | "y" | "series"> & {
  colorOf?: ColorOfName;
};

export const useChart = ({
  rows,
  x,
  y,
  series,
  colorScope,
  colorOf,
  onSelect,
}: ChartProps): Drawn & { onSelect?: SelectName } => {
  const config = useViewerConfig({ colorOf, onSelect });
  return {
    rows,
    x,
    y,
    series,
    ...(colorScope && {
      colorOf: (name: string) =>
        config.colorOf?.(colorScope, name) ?? colorForSeed(name),
    }),
    ...(config.onSelect && {
      onSelect: (name: string, point: unknown) =>
        config.onSelect?.({ scope: colorScope ?? x, key: name, data: point }),
    }),
  };
};
