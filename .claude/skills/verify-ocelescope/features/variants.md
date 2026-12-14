# Variants

The Variants page (`/variants`) lists trace variants per object type for the current OCEL. A user can pick variants to inspect their case and event share and export the selection as XES.

## Sub-features

- `var-type-tabs`: a `tablist` with one `tab` per object type, plus `button "Search object types"`.
- `var-table`: the `Trace Variants` table with `Variant`, `Cases`, `% Cases`, and `Events` columns, and an `Expand` button per row.
- `var-select`: a row checkbox, plus `Select none (all variants)`, `Invert (all variants)`, and `Select all N visible`. A summary bar shows `N variants · 1 selected  <cases> · <events>`.
- `var-search`: `textbox "Search by activity (space-separated tokens)..."`.
- `var-export`: the `Export N as XES` button that appears once variants are selected.

## How to get to it (user POV)

- Open `Variants` in the left navigation with an OCEL selected.

## Driving it with Playwright (drive.mjs)

Preconditions:

- `doctor.sh` is all `ok`. `Order Management` is imported via `importDefaultOcel`.

- **Open.** Choose `Variants`. Run `navTo(page, "Variants", "variants")`. Tabs `customers`, `employees`, `items`, `orders`, `packages`, `products` appear, with `customers` selected and `15 variants · Pick variants to inspect`.
- **Pick object type.** Choose `orders`. Run `getByRole("tab", { name: "orders" }).click()`. `5 variants` are listed, and the top one is `place order → confirm … → pay order` with `1,557` cases (77.85%).
- **Select a variant.** Tick the first row. Run `getByRole("tabpanel").getByRole("checkbox").first().check()`. The summary reads `1 selected 1,557 cases (77.9%) · 4,671 events (71.1%)`, and `Export 1 as XES` appears.
- **Proof.** Run `shot("orders-selected")`. The ARIA YAML shows the selected checkbox and summary. To prove the export, wrap the `Export 1 as XES` click in `page.waitForEvent("download")` and save it into `out`.

## Gotchas

- Variant row names hold the whole activity sequence (truncated at 50 activities). Match rows by position or with a regex, not by exact name.
- Export has not yet been run end to end. Treat it as unverified until a journey saves the download.
- The `customers` tab is selected by default. Its variants are long (up to 248 activities), and the screenshots are large.
