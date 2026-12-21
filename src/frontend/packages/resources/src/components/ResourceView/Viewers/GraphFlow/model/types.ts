import type { NodeShape, ShapeNode } from "@grkmr/freeflow";
import type { GraphNode } from "@ocelescope/api-base";
import type { VisualizationByType } from "../../../../../types";

export type GraphVisualization = VisualizationByType<"graph">;

export type GraphFlowNodeType = ShapeNode<
  NodeShape,
  { model: GraphNode },
  "graph"
>;

export const DEFAULT_COLORS = {
  edge: "#555555",
  transition: "#ffffff",
  text: "#1a1a1a",
} as const;
export const MARKING_DOT_SIZE = 12;
export const FIT_VIEW_PADDING = 0.15;
