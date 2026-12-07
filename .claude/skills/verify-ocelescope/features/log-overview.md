# Log Overview

The Log Overview page (`/logOverview`) summarizes the current OCEL: name, event and object counts, timeframe, a per-attribute info table for events and objects, and an activity table.

## Sub-features

- `overview-summary`: the `heading "Overview"` table with rows `Name:`, `Events:`, `Objects:`, `Timeframe:`.
- `overview-attributes`: the `heading "Attribute Info"` with `tab "Events"` and `tab "Objects"`, plus column filters `button "Filter Attribute Name"` and `button "Filter Activity"`.
- `overview-activities`: the `heading "Activities"` table.

## How to get to it (user POV)

- Open `Log Overview` in the left navigation with an OCEL selected in the header combobox.

## Driving it with Playwright (drive.mjs)

Preconditions:

- `doctor.sh` is all `ok`. `Order Management` is imported via `importDefaultOcel`.

- **Open.** Choose `Log Overview`. Run `navTo(page, "Log Overview", "logOverview")`. `heading "Overview"` is visible.
- **Summary.** Read the rows. Assert that `getByRole("row", { name: /^Events:/ })` contains `21,008 of 11 activities`, that `Objects:` contains `10,840 of 6 object types`, and that `Timeframe:` contains `2023-04-03 10:08 - 2024-06-04 18:12`.
- **Object attributes.** Choose the `Objects` tab. Run `getByRole("tab", { name: "Objects" }).click()`. The `tabpanel "Objects"` table fills with rows (wait for the spinner to clear).
- **Proof.** Run `shot("overview")` after the summary and `shot("overview-objects")` after switching tabs. The ARIA YAML holds the exact row texts.

## Gotchas

- For `Order Management`, the `Events` attribute tab shows `No attributes found`. That is the data, not a failure. Use `Objects`, or another log, to prove the attribute table.
- The attribute tables load after the summary. Wait for rows or the empty-state text, not for the summary.
- A filtered log shows filtered numbers here (see `log-filter.md`). Confirm the header combobox has no filter icon before asserting the baseline.
