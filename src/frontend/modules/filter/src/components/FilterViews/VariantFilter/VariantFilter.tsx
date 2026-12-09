import {
  ActionIcon,
  Autocomplete,
  Badge,
  Box,
  Group,
  LoadingOverlay,
  Popover,
  Scroller,
  SegmentedControl,
  Stack,
  Switch,
  Tabs,
  Text,
} from "@mantine/core";
import { useObjectTypes, useObjectVariants } from "@ocelescope/api-base";
import { type StepKind, type StepPanel, viewParams } from "@ocelescope/core";
import type { TraceVariants } from "@r4pm/components";
import { SearchIcon } from "lucide-react";
import { useDisclosure } from "@mantine/hooks";
import dynamic from "next/dynamic";
import { useMemo, useState } from "react";
import type { VariantFilter } from "../../../api/base";

const LogVariants = dynamic(
  () => import("@r4pm/components").then((m) => m.LogVariants),
  { ssr: false },
);

const MODE_OPTIONS = [
  { label: "Include", value: "include" },
  { label: "Exclude", value: "exclude" },
];

const sequenceKey = (activities: string[]) => JSON.stringify(activities);

const ObjectTypeVariants = ({
  ocelId,
  viewId,
  selected,
  onChange,
  objectType,
}: {
  ocelId: string;
  viewId: string | null;
  objectType: string;
  selected: string[][];
  onChange: (selected: string[][]) => void;
}) => {
  const { data, isPending } = useObjectVariants(ocelId, {
    object_type: objectType,
    ...viewParams(viewId),
  });

  const variants = useMemo<TraceVariants | null>(() => {
    if (!data) {
      return null;
    }
    const activities = Array.from(
      new Set(data.variants.flatMap((variant) => variant.activities)),
    );
    const act_to_index = Object.fromEntries(
      activities.map((activity, index) => [activity, index]),
    );
    return {
      activities,
      act_to_index,
      traces: data.variants.map((variant) => [
        variant.activities.map((activity) => act_to_index[activity] ?? 0),
        variant.case_count,
      ]),
    };
  }, [data]);

  const selectedKeys = new Set(selected.map(sequenceKey));
  const initialIndices = (data?.variants ?? []).flatMap((variant, index) =>
    selectedKeys.has(sequenceKey(variant.activities)) ? [index] : [],
  );

  const select = (indices: number[]) => {
    if (!data) {
      return;
    }
    const shown = new Set(
      data.variants.map((variant) => sequenceKey(variant.activities)),
    );
    const next = [
      ...selected.filter((activities) => !shown.has(sequenceKey(activities))),
      ...indices.flatMap((index) => {
        const variant = data.variants[index];
        return variant ? [variant.activities] : [];
      }),
    ];
    const nextKeys = new Set(next.map(sequenceKey));
    if (
      nextKeys.size !== selectedKeys.size ||
      [...nextKeys].some((key) => !selectedKeys.has(key))
    ) {
      onChange(next);
    }
  };

  return (
    <Box pos="relative" flex={1} mih={0} style={{ overflow: "auto" }}>
      <LoadingOverlay visible={isPending || !variants} />
      {data && variants && (
        <LogVariants
          variants={variants}
          numEvents={data.event_count}
          numTraces={data.case_count}
          initialSelectedVariantIndices={initialIndices}
          onSelectionChange={({ variantIndices }) => select(variantIndices)}
        />
      )}
    </Box>
  );
};

