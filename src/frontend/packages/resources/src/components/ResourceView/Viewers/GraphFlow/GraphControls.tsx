import { ActionIcon, Menu } from "@mantine/core";
import { ControlButton, Controls, useReactFlow } from "@xyflow/react";
import { DownloadIcon, Maximize2Icon } from "lucide-react";
import { type RefObject, useCallback, useEffect } from "react";
import type { VisualizationProps } from "../..";
import { FIT_VIEW_PADDING } from "./model/types";
import { getContentBounds } from "./utils/bounds";
import { downloadPdf, downloadPng, downloadSvg } from "./utils/download";

type GraphControlsProps = {
  container: RefObject<HTMLDivElement | null>;
  ready: boolean;
  menuItems?: VisualizationProps<"graph">["menuItems"] | undefined;
  isPreview?: boolean | undefined;
};

const GraphControls = ({
  container,
  ready,
  menuItems,
  isPreview,
}: GraphControlsProps) => {
  const { fitBounds, getNodes, getNodesBounds } = useReactFlow();

  const fitView = useCallback(() => {
    const viewport = container.current?.querySelector<HTMLElement>(
      ".react-flow__viewport",
    );
    if (!viewport) return;
    void fitBounds(getContentBounds(getNodes(), viewport, getNodesBounds), {
      padding: FIT_VIEW_PADDING,
    });
  }, [container, fitBounds, getNodes, getNodesBounds]);

  useEffect(() => {
    if (!ready) return;
    const frame = requestAnimationFrame(fitView);
    return () => cancelAnimationFrame(frame);
  }, [ready, fitView]);

  const save = (download: typeof downloadPng) => () => {
    if (container.current)
      void download(container.current, getNodes(), getNodesBounds);
  };

  if (isPreview) return null;

  return (
    <Controls showInteractive={false} showFitView={false}>
      <ControlButton onClick={fitView} title="fit view">
        <Maximize2Icon size={11} />
      </ControlButton>
      <Menu position="right" withinPortal={false}>
        <Menu.Target>
          <ActionIcon variant="transparent">
            <DownloadIcon color="black" size={18} />
          </ActionIcon>
        </Menu.Target>
        <Menu.Dropdown>
          <Menu.Item onClick={save(downloadPng)}>PNG</Menu.Item>
          <Menu.Item onClick={save(downloadSvg)}>SVG</Menu.Item>
          <Menu.Item onClick={save(downloadPdf)}>PDF</Menu.Item>
        </Menu.Dropdown>
      </Menu>
      {menuItems?.map((menuItem) => (
        <ControlButton
          key={menuItem.label}
          onClick={menuItem.onClick}
          title={menuItem.label}
        >
          {menuItem.icon}
        </ControlButton>
      ))}
    </Controls>
  );
};

export default GraphControls;
