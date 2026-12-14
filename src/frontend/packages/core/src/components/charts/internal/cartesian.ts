import type { Trace } from "./Plot";
import { paint, toSeries } from "./series";
import type { Drawn } from "./useChart";

export const cartesian = (
  { rows, x, y, series, colorOf }: Drawn,
  mark: Trace,
  horizontal = false,
  colorByPoint = true,
): Trace[] => {
  const groups = toSeries({ rows, x, y, series });

  return groups.map((group) => {
    const color = paint(group, colorOf, colorByPoint && groups.length === 1);
    const line = (mark.line ?? {}) as Record<string, unknown>;
    const marker = (mark.marker ?? {}) as Record<string, unknown>;
    return {
      ...mark,
      name: group.name,
      orientation: horizontal ? "h" : "v",
      x: horizontal ? group.values : group.labels,
      y: horizontal ? group.labels : group.values,
      marker: { ...marker, ...(color && { color }) },
      ...(typeof color === "string" && mark.line
        ? { line: { ...line, color } }
        : {}),
    };
  });
};

export const traceCount = (props: Drawn) => toSeries(props).length;
