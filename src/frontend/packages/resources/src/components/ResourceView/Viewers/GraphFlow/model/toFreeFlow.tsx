import {
  EDGE_MARKERS,
  type EdgeType,
  type LayoutSettings,
  type MarkerShape,
  type NodeInput,
} from "@grkmr/freeflow";
import type { GraphEdge, GraphNode } from "@ocelescope/api-base";
import type { MouseEvent } from "react";
import {
  DEFAULT_COLORS,
  type GraphFlowNodeType,
  type GraphVisualization,
} from "./types";

type Attrs = Record<string, string | number | boolean> | null | undefined;
type Arrow = NonNullable<GraphEdge["end_arrow"]>;
export type Annotation = NonNullable<GraphEdge["annotation"]>;

const toStrings = (attrs: Attrs): Record<string, string> =>
  Object.fromEntries(
    Object.entries(attrs ?? {}).map(([key, value]) => [key, String(value)]),
  );

const head = (x: number) => <path d={`M ${x} 1 L 10 5 L ${x} 9 Z`} />;

const MARKERS: Record<Arrow, MarkerShape> = {
  triangle: EDGE_MARKERS.arrowClosed,
  vee: EDGE_MARKERS.arrow,
  chevron: { ...EDGE_MARKERS.arrow, size: 9 },
  tee: EDGE_MARKERS.bar,
  circle: EDGE_MARKERS.circle,
  diamond: EDGE_MARKERS.diamond,
  square: {
    size: 9,
    children: <rect width={10} height={10} fill="currentColor" />,
  },
  "circle-triangle": {
    size: 16,
    children: (
      <g fill="currentColor">
        <circle cx={2} cy={5} r={2} />
        {head(4)}
      </g>
    ),
  },
  "triangle-backcurve": {
    size: 12,
    children: <path d="M 0 1 Q 3 5 0 9 L 10 5 Z" fill="currentColor" />,
  },
  "triangle-tee": {
    size: 14,
    children: (
      <g fill="currentColor" stroke="currentColor">
        <path d="M 1 0 L 1 10" strokeWidth={1.5} />
        {head(3)}
      </g>
    ),
  },
  "triangle-cross": {
    size: 14,
    children: (
      <g fill="currentColor">
        <path
          d="M 0 2 L 3 8 M 3 2 L 0 8"
          stroke="currentColor"
          strokeWidth={1.5}
        />
        {head(4)}
      </g>
    ),
  },
};

const elkRank = (rank: GraphNode["rank"]): Record<string, string> => {
  if (rank === "source")
    return { "elk.layered.layering.layerConstraint": "FIRST" };
  if (rank === "sink")
    return { "elk.layered.layering.layerConstraint": "LAST" };
  if (typeof rank === "number")
    return { "elk.partitioning.partition": String(rank) };
  return {};
};

const graphvizRank = (rank: GraphNode["rank"]): Record<string, string> =>
  rank == null
    ? {}
    : { rank: typeof rank === "number" ? `same:${rank}` : rank };

const layoutOf = (visualization: GraphVisualization) => {
  const config = visualization.layout_config;
  if (config?.type === "graphviz") {
    return {
      settings: {
        layoutEngine: "graphviz",
        layoutOptions: {
          layout: config.engine ?? "dot",
          ...toStrings(config.graphAttrs),
        },
      } satisfies LayoutSettings,
      nodeOptions: (node: GraphNode) => ({
        ...toStrings(config.nodeAttrs),
        ...toStrings(node.layout_attrs),
        ...graphvizRank(node.rank),
      }),
      edgeOptions: (edge: GraphEdge) => ({
        ...toStrings(config.edgeAttrs),
        ...toStrings(edge.layout_attrs),
      }),
    };
  }
  const partitioned = (visualization.nodes ?? []).some(
    ({ rank }) => typeof rank === "number",
  );
  return {
    settings: {
      layoutEngine: "elk",
      layoutOptions: {
        ...(partitioned ? { "elk.partitioning.activate": "true" } : {}),
        ...toStrings(config && "options" in config ? config.options : null),
      },
    } satisfies LayoutSettings,
    nodeOptions: (node: GraphNode) => ({
      ...toStrings(node.layout_attrs),
      ...elkRank(node.rank),
    }),
    edgeOptions: (edge: GraphEdge) => toStrings(edge.layout_attrs),
  };
};

export const toFreeFlow = (
  visualization: GraphVisualization,
  openAnnotation: (annotation: Annotation, event: MouseEvent) => void,
) => {
  const { settings, nodeOptions, edgeOptions } = layoutOf(visualization);

  const nodes: NodeInput<GraphFlowNodeType>[] = (visualization.nodes ?? []).map(
    (node, index) => ({
      id: node.id ?? `node-${index}`,
      type: "graph",
      data: { model: node, shape: node.shape },
      layoutOptions: nodeOptions(node),
    }),
  );

  const edges: EdgeType[] = (visualization.edges ?? []).map((edge, index) => {
    const { annotation } = edge;
    return {
      id: edge.id ?? `edge-${index}`,
      source: edge.source,
      target: edge.target,
      label: edge.label || undefined,
      startLabel: edge.start_label || undefined,
      endLabel: edge.end_label || undefined,
      style: {
        stroke: edge.color ?? DEFAULT_COLORS.edge,
        strokeWidth: edge.style?.bold ? 3 : 1.5,
        strokeDasharray: edge.style?.dashed ? "6 3" : undefined,
      },
      markerStart: edge.start_arrow ? MARKERS[edge.start_arrow] : undefined,
      markerEnd: edge.end_arrow ? MARKERS[edge.end_arrow] : undefined,
      layoutOptions: edgeOptions(edge),
      onClick: annotation
        ? (_, event) => openAnnotation(annotation, event)
        : undefined,
    };
  });

  return { settings, nodes, edges };
};
