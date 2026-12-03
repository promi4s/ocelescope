import {
  GraphError,
  type GraphModel,
  type GraphVisualization,
  type LayoutResult,
} from "../model/types";
import { ElkEngine } from "./elk";
import { GraphvizEngine } from "./graphviz";

export type LayoutEngine = {
  run(model: GraphModel): Promise<LayoutResult>;
};

export const selectEngine = (
  visualization: GraphVisualization,
): LayoutEngine => {
  const config = visualization.layout_config;

  switch (config?.type) {
    case "graphviz":
      if (!config.engine) {
        throw new GraphError("Invalid Graphviz layout config.", [
          "Missing Graphviz layout engine.",
        ]);
      }
      return new GraphvizEngine({
        engine: config.engine,
        graphAttrs: config.graphAttrs ?? {},
        nodeAttrs: config.nodeAttrs ?? {},
        edgeAttrs: config.edgeAttrs ?? {},
      });

    case "elk":
      return new ElkEngine({ options: config.options ?? {} });

    default:
      throw new GraphError("Invalid graph layout config.", [
        "Expected an ELK or Graphviz layout config from the backend.",
      ]);
  }
};
