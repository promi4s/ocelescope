import { useDebouncedValue } from "@mantine/hooks";
import { useState } from "react";

const DELAY_MS = 300;

export const useSearch = () => {
  const [search, setSearch] = useState("");
  const [debounced] = useDebouncedValue(search, DELAY_MS);
  return { search, setSearch, debounced: debounced || undefined };
};
