import { FreeFlow } from "@grkmr/freeflow";
import { Alert, LoadingOverlay, Popover, Stack } from "@mantine/core";
import { Background } from "@xyflow/react";
import { useMemo, useRef, useState } from "react";
import type { VisualizationProps } from "../..";
import type { VisualizationsType } from "../../../../types";
import GraphControls from "./GraphControls";
import { type Annotation, toFreeFlow } from "./model/toFreeFlow";
import { AnnotationDropdown } from "./render/annotation";
import GraphFlowNode from "./render/Node";

const nodeTypes = { graph: GraphFlowNode };

const GraphFlow = ({
  visualization,
  isPreview,
  menuItems,
}: VisualizationProps<"graph">) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error>();
  const [opened, setOpened] = useState<{
    annotation: Annotation;
    x: number;
    y: number;
  }>();
  const containerRef = useRef<HTMLDivElement>(null);

  const { settings, nodes, edges } = useMemo(
    () =>
      toFreeFlow(visualization, (annotation, event) => {
        const bounds = containerRef.current?.getBoundingClientRect();
        setOpened({
          annotation,
          x: event.clientX - (bounds?.left ?? 0),
          y: event.clientY - (bounds?.top ?? 0),
        });
      }),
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
        style={{
          position: "relative",
          width: "100%",
          height: "100%",
          opacity: loading ? 0 : 1,
        }}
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
        <Popover
          opened={opened != null}
          onClose={() => setOpened(undefined)}
          position="right"
          withArrow
          withinPortal
          shadow="md"
        >
          <Popover.Target>
            <div
              style={{
                position: "absolute",
                left: opened?.x,
                top: opened?.y,
                pointerEvents: "none",
              }}
            />
          </Popover.Target>
          {opened && (
            <AnnotationDropdown
              annotation={opened.annotation as VisualizationsType}
              onClose={() => setOpened(undefined)}
            />
          )}
        </Popover>
      </div>
    </>
  );
};

export default GraphFlow;
