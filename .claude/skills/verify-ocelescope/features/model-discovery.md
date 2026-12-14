# Model Discovery

The Model Discovery page (`/discovery`) discovers a process model from the current OCEL and renders it as an interactive graph. By default it discovers an object-centric directly-follows graph (DFG) over a preselected set of frequent activities.

## Sub-features

- `disc-method`: `combobox "Discovery Method"` (default `Discover Directly-Follows Graph`).
- `disc-params`: the `Paths` slider and the `Included activities` multi-select (`button "N of M selected"`, `textbox "Search"`, `Select all` / `Invert selection` / `Select none`, `listbox` of activity options).
- `disc-render`: the graph renders in `main` as React Flow nodes, one per activity.
- `disc-settings`: the gear button at the top right of the canvas.

## How to get to it (user POV)

- Open `Model Discovery` in the left navigation with an OCEL selected.

## Driving it with Playwright (drive.mjs)

Preconditions:

- `doctor.sh` is all `ok`. `Order Management` is imported via `importDefaultOcel`.

- **Open.** Choose `Model Discovery`. Run `navTo(page, "Model Discovery", "discovery")`. Discovery starts by itself. `button "3 of 11 selected"` shows, with `pick item`, `confirm order`, and `pay order` selected.
- **Rendered graph.** Wait for the model. Run `page.locator("main .react-flow__node").first().waitFor({ timeout: 60000 })`. Nodes for `confirm order`, `pay order`, and `pick item` appear (about 5 s on Order Management).
- **Change activities.** Add `place order`. Run `getByRole("option", { name: "place order 2,000" }).click()`. The selection reads `4 of 11 selected`, and after recomputing a `place order` node appears.
- **Side effect.** Run `api("/resources")`. The discovered model is stored as a session resource, and the backend log shows `POST /modules/plugin/v1/plugin/__BASE_PLUGIN_ID__/discover_ocdfg`.
- **Proof.** Run `shot("dfg-default")` after the first render and `shot("dfg-with-place-order")` after the change. Read node labels with `page.locator("main .react-flow__node").allTextContents()`.

## Gotchas

- Discovery runs as a background task. A spinner covers the canvas until it finishes, so wait for `.react-flow__node`, not for network idle.
- Node texts include frequency numbers that are not event counts, so assert on activity names only.
- The `Change activities` and `Side effect` steps follow the observed UI but have not yet been run end to end as a journey. Promote them into `journeys/` once proven.
