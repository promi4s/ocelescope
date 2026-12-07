import { Button, Modal, Select, Stack } from "@mantine/core";
import { useObjectCounts } from "@ocelescope/api-base";
import { useState } from "react";

export const XESExportWindow: React.FC<{
  ocelId?: string;
  onExport: (ocelId: string, objectType: string) => void;
  onClose: () => void;
}> = ({ ocelId, onExport, onClose }) => {
  const { data: objectCounts } = useObjectCounts(ocelId ?? "", undefined, {
    query: { enabled: !!ocelId },
  });

  const [selectedObjectType, setSelectedObjectType] = useState<string | null>(
    null,
  );

  return (
    <Modal opened={!!ocelId} centered onClose={onClose} title="XES Export">
      <Stack>
        <Select
          required
          label="Select the object type to flatten the log to"
          placeholder="Pick value"
          data={Object.keys(objectCounts ?? {})}
          searchable
          value={selectedObjectType}
          onChange={(newObjectType) => setSelectedObjectType(newObjectType)}
        />
        <Button
          disabled={!selectedObjectType}
          onClick={() => {
            if (ocelId && selectedObjectType) {
              onExport(ocelId, selectedObjectType);
              onClose();
            }
          }}
        >
          Export
        </Button>
      </Stack>
    </Modal>
  );
};
