# Resources: import, upload, download, rename, delete

The Resources page (`/management`) is where a user gets event logs into their session and manages them. They can import a bundled default OCEL, upload their own files, then rename, download, or delete each entry from the table.

## Sub-features

- `res-import-default`: clicking a default OCEL row imports it into the session.
- `res-upload`: dropping or selecting a file (`.json`, `.jsonocel`, `.xml`, `.sqlite`, `.csv`, `.ocel.zip`, `.xes`, `.xes.gz`, `.ocelescope`) imports it.
- `res-download`: row menu `Download` offers `.xml`, `.json`, `.sqlite`, `.csv`, `.ocel.zip`, `.xes`.
- `res-rename`: row menu `Rename` edits the name inline.
- `res-delete`: row menu `Delete` removes the entry immediately.
- `res-search`: the `Search by name ...` and `Filter by type ...` column filters.

## How to get to it (user POV)

- Open `Resources` in the left navigation. With an empty session the page shows an `Upload` heading, the dropzone (`button "file upload"`, `button "Select files"`), and a table of default OCELs named `Container Logistics v3`, `Order Management v3`, `Procure-To-Payment v1`, `Hinge Production v1`.
- Choose the header `Upload` button on any page. A `dialog "Upload"` opens with the same dropzone and default list.
- With at least one entry present, the page shows the resource table. The whole page becomes a drop target ("Release to start the upload.").

## Driving it with Playwright (drive.mjs)

Preconditions:

- `doctor.sh` is all `ok`. The session is empty (a fresh `drive.mjs` context).

- **Import default.** Choose `Procure-To-Payment`. Run `importDefaultOcel(page, base, "Procure-To-Payment")`. A row named `Procure-To-Payment <date> OCEL` appears, and the header combobox shows `Procure-To-Payment`.
- **Download.** Open the row menu and choose `Download` → `.json`. Run `rowMenu(page, "Procure-To-Payment").click()`, `getByRole("menuitem", { name: "Download" }).hover()`, then click `getByRole("menuitem", { name: ".json", exact: true })` inside `Promise.all` with `page.waitForEvent("download")`, and save it with `download.saveAs(join(out, "p2p-roundtrip.json"))`. The file is `Procure-To-Payment.json` and about 13 MB.
- **Upload.** Give the saved file to the dropzone. Run `getByRole("main").locator('input[type="file"]').setInputFiles(file)`. A `.json` file uploads straight away with no options dialog, and a row named `p2p-roundtrip <date> OCEL` appears.
- **Rename.** Open the row menu and choose `Rename`, then type and confirm. Run `rowMenu(page, "Hinge Production").click()`, `getByRole("menuitem", { name: "Rename" }).click()`, `getByRole("main").getByRole("textbox").last().fill("Hinge Renamed")`, and `getByRole("button").filter({ has: page.locator("svg.lucide-check") }).click()`. A row named `Hinge Renamed … OCEL` appears.
- **Delete.** Open the row menu and choose `Delete`. Run `rowMenu(page, "<name>").click()` and `getByRole("menuitem", { name: "Delete" }).click()`. The row disappears. With no entries left, the empty-state `heading "Upload"` returns.
- **Proof.** Run `node scripts/drive.mjs <run> journeys/download-upload-roundtrip.mjs`. It covers import, download, and upload, and reads back the backend session with `api("/modules/ocel/v1/ocels")`, which must list `p2p-roundtrip`. For rename and delete, add `api("/modules/ocel/v1/ocels")` after the action and assert the new name, or the absence of the entry.

## Gotchas

- While a row is being renamed it holds three buttons (confirm, cancel, menu). Use `rowMenu()` (`button[aria-haspopup="menu"]`), not `row.getByRole("button")`. The confirm and cancel icons have no accessible name. Pressing Escape does **not** cancel the inline rename.
- `Delete` has no confirmation dialog.
- The default-OCEL rows render as plain table rows with no button role. Click the name text inside `main`. The header `Upload` dialog contains the same names, so scope to `main` or to the dialog.
- Uploads that match an option config (some CSV/XES shapes) show an options step with its own `Upload` and cancel buttons before importing. `.json` OCEL does not.
- The uploaded entry is named after the file stem (`p2p-roundtrip`), not the log's internal name.
