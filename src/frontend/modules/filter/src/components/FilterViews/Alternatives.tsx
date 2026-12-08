import {
  ActionIcon,
  CloseButton,
  Group,
  Scroller,
  Tabs,
  Text,
  Tooltip,
} from "@mantine/core";
import type { StepErrors, StepKind, StepPanel } from "@ocelescope/core";
import { PlusIcon } from "lucide-react";
import { type ComponentType, useEffect, useRef, useState } from "react";

type AlternativesStep<T extends string, C> = { type: T; filters: C[] };

export type AlternativePanel<C> = ComponentType<{
  ocelId: string;
  viewId: string | null;
  step: C;
  onChange: (step: C) => void;
}>;

export const alternativesKind = <T extends string, C>({
  type,
  entities,
  title,
  description,
  Panel,
  create,
  summary,
  validate,
}: {
  type: T;
  entities: "events" | "objects";
  title: string;
  description: string;
  Panel: AlternativePanel<C>;
  create: () => NoInfer<C>;
  summary: (alternative: NoInfer<C>) => string;
  validate: (alternative: NoInfer<C>) => StepErrors<C>;
}): StepKind<AlternativesStep<T, C>> => {
  const AlternativesPanel: StepPanel<AlternativesStep<T, C>> = ({
    ocelId,
    viewId,
    step,
    onChange,
  }) => {
    const { filters } = step;
    const [active, setActive] = useState(0);
    const current = Math.min(active, filters.length - 1);
    const selectedTab = useRef<HTMLButtonElement>(null);

    useEffect(() => {
      selectedTab.current?.scrollIntoView({
        block: "nearest",
        inline: "nearest",
      });
    }, [current, filters.length]);

    const add = () => {
      onChange({ ...step, filters: [...filters, create()] });
      setActive(filters.length);
    };

    const remove = (index: number) => {
      onChange({ ...step, filters: filters.filter((_, i) => i !== index) });
      setActive(
        index < current ? current - 1 : Math.min(current, filters.length - 2),
      );
    };

    return (
      <Tabs
        value={String(current)}
        onChange={(value) => setActive(Number(value))}
        flex={1}
        mih={0}
        style={{ display: "flex", flexDirection: "column" }}
      >
        <Group wrap="nowrap" gap={4}>
          <Tabs.List flex={1} miw={0}>
            <Scroller>
              {filters.map((_, index) => (
                <Tabs.Tab
                  key={index}
                  ref={index === current ? selectedTab : undefined}
                  value={String(index)}
                  onKeyDown={(event) => {
                    if (event.key === "Delete" && filters.length > 1) {
                      remove(index);
                    }
                  }}
                  rightSection={
                    filters.length > 1 && (
                      <CloseButton
                        component="span"
                        size="xs"
                        aria-hidden
                        onClick={(event) => {
                          event.stopPropagation();
                          remove(index);
                        }}
                      />
                    )
                  }
                >
                  Group {index + 1}
                </Tabs.Tab>
              ))}
            </Scroller>
          </Tabs.List>
          <Tooltip label="Add group (OR)">
            <ActionIcon
              variant="subtle"
              size="sm"
              aria-label="Add group"
              onClick={add}
            >
              <PlusIcon size={14} />
            </ActionIcon>
          </Tooltip>
        </Group>
        {filters.length > 1 && (
          <Text size="xs" c="dimmed" pt="xs">
            Keeps the {entities} that any one group keeps.
          </Text>
        )}
        {filters.map((alternative, index) => (
          <Tabs.Panel
            key={index}
            value={String(index)}
            flex={1}
            mih={0}
            pt="sm"
            style={{ display: "flex", flexDirection: "column" }}
          >
            <Panel
              ocelId={ocelId}
              viewId={viewId}
              step={alternative}
              onChange={(next) =>
                onChange({ ...step, filters: filters.with(index, next) })
              }
            />
          </Tabs.Panel>
        ))}
      </Tabs>
    );
  };

  return {
    title,
    description,
    Panel: AlternativesPanel,
    create: () => ({ type, filters: [create()] }),
    summary: ({ filters }) => {
      const parts = filters.map(summary);
      return parts.length === 1
        ? parts[0]
        : parts.map((part) => `(${part})`).join(" or ");
    },
    validate: ({ filters }) => {
      const problems = filters.map((alternative) =>
        Object.values<string | undefined>(validate(alternative)).find(Boolean),
      );
      const index = problems.findIndex(Boolean);
      if (index === -1) {
        return {};
      }
      return {
        filters:
          filters.length > 1
            ? `Group ${index + 1}: ${problems[index]}`
            : problems[index],
      };
    },
  };
};
