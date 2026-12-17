import { ActionIcon, Loader, Menu } from "@mantine/core";
import {
  DownloadIcon,
  EllipsisVerticalIcon,
  EyeIcon,
  PencilIcon,
  TrashIcon,
} from "lucide-react";
import { memo } from "react";
import type { ArtifactRow } from "../types";

type ArtifactActionsMenuProps = {
  artifact: ArtifactRow;
  onRename: (artifact: ArtifactRow) => void;
  onInspect: (id: string) => void;
  onDownload: (id: string, format: string) => void;
  onExportAsXes: (id: string) => void;
  onDelete: (id: string) => void;
};

const ArtifactActionsMenu: React.FC<ArtifactActionsMenuProps> = ({
  artifact,
  onRename,
  onInspect,
  onDownload,
  onExportAsXes,
  onDelete,
}) => {
  const { id, kind, formats, isUploading } = artifact;

  if (isUploading) {
    return <Loader size={20} />;
  }

  const hasDownloads = formats.length > 0 || kind === "ocel";

  return (
    <Menu width={200} position="left-start">
      <Menu.Target>
        <ActionIcon variant="subtle" onClick={(e) => e.stopPropagation()}>
          <EllipsisVerticalIcon size={20} />
        </ActionIcon>
      </Menu.Target>
      <Menu.Dropdown onClick={(e) => e.stopPropagation()}>
        <Menu.Item
          leftSection={<PencilIcon size={16} />}
          onClick={() => onRename(artifact)}
        >
          Rename
        </Menu.Item>
        {kind === "resource" && (
          <Menu.Item
            leftSection={<EyeIcon size={16} />}
            onClick={() => onInspect(id)}
          >
            Inspect
          </Menu.Item>
        )}
        {hasDownloads && (
          <Menu.Sub position="right-start">
            <Menu.Sub.Target>
              <Menu.Sub.Item leftSection={<DownloadIcon size={16} />}>
                Download
              </Menu.Sub.Item>
            </Menu.Sub.Target>
            <Menu.Sub.Dropdown>
              {formats.map(({ suffix, label }) => (
                <Menu.Item key={suffix} onClick={() => onDownload(id, suffix)}>
                  {label === suffix ? suffix : `${label} (${suffix})`}
                </Menu.Item>
              ))}
              {kind === "ocel" && (
                <Menu.Item onClick={() => onExportAsXes(id)}>.xes</Menu.Item>
              )}
            </Menu.Sub.Dropdown>
          </Menu.Sub>
        )}
        <Menu.Divider />
        <Menu.Item
          leftSection={<TrashIcon size={16} color={"red"} />}
          color="red"
          fw="bold"
          onClick={() => onDelete(id)}
        >
          Delete
        </Menu.Item>
      </Menu.Dropdown>
    </Menu>
  );
};

export default memo(ArtifactActionsMenu);
