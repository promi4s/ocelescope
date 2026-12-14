import type { AttributeInfo } from "@ocelescope/api-base";
import type {
  AttributeInputValue,
  AttributeValueCondition,
  ObjectValue,
} from "@ocelescope/core";
import type {
  AttributeCondition,
  EventAttributeAlternative,
  ObjectAttributeAlternative,
  ObjectAttributeCondition,
} from "../../../api/base";
import dayjs from "../../../util/dayjs";

export type AttributeFilter =
  | EventAttributeAlternative
  | ObjectAttributeAlternative;

export type FilterCondition = AttributeCondition | ObjectAttributeCondition;

type ValueAt = NonNullable<ObjectAttributeCondition["value_at"]>;

const toObjectValue = (valueAt: ValueAt): ObjectValue => {
  switch (valueAt) {
    case "first":
    case "initial":
    case "last":
      return { kind: valueAt };
    default:
      return { kind: "at", timestamp: valueAt };
  }
};

const toValueAt = (value: ObjectValue): ValueAt =>
  value.kind === "at" ? value.timestamp : value.kind;

export const toInputValue = (
  condition: FilterCondition,
): AttributeInputValue => ({
  condition: condition.condition as AttributeValueCondition | null | undefined,
  negate: condition.negate,
  includeNull: condition.null !== "exclude",
  objectValue:
    "value_at" in condition && condition.value_at
      ? toObjectValue(condition.value_at)
      : undefined,
});

export const fromInputValue = (
  condition: FilterCondition,
  value: AttributeInputValue,
): FilterCondition => ({
  ...condition,
  condition: value.condition,
  negate: value.negate,
  null: value.includeNull === false ? "exclude" : "include",
  ...(value.objectValue && { value_at: toValueAt(value.objectValue) }),
});

export const initialCondition = ({
  type,
}: Pick<AttributeInfo, "type">): FilterCondition => {
  switch (type) {
    case "int":
    case "float":
      return { condition: { kind: "range", range: [null, null] } };
    case "date":
      return { condition: { kind: "time_range", range: [null, null] } };
    default:
      return { condition: { kind: "values", values: [] } };
  }
};

const formatDate = (value: string | null, open: string) =>
  value ? dayjs(value).format("YYYY-MM-DD") : open;

const describe = ({ condition }: FilterCondition) => {
  switch (condition?.kind) {
    case "pattern":
      return `matches /${condition.regex}/`;
    case "range": {
      const [low, high] = condition.range;
      return `${low ?? "-∞"} – ${high ?? "∞"}`;
    }
    case "time_range": {
      const [start, end] = condition.range;
      return `${formatDate(start, "start")} – ${formatDate(end, "end")}`;
    }
    case "values": {
      const shown = condition.values.slice(0, 3).join(", ");
      const more = condition.values.length - 3;
      return `in ${shown}${more > 0 ? ` +${more} more` : ""}`;
    }
    default:
      return "any value";
  }
};

const selected = (condition: FilterCondition) => {
  if (!("value_at" in condition) || !condition.value_at) {
    return "";
  }
  const value = toObjectValue(condition.value_at);
  switch (value.kind) {
    case "initial":
      return " (initial)";
    case "last":
      return " (last)";
    case "at":
      return ` (at ${formatDate(value.timestamp, "")})`;
    default:
      return "";
  }
};

const matched = (condition: FilterCondition) => {
  const negation = condition.negate ? "not " : "";
  const missing = condition.null === "exclude" ? "" : " or missing";
  return `${negation}${describe(condition)}${missing}`;
};

export const conditionText = (condition: FilterCondition) =>
  `${matched(condition)}${selected(condition)}`;

export const conditionSummary = (
  attribute: string,
  condition: FilterCondition,
) => `${attribute}${selected(condition)}: ${matched(condition)}`;

export const withCondition = (
  filter: AttributeFilter,
  attribute: string,
  condition: FilterCondition,
): AttributeFilter => ({
  ...filter,
  conditions: { ...filter.conditions, [attribute]: condition },
});

export const withoutCondition = (
  filter: AttributeFilter,
  attribute: string,
): AttributeFilter => {
  const { [attribute]: _, ...conditions } = filter.conditions;
  return { ...filter, conditions };
};
