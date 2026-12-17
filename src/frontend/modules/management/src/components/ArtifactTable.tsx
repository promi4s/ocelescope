import {
  ActionIcon,
  Badge,
  Group,
  MultiSelect,
  TextInput,
  Title,
  Tooltip,
} from "@mantine/core";
import { useDebouncedValue } from "@mantine/hooks";
import { generateColor } from "@marko19907/string-to-color";
import {
  useDeleteArtifact,
  useExportFlatLog,
  useGetArtifacts,
  useGetOcels,
  useGetSystemTasks,
  useRenameArtifact,
} from "@ocelescope/api-base";
import {
  FullScreenUpload,
  UploadSection,
  useArtifactDownload,
  useDownloadTaskFiles,
  useInvalidate,
} from "@ocelescope/core";
import { ResourceModal } from "@ocelescope/resources";
import { CheckIcon, FilterIcon, SearchIcon, XIcon } from "lucide-react";
import {
  DataTable,
  type DataTableColumn,
  type DataTableSortStatus,
} from "mantine-datatable";
import { useCallback, useMemo, useState } from "react";
import type { ArtifactRow } from "../types";
import dayjs, { formatDateTime } from "../util/dayjs";
import ArtifactActionsMenu from "./ArtifactActionsMenu";
import { XESExportWindow } from "./XESExportWindow";

