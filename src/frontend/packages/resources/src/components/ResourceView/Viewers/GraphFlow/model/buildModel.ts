import type { GraphEdge, GraphNode } from "@ocelescope/api-base";
import {
  GraphError,
  type GraphModel,
  type GraphVisualization,
  type ModelEdge,
  type ModelNode,
} from "./types";

const requireNodeId = (node: GraphNode, index: number): ModelNode => {
  if (!node.id) {
    throw new GraphError("Invalid graph node.", [
      `Node at index ${index} is missing an id.`,
    ]);
  }
  return { ...node, id: node.id };
};

const requireEdgeId = (edge: GraphEdge, index: number): ModelEdge => {
  if (!edge.id) {
    throw new GraphError("Invalid graph edge.", [
      `Edge at index ${index} is missing an id.`,
    ]);
  }
  return { ...edge, id: edge.id };
};

export const buildGraphModel = (
  visualization: GraphVisualization,
): GraphModel => ({
  nodes: (visualization.nodes ?? []).map(requireNodeId),
  edges: (visualization.edges ?? []).map(requireEdgeId),
});
