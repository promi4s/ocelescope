import type { GraphEdge, GraphNode } from "@ocelescope/api-base";
import type { Edge, Node } from "@xyflow/react";
import type { VisualizationByType } from "../../../../../types";

export type GraphVisualization = VisualizationByType<"graph">;

export type Point = { x: number; y: number };

export type ModelNode = GraphNode & { id: string };
export type ModelEdge = GraphEdge & { id: string };

export type GraphModel = {
  nodes: ModelNode[];
  edges: ModelEdge[];
};

// "spline" points are cubic Bézier triples: [P0, c1, c2, P1, c3, c4, P2, …]
export type EdgeRouteKind = "polyline" | "spline";

export type EdgeRoute = {
  kind: EdgeRouteKind;
  points: Point[];
  // Graphviz's `s,`/`e,` arrow anchors, which sit outside the spline points.
  startAnchor: Point | null;
  endAnchor: Point | null;
  labelPosition: Point | null;
};

export type LayoutResult = {
  positions: Record<string, Point>;
  routes: Record<string, EdgeRoute>;
};

// React Flow requires node/edge `data` to be an index-signature object, so each
// data type is intersected with `Record<string, unknown>`.

export type NodeData = { model: ModelNode } & Record<string, unknown>;
export type RenderNode = Node<NodeData, "node">;

export type EdgeLayout = {
  path: string;
  startPoint: Point | null;
  endPoint: Point | null;
  labelPosition: Point | null;
};

export type EdgeData = {
  model: ModelEdge;
  layout: EdgeLayout | null;
} & Record<string, unknown>;
export type RenderEdge = Edge<EdgeData, "graphflow">;

export class GraphError extends Error {
  details: string[] | undefined;

  constructor(message: string, details?: string[]) {
    super(message);
    this.name = "GraphError";
    this.details = details;
  }
}

export const toGraphError = (error: unknown): GraphError =>
  error instanceof GraphError
    ? error
    : new GraphError("Graph rendering failed.", [
        error instanceof Error ? error.message : String(error),
      ]);

export const DEFAULT_COLORS = {
  edge: "#555555",
  place: "#aec6e8",
  transition: "#ffffff",
  transitionBorder: "#333",
  text: "#1a1a1a",
} as const;
export const MARKING_DOT_SIZE = 12;
export const FIT_VIEW_PADDING = 0.15;

export const DEFAULT_NODE_WIDTH = 120;
export const DEFAULT_NODE_HEIGHT = 40;
