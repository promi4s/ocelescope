import type { EdgeLayout, EdgeRoute, Point } from "../model/types";

export const buildPolylinePath = (points: Point[]): string | null => {
  if (points.length < 2) return null;
  return points
    .map((point, index) => `${index === 0 ? "M" : "L"} ${point.x},${point.y}`)
    .join(" ");
};

export const buildSplinePath = (points: Point[]): string | null => {
  if (points.length < 4 || (points.length - 1) % 3 !== 0) return null;

  let path = `M ${points[0]?.x},${points[0]?.y}`;
  for (let index = 1; index < points.length; index += 3) {
    const c1 = points[index];
    const c2 = points[index + 1];
    const anchor = points[index + 2];
    if (!c1 || !c2 || !anchor) return null;
    path += ` C ${c1.x},${c1.y} ${c2.x},${c2.y} ${anchor.x},${anchor.y}`;
  }
  return path;
};

const stitchAnchors = (
  body: string,
  points: Point[],
  startAnchor: Point | null,
  endAnchor: Point | null,
): string =>
  [
    startAnchor && points[0]
      ? `M ${startAnchor.x},${startAnchor.y} L ${points[0].x},${points[0].y}`
      : null,
    startAnchor ? body.replace(/^M [^C]+/, "") : body,
    endAnchor ? `L ${endAnchor.x},${endAnchor.y}` : null,
  ]
    .filter(Boolean)
    .join(" ");

export const routeToPath = (route: EdgeRoute): string | null => {
  const { kind, points, startAnchor, endAnchor } = route;

  if (kind === "spline") {
    const spline = buildSplinePath(points);
    if (spline) return stitchAnchors(spline, points, startAnchor, endAnchor);
  }

  return buildPolylinePath([
    ...(startAnchor ? [startAnchor] : []),
    ...points,
    ...(endAnchor ? [endAnchor] : []),
  ]);
};

const midpoint = (a: Point, b: Point): Point => ({
  x: (a.x + b.x) / 2,
  y: (a.y + b.y) / 2,
});

export const isDegenerate = (a: Point, b: Point) =>
  Math.hypot(a.x - b.x, a.y - b.y) < 1;

export const straightEdgeLayout = (
  source: Point,
  target: Point,
): EdgeLayout => ({
  path: `M ${source.x},${source.y} L ${target.x},${target.y}`,
  startPoint: source,
  endPoint: target,
  labelPosition: midpoint(source, target),
});