const ArtifactTable: React.FC = () => {
  const { data: artifacts = [] } = useGetArtifacts();
  const { data: ocels = [] } = useGetOcels();

  const { data: tasks = [] } = useGetSystemTasks({
    only_running: true,
    task_names: ["importOCEL", "importXES"],
  });

  const invalidate = useInvalidate();

  const [exportOcelId, setExportOcelId] = useState<string | undefined>(
    undefined,
  );

  const { downloadTaskFiles } = useDownloadTaskFiles();
  const { mutate: exportFlatLog } = useExportFlatLog({
    mutation: { onSuccess: downloadTaskFiles },
  });
  const { download } = useArtifactDownload();

  const { mutate: deleteArtifact } = useDeleteArtifact({
    mutation: {
      onSuccess: () => invalidate(["artifacts", "ocels", "resources"]),
    },
  });
  const { mutate: renameArtifact } = useRenameArtifact({
    mutation: {
      onSuccess: () => invalidate(["artifacts", "ocels", "resources"]),
    },
  });

  const deleteRow = useCallback(
    (id: string) => deleteArtifact({ artifactId: id }),
    [deleteArtifact],
  );

  const [renamedArtifact, setRenamedArtifact] = useState<
    { id: string; value: string } | undefined
  >(undefined);

  const [viewedResource, setViewedResource] = useState<string | undefined>();

  const [searchedName, setSearchedName] = useState<string | null>(null);
  const [debouncedSearch] = useDebouncedValue(searchedName, 200);

  const allRows: ArtifactRow[] = useMemo(() => {
    const filteredOcelIds = new Set(
      ocels.filter(({ filter_applied }) => filter_applied).map(({ id }) => id),
    );

    const artifactRows = artifacts.map<ArtifactRow>(
      ({ id, name, kind, types, formats, created_at }) => ({
        id,
        name,
        kind,
        types,
        formats,
        createdAt: dayjs(created_at).toISOString(),
        isFiltered: filteredOcelIds.has(id),
      }),
    );

    const uploadRows = tasks.map<ArtifactRow>(
      ({ id, file_name, created_at }) => ({
        id,
        name: file_name,
        kind: "ocel",
        types: ["OCEL"],
        formats: [],
        createdAt: dayjs(created_at).toISOString(),
        isUploading: true,
      }),
    );

    return [...artifactRows, ...uploadRows];
  }, [artifacts, ocels, tasks]);

  const allTypes = useMemo(
    () => [...new Set(allRows.flatMap(({ types }) => types))],
    [allRows],
  );

  const [includedTypes, setIncludedTypes] = useState<string[]>([]);

  const [sortStatus, setSortStatus] = useState<
    DataTableSortStatus<ArtifactRow>
  >({
    columnAccessor: "createdAt",
    direction: "desc",
  });

  const rows: ArtifactRow[] = useMemo(() => {
    const searchTerm = debouncedSearch?.trim().toLowerCase();
    const included = new Set(includedTypes);

    const { columnAccessor, direction } = sortStatus;
    const sign = direction === "desc" ? -1 : 1;
    return allRows
      .filter(
        ({ name, types }) =>
          (!searchTerm || name.trim().toLowerCase().includes(searchTerm)) &&
          (included.size === 0 || types.some((type) => included.has(type))),
      )
      .sort(
        (a, b) =>
          sign *
          String(a[columnAccessor as keyof ArtifactRow] ?? "").localeCompare(
            String(b[columnAccessor as keyof ArtifactRow] ?? ""),
            undefined,
            { numeric: true, sensitivity: "base" },
          ),
      );
  }, [allRows, sortStatus, debouncedSearch, includedTypes]);

  const startRename = useCallback(
    ({ id, name }: ArtifactRow) => setRenamedArtifact({ id, value: name }),
    [],
  );
  const exportOcelAsXes = useCallback(
    (id: string, objectType: string) =>
      exportFlatLog({ ocelId: id, params: { object_type_name: objectType } }),
    [exportFlatLog],
  );

  const columns = useMemo<DataTableColumn<ArtifactRow>[]>(
    () => [
      {
        accessor: "name",
        sortable: true,
        filter: (
          <TextInput
            placeholder="Search by name ..."
            leftSection={<SearchIcon size={16} />}
            rightSection={
              <ActionIcon
                size={"sm"}
                variant="transparent"
                c="dimmed"
                onClick={() => setSearchedName(null)}
              >
                <XIcon size={14} />
              </ActionIcon>
            }
            value={searchedName ?? ""}
            onChange={(value) =>
              setSearchedName(value.currentTarget.value ?? null)
            }
          />
        ),
        filtering: !!searchedName,
        render: ({ id, name, isFiltered }) => (
          <>
            {renamedArtifact?.id === id ? (
              <Group>
                <TextInput
                  variant={"unstyled"}
                  value={renamedArtifact.value}
                  style={{
                    borderBottom: "1px solid #9ca3af",
                  }}
                  onChange={(e) => {
                    setRenamedArtifact({ id, value: e.target.value });
                  }}
                />
                <Group gap={"xs"}>
                  <ActionIcon
                    color="green"
                    m={0}
                    onClick={() => {
                      renameArtifact({
                        artifactId: id,
                        params: { new_name: renamedArtifact.value },
                      });
                      setRenamedArtifact(undefined);
                    }}
                  >
                    <CheckIcon size={16} />
                  </ActionIcon>
                  <ActionIcon
                    color="red"
                    m={0}
                    onClick={() => {
                      setRenamedArtifact(undefined);
                    }}
                  >
                    <XIcon size={16} />
                  </ActionIcon>
                </Group>
              </Group>
            ) : (
              <Group gap={6} wrap="nowrap">
                {name}
                {isFiltered && (
                  <Tooltip label="This log has been filtered">
                    <FilterIcon size={14} color="var(--mantine-color-blue-6)" />
                  </Tooltip>
                )}
              </Group>
            )}
          </>
        ),
      },
      {
        accessor: "createdAt",
        sortable: true,
        render: ({ createdAt, isUploading }) =>
          isUploading ? "uploading" : formatDateTime(createdAt),
      },
      {
        accessor: "types",
        sortable: true,
        title: "Type",
        filter: (
          <MultiSelect
            placeholder="Filter by type ..."
            data={allTypes}
            leftSection={<SearchIcon size={16} />}
            value={includedTypes}
            onChange={setIncludedTypes}
            clearable
            searchable
            maw={300}
            comboboxProps={{ withinPortal: false }}
            renderOption={({ option, checked }) => (
              <Group gap={"xs"} wrap="nowrap">
                {checked && <CheckIcon size={14} />}
                <Badge color={generateColor(option.value)}>
                  {option.label}
                </Badge>
              </Group>
            )}
            renderPill={({ option, onRemove, disabled }) => (
              <Badge
                color={generateColor(String(option.value))}
                style={{ cursor: disabled ? undefined : "pointer" }}
                rightSection={!disabled && <XIcon size={12} />}
                onMouseDown={(event) => {
                  event.preventDefault();
                  onRemove?.();
                }}
              >
                {option.label}
              </Badge>
            )}
          />
        ),
        filtering: includedTypes.length > 0,
        render: ({ types }) => (
          <Group gap={4}>
            {types.map((type) => (
              <Badge key={type} color={generateColor(type)}>
                {type}
              </Badge>
            ))}
          </Group>
        ),
      },
      {
        accessor: "",
        textAlign: "right",
        width: "0%",
        render: (artifact) => (
          <ArtifactActionsMenu
            artifact={artifact}
            onRename={startRename}
            onInspect={setViewedResource}
            onDownload={download}
            onExportAsXes={setExportOcelId}
            onDelete={deleteRow}
          />
        ),
      },
    ],
    [
      searchedName,
      renamedArtifact,
      renameArtifact,
      allTypes,
      includedTypes,
      startRename,
      download,
      deleteRow,
    ],
  );

  const hasArtifacts = allRows.length > 0;

  return (
    <>
      {viewedResource && (
        <ResourceModal
          id={viewedResource}
          onClose={() => setViewedResource(undefined)}
        />
      )}
      <XESExportWindow
        key={exportOcelId}
        ocelId={exportOcelId}
        onExport={exportOcelAsXes}
        onClose={() => setExportOcelId(undefined)}
      />
      {hasArtifacts ? (
        <>
          <FullScreenUpload />
          <DataTable<ArtifactRow>
            withTableBorder
            borderRadius={"md"}
            idAccessor={"id"}
            columns={columns}
            sortStatus={sortStatus}
            onSortStatusChange={setSortStatus}
            records={rows}
          />
        </>
      ) : (
        <>
          <Title size={"h3"}>Upload</Title>
          <UploadSection />
        </>
      )}
    </>
  );
};

export default ArtifactTable;
