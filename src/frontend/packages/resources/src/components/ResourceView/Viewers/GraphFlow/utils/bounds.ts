import type { Node } from "@xyflow/react";

export type Rect = { x: number; y: number; width: number; height: number };

const unionRects = (a: Rect, b: Rect): Rect => {
  const x = Math.min(a.x, b.x);
  const y = Math.min(a.y, b.y);
  const right = Math.max(a.x + a.width, b.x + b.width);
  const bottom = Math.max(a.y + a.height, b.y + b.height);
  return { x, y, width: right - x, height: bottom - y };
};

/**
 * Reads the viewport transform directly from the inline style React Flow writes:
 * `transform: translate(Xpx, Ypx) scale(Z)`
 */
const parseViewportTransform = (
  viewportEl: HTMLElement,
): { x: number; y: number; zoom: number } | null => {
  const match = (viewportEl.style.transform ?? "").match(
    /translate\((-?[\d.]+)px,\s*(-?[\d.]+)px\)\s*scale\((-?[\d.]+)\)/,
  );
  if (!match) return null;
  return {
    x: parseFloat(match[1]!),
    y: parseFloat(match[2]!),
    zoom: parseFloat(match[3]!),
  };
};

/**
 * Returns the bounding rect (in flow coordinates) of all nodes plus all
 * rendered edge paths. React Flow's built-in helpers only account for nodes;
 * curved or long edges can extend well outside the node bounds, causing them
 * to be clipped in exports and in fitView.
 *
 * In @xyflow/react v12 each edge is wrapped in its own <svg> (position:
 * absolute), so getBBox() coordinates are not reliably in flow space. Instead
 * we use getBoundingClientRect() on each .react-flow__edge-path element and
 * convert from screen coords back to flow coords via the inverse of the
 * viewport's CSS transform.
 */
export const getContentBounds = (
  nodes: Node[],
  viewportEl: HTMLElement,
  getNodesBounds: (nodes: Node[]) => Rect,
): Rect => {
  const nodeBounds = getNodesBounds(nodes);

  const vt = parseViewportTransform(viewportEl);
  if (!vt || vt.zoom === 0) return nodeBounds;

  // The viewport transform origin is the top-left of the renderer (the
  // viewport element's parent), which is position:absolute inset:0 inside
  // the React Flow container.
  const containerRect = viewportEl.parentElement?.getBoundingClientRect();
  if (!containerRect) return nodeBounds;

  const edgePaths = viewportEl.querySelectorAll<Element>(
    ".react-flow__edge-path",
  );
  if (edgePaths.length === 0) return nodeBounds;

  let combined = nodeBounds;
  for (const path of Array.from(edgePaths)) {
    const rect = path.getBoundingClientRect();
    if (rect.width === 0 && rect.height === 0) continue;
    const flowX = (rect.left - containerRect.left - vt.x) / vt.zoom;
    const flowY = (rect.top - containerRect.top - vt.y) / vt.zoom;
    const flowRight = (rect.right - containerRect.left - vt.x) / vt.zoom;
    const flowBottom = (rect.bottom - containerRect.top - vt.y) / vt.zoom;
    combined = unionRects(combined, {
      x: flowX,
      y: flowY,
      width: flowRight - flowX,
      height: flowBottom - flowY,
    });
  }

  return combined;
};
