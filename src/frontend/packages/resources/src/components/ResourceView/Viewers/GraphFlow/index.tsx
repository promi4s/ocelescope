import { FreeFlow } from "@grkmr/freeflow";
import { Alert, Box, LoadingOverlay, Modal, Stack } from "@mantine/core";
import { Background } from "@xyflow/react";
import { useMemo, useRef, useState } from "react";
import { Visualization, type VisualizationProps } from "../..";
import type { VisualizationsType } from "../../../../types";
import GraphControls from "./GraphControls";
import { type Annotation, toFreeFlow } from "./model/toFreeFlow";
import GraphFlowNode from "./render/Node";

const nodeTypes = { graph: GraphFlowNode };

const GraphFlow = ({
  visualization,
  isPreview,
  menuItems,
}: VisualizationProps<"graph">) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error>();
  const [annotation, setAnnotation] = useState<Annotation>();
  const containerRef = useRef<HTMLDivElement>(null);

  const { settings, nodes, edges } = useMemo(
    () => toFreeFlow(visualization, setAnnotation),
    [visualization],
  );

  if (error) {
    return (
      <Stack h="100%" justify="center" p="md">
        <Alert color="red" title="Graph layout failed.">
          {error.message}
        </Alert>
      </Stack>
    );
  }

  return (
    <>
      <LoadingOverlay visible={loading} zIndex={10} />
      <div
        ref={containerRef}
        style={{ width: "100%", height: "100%", opacity: loading ? 0 : 1 }}
      >
        <FreeFlow
          {...settings}
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          onLayoutLoading={setLoading}
          onLayoutError={setError}
          nodesConnectable={false}
          elementsSelectable={false}
          zoomOnScroll={!isPreview}
          panOnDrag={!isPreview}
          minZoom={0.05}
          maxZoom={3}
        >
          {!isPreview && <Background color="#e5e7eb" gap={20} size={1} />}
          <GraphControls
            container={containerRef}
            ready={!loading}
            isPreview={isPreview}
            menuItems={menuItems}
          />
        </FreeFlow>
      </div>
      <Modal
        opened={annotation != null}
        onClose={() => setAnnotation(undefined)}
        size="xl"
        centered
      >
        {annotation && (
          <Box h="60vh">
            <Visualization visualization={annotation as VisualizationsType} />
          </Box>
        )}
      </Modal>
    </>
  );
};

export default GraphFlow;
