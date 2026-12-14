import { DropdownSelect } from "./internal/DropdownSelect";
import { Field } from "./internal/Field";
import { ListSelect } from "./internal/ListSelect";
import type { OptionPickerProps } from "./internal/options";
import { usePickerModel } from "./internal/usePickerModel";

export type {
  OptionPickerProps,
  PickerGroup,
  PickerOption,
} from "./internal/options";

export const OptionPicker = <T,>(props: OptionPickerProps<T>) => {
  const model = usePickerModel(props);
  return (
    <Field label={props.label} description={props.description}>
      {props.variant === "list" ? (
        <ListSelect {...props} model={model} />
      ) : (
        <DropdownSelect {...props} model={model} />
      )}
    </Field>
  );
};
