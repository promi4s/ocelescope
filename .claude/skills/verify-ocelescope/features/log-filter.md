# Log Filter

The Log Filter page (`/filter`) lets a user build a pipeline of filter steps for the current OCEL, apply it, and see every other page work on the filtered log. A filter icon in the header combobox marks a filtered log.

## Sub-features

- `filter-add`: add a step from the catalogue: `Activity`, `Object Type`, `Timeframe`, `Event Attribute`, `Object Attribute`, `E2O Count`, `A2OT Relations`, `O2O Count`. `textbox "Search filters"` narrows the catalogue.
- `filter-configure`: configure the selected step. For example, Activity uses an option list with `Select all` / `Invert selection` / `Select none`.
- `filter-apply`: the Apply (check icon) button runs the pipeline and shows a "Successfully filtered <name>" notification.
- `filter-discard`: the Discard changes (rotate icon) button reverts the draft. Remove all filters (trash icon) clears the pipeline.
- `filter-reorder-remove`: `button "Drag to reorder"` and `button "Remove step"` on each pipeline card.
- `filter-effect`: Log Overview, Discovery, and Variants read the filtered log, and the backend reports `filter_applied: true`.

## How to get to it (user POV)

- Open `Log Filter` in the left navigation with an OCEL imported.
- Add a step with a catalogue card's `Add filter` or the pipeline panel's `button "Add filter"`.

## Driving it with Playwright (drive.mjs)

Preconditions:

- `doctor.sh` is all `ok`. `Order Management` is imported via `importDefaultOcel` in this browser session.

- **Baseline.** Open `Log Overview`. Run `navTo(page, "Log Overview", "logOverview")`. `row "Events: 21,008 of 11 activities"` is shown.
- **Add Activity step.** Open `Log Filter` and add Activity. Run `navTo(page, "Log Filter", "filter")` and `getByRole("button", { name: /^Activity Keeps only/ }).click()`. `heading "1. Activity"` appears, and the pipeline card says `incomplete` / `Pick at least one activity`.
- **Select activities.** Tick two activities. Run `getByRole("option", { name: "place order 2,000" }).click()` and `getByRole("option", { name: "pay order 2,000" }).click()`. The pipeline card reads `place order, pay order`.
- **Apply.** Choose the green check. Run `getByRole("button").filter({ has: page.locator("svg.lucide-check") }).click()`. The Apply/Discard icons disappear, a notification says `Successfully filtered Order Management` / `Filtered out 17008 events and 0 objects`, and the header combobox shows a filter icon.
- **Effect.** Open `Log Overview`. `row "Events: 4,000 of 2 activities"` is shown, and Objects stays `10,840 of 6 object types`.
- **Side effect.** Run `api("/modules/ocel/v1/ocels")`. The `Order Management` entry has `filter_applied: true`.
- **Persistence.** Run `page.reload()`. Events still reads `4,000 of 2 activities`.
- **Proof.** Run `node scripts/drive.mjs <run> journeys/filter-activity.mjs`. It produces shots `overview-before`, `pipeline-draft`, `pipeline-applied`, `overview-after`, and `overview-after-reload`, and logs the API read-back.

## Gotchas

- Apply, Discard changes, and Remove all filters are icon-only. Their names exist only as hover tooltips (`Apply`, `Discard changes`, `Remove all filters`). Use `svg.lucide-check`, `svg.lucide-rotate-ccw`, and `svg.lucide-trash-2`.
- Option names include the count (`"place order 2,000"`). Counts change once a filter is applied, so build names from the unfiltered numbers above.
- The draft pipeline is kept in browser `localStorage`, so a reload before Apply can restore a draft from an earlier attempt in the same context. Each `drive.mjs` run gets a fresh context.
- The Activity filter keeps events only. The object count does not change. Do not assert a drop in objects.
