import { useDebouncedValue } from "@mantine/hooks";
import { useState } from "react";

const DELAY_MS = 300;

/** What the reader has typed, slowed to one request per pause in typing. */
export const useSearch = () => {
  const [search, setSearch] = useState("");
  const [debounced] = useDebouncedValue(search, DELAY_MS);
  return { search, setSearch, debounced: debounced || undefined };
};