const VariantPanel: StepPanel<VariantFilter> = ({
  ocelId,
  viewId,
  step: filter,
  onChange,
}) => {
  const { data: objectTypes } = useObjectTypes(ocelId, viewParams(viewId));
  const [picked, setPicked] = useState<string | null>(null);
  const [searchOpened, { close: closeSearch, toggle: toggleSearch }] =
    useDisclosure(false);
  const mode = filter.mode ?? "include";

  const activeType =
    picked !== null && objectTypes?.includes(picked)
      ? picked
      : (objectTypes?.find((type) => filter.variants[type]?.length) ??
        objectTypes?.[0]);

  const setVariants = (objectType: string, selected: string[][]) => {
    const { [objectType]: _, ...rest } = filter.variants;
    onChange({
      ...filter,
      variants:
        selected.length > 0 ? { ...rest, [objectType]: selected } : rest,
    });
  };

  return (
    <Stack gap="sm" flex={1} mih={0}>
      <Group gap="md" wrap="nowrap">
        <SegmentedControl
          size="xs"
          data={MODE_OPTIONS}
          value={mode}
          onChange={(next) =>
            onChange({ ...filter, mode: next as VariantFilter["mode"] })
          }
        />
        <Switch
          size="sm"
          label="Include related objects"
          disabled={mode === "exclude"}
          checked={mode === "include" && !!filter.include_related_objects}
          onChange={(event) =>
            onChange({
              ...filter,
              include_related_objects: event.currentTarget.checked,
            })
          }
        />
      </Group>
      {!objectTypes ? (
        <Box pos="relative" flex={1}>
          <LoadingOverlay visible />
        </Box>
      ) : activeType ? (
        <Tabs
          keepMounted={false}
          value={activeType}
          onChange={setPicked}
          flex={1}
          mih={0}
          style={{ display: "flex", flexDirection: "column" }}
        >
          <Group wrap="nowrap" gap="0" style={{ flexShrink: 0 }}>
            <Popover
              width={300}
              position="bottom-start"
              withArrow
              shadow="md"
              opened={searchOpened}
              onChange={closeSearch}
              trapFocus
              returnFocus
            >
              <Popover.Target>
                <ActionIcon
                  size="lg"
                  h="100%"
                  onClick={toggleSearch}
                  aria-label="Search object types"
                  bdrs={0}
                >
                  <SearchIcon size={16} />
                </ActionIcon>
              </Popover.Target>
              <Popover.Dropdown>
                <Autocomplete
                  data={objectTypes}
                  aria-label="Object type"
                  placeholder="Search object types"
                  selectFirstOptionOnChange
                  comboboxProps={{ withinPortal: false }}
                  onOptionSubmit={(value) => {
                    setPicked(value);
                    closeSearch();
                  }}
                />
              </Popover.Dropdown>
            </Popover>
            <Tabs.List flex={1} miw={0}>
              <Scroller>
                {objectTypes.map((objectType) => {
                  const count = filter.variants[objectType]?.length ?? 0;
                  return (
                    <Tabs.Tab
                      key={objectType}
                      value={objectType}
                      rightSection={
                        count > 0 && (
                          <Badge size="xs" variant="light" circle>
                            {count}
                          </Badge>
                        )
                      }
                    >
                      {objectType}
                    </Tabs.Tab>
                  );
                })}
              </Scroller>
            </Tabs.List>
          </Group>
          {objectTypes.map((objectType) => (
            <Tabs.Panel
              key={objectType}
              value={objectType}
              flex={1}
              mih={0}
              pt="sm"
              style={{ display: "flex", flexDirection: "column" }}
            >
              <ObjectTypeVariants
                key={viewId}
                ocelId={ocelId}
                viewId={viewId}
                objectType={objectType}
                selected={filter.variants[objectType] ?? []}
                onChange={(selected) => setVariants(objectType, selected)}
              />
            </Tabs.Panel>
          ))}
        </Tabs>
      ) : (
        <Text c="dimmed" size="sm">
          This log has no object types.
        </Text>
      )}
    </Stack>
  );
};

const summary = (filter: VariantFilter) => {
  const [first, ...rest] = Object.entries(filter.variants);
  if (!first) {
    return "No variant selected";
  }
  const noun = first[1].length === 1 ? "variant" : "variants";
  const parts = [
    `${first[1].length} ${noun} of ${first[0]}`,
    ...rest.map(
      ([objectType, variants]) => `${variants.length} of ${objectType}`,
    ),
  ];
  const verb = filter.mode === "exclude" ? "Exclude" : "Keep";
  const related =
    filter.mode !== "exclude" && filter.include_related_objects
      ? " and related objects"
      : "";
  return `${verb} ${parts.join(", ")}${related}`;
};

export const variantKind: StepKind<VariantFilter> = {
  title: "Variant",
  description:
    "Keeps the objects whose variant, the sequence of activities of their events, is one of the selected ones. Pick variants per object type in the tabs; objects of types without a selection are dropped. With Include related objects, every object that shares an event with a kept object is kept too. With Exclude, the objects of the selected variants are removed and all others are kept.",
  Panel: VariantPanel,
  create: () => ({
    type: "variant",
    variants: {},
    mode: "include",
    include_related_objects: false,
  }),
  summary,
  validate: (filter) =>
    Object.values(filter.variants).some((variants) => variants.length > 0)
      ? {}
      : { variants: "Pick at least one variant" },
};
