import {
  Box,
  Center,
  type ComboboxItem,
  type ComboboxItemGroup,
  Group,
  Select,
  type SelectProps,
  Tooltip,
  useMantineTheme,
} from "@mantine/core";
import { useGetOcels, useLogs } from "@ocelescope/api-base";
import { CheckIcon, FilterIcon } from "lucide-react";
import { type ComponentProps, useCallback, useMemo } from "react";
import { OCEL_FORMAT, useCurrentLog } from "../../hooks/useCurrentLog";

const iconProps = {
  color: "currentColor",
  opacity: 0.6,
  size: 18,
};

const OCELFilterIcon = ({ size }: { size: number }) => {
  const theme = useMantineTheme();
  return (
    <Tooltip label="A filter is applied to this log">
      <FilterIcon size={size} color={theme.colors.blue[8]} />
    </Tooltip>
  );
};

export const OcelSelect = ({
  value,
  extraGroups = [],
  ...props
}: Omit<ComponentProps<typeof Select<string>>, "data"> & {
  /** Further options, shown in groups below the OCELs. */
  extraGroups?: ComboboxItemGroup<ComboboxItem>[];
}) => {
  const { data: ocels } = useGetOcels();

  const ocelIds = useMemo(
    () =>
      (ocels ?? []).map(({ id, name }) => ({
        value: id,
        label: name,
      })),
    [ocels],
  );

  const filteredOcelIds = useMemo(
    () =>
      (ocels ?? [])
        .filter(({ filter_applied }) => filter_applied)
        .map(({ id }) => id),
    [ocels],
  );

  const renderSelectOption: SelectProps["renderOption"] = useCallback(
    ({ option, checked }) => (
      <Group flex="1" gap="xs" wrap="nowrap" style={{ overflow: "hidden" }}>
        {filteredOcelIds.includes(option.value) && (
          <Center style={{ flexShrink: 0 }}>
            <OCELFilterIcon size={14} />
          </Center>
        )}
        <Box
          flex="1"
          style={{
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
          }}
        >
          {option.label}
        </Box>
        {checked && (
          <Center style={{ flexShrink: 0 }}>
            <CheckIcon {...iconProps} />
          </Center>
        )}
      </Group>
    ),
    [filteredOcelIds],
  );

  return (
    <Select
      leftSection={
        value && filteredOcelIds.includes(value) ? (
          <OCELFilterIcon size={14} />
        ) : undefined
      }
      data={
        extraGroups.length > 0
          ? [{ group: "OCEL", items: ocelIds }, ...extraGroups]
          : ocelIds
      }
      value={value}
      scrollAreaProps={{ styles: { content: { minWidth: 0 } } }}
      {...props}
      renderOption={renderSelectOption}
    />
  );
};

export const CurrentOcelSelect: React.FC = () => {
  const { log, setCurrentLog } = useCurrentLog();
  const { data: logs = [] } = useLogs();

  const logGroups = useMemo(
    () =>
      Object.values(
        logs.reduce<Record<string, ComboboxItemGroup<ComboboxItem>>>(
          (groups, { id, name, format, log_type_label }) => {
            groups[format] ??= { group: log_type_label, items: [] };
            groups[format].items.push({ value: id, label: name });
            return groups;
          },
          {},
        ),
      ),
    [logs],
  );

  return (
    <OcelSelect
      value={log?.id ?? null}
      w={250}
      extraGroups={logGroups}
      onChange={(id) => {
        if (id) {
          setCurrentLog({
            id,
            format: logs.find((log) => log.id === id)?.format ?? OCEL_FORMAT,
          });
        }
      }}
    />
  );
};
