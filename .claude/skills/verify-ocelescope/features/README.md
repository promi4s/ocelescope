# Ocelescope verification map

This directory is the maintained source for verifying Ocelescope's user-facing web UI. Read this index before driving, then use the matching feature file as the recipe. Scripts are in `../scripts/` and proven journeys are in `../journeys/`.

## Baseline preconditions

- Launch an isolated stack with `scripts/launch.sh` and wait for `READY <run-dir>`. Never drive the user's own servers on 3000/8000, or any port this run did not open.
- Run `scripts/doctor.sh <run-dir>`. Every line must be `ok`, including "lists 4 default OCELs from scratch DATA_DIR".
- Each `drive.mjs` run starts with a new browser context and therefore an **empty backend session**. Every journey imports what it needs, through the UI, from the four default OCELs: `Container Logistics`, `Order Management`, `Procure-To-Payment`, `Hinge Production`.
- Reference numbers for `Order Management`: 21,008 events of 11 activities, 10,840 objects of 6 object types, 2023-04-03 10:08 to 2024-06-04 18:12.

## Driving conventions

- Navigate with the left `navigation` links: `Resources`, `Log Overview`, `Exploration`, `Log Filter`, `Model Discovery`, `Variants`, `Plugins` (plus `Ocelot`, `Case-Centric Alignments`, `Petri-Net Editor` under "Modules"). Use `navTo(page, label, path)` from `journeys/lib.mjs`.
- The header `banner` holds the current-OCEL `combobox`, the `Upload` button, and `Help`. `Reset Session` is at the bottom of the navigation.
- Prefer ARIA roles and accessible names. Several icon-only buttons (filter Apply/Discard, rename confirm/cancel) have **no accessible name**, only a hover tooltip. Target those by their lucide icon class, such as `getByRole("button").filter({ has: page.locator("svg.lucide-check") })`, and note it in the feature's Gotchas.
- Wait for a named row, cell text, or option, never a fixed sleep. Work starts asynchronously and finishes over SSE.
- Treat every name and number in a recipe as literal.

## Proof and skip reporting

- Capture the user action and the resulting state with `shot()` (PNG plus ARIA YAML), not only the final screen.
- Mutation proof needs a second view: a backend read through `api()` (it uses the browser's own session), another page, or a `page.reload()`.
- `journey.log` must end in `PASS`. Report any `console.error`, `pageerror`, or `http 5xx` lines even on a pass.
- Record the run's `GIT_REV` and the evidence path with every claim.
- When a path is unreachable, report the attempted step and the unmet precondition. Never report a skipped entry point as verified through a different one.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behavior. It then uses exactly four H2 sections, in this order: `Sub-features`, `How to get to it (user POV)`, `Driving it with Playwright (drive.mjs)` (starting with `Preconditions:`), `Gotchas`. Keep implementation detail out. Name only user paths, stable handles, required state, and observable proof.

## Features

- [Resources: import, upload, download, rename, delete](./resources.md) covers getting logs into a session and managing them. Proven by `journeys/download-upload-roundtrip.mjs`.
- [Log Filter](./log-filter.md) covers building, applying, and discarding a filter pipeline and its effect on other pages. Proven by `journeys/filter-activity.mjs`.
- [Log Overview](./log-overview.md) covers summary counts, attribute info, and activities for the current OCEL.
- [Model Discovery](./model-discovery.md) covers discovering an object-centric DFG from the current OCEL.
- [Variants](./variants.md) covers per-object-type trace variants, selection, and XES export.

Not yet mapped: Exploration (`Add visualization`), Plugins (upload needs a plugin `.zip`, and the repo ships none), Ocelot, Case-Centric Alignments, Petri-Net Editor, `Reset Session`, and switching OCELs with the header combobox.
