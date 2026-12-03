import type { AttributeStats, ValueType } from "@ocelescope/api-base";
import type { PickerGroup, PickerOption } from "./options";

export const attributeOptions = <T>(
  attributes: readonly AttributeStats[] | undefined,
  valueTypes: readonly ValueType[] | undefined,
  toValue: (name: string) => T,
  group?: PickerGroup,
): PickerOption<T>[] => {
  const merged = new Map<string, { types: Set<string>; count: number }>();
  for (const attribute of attributes ?? []) {
    if (valueTypes && !valueTypes.includes(attribute.type)) continue;
    const entry = merged.get(attribute.name) ?? { types: new Set(), count: 0 };
    entry.types.add(attribute.type);
    entry.count = Math.max(entry.count, attribute.distinct_values);
    merged.set(attribute.name, entry);
  }
  return [...merged].map(([name, { types, count }]) => ({
    value: toValue(name),
    label: name,
    description: [...types].join(", "),
    count,
    group,
  }));
};

export const attributeDefaults = {
  sort: "name",
  bars: false,
  counts: false,
} as const;
