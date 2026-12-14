---
name: verify-ocelescope
description: Launch an isolated Ocelescope stack (FastAPI backend + Next.js web UI) on free ports with scratch data, drive the web UI with Playwright like a user, and capture screenshot/ARIA/API evidence. Use to prove a frontend or backend change works in the real app (importing logs, uploads, filtering, discovery, variants), not just in tests.
---

# Verify Ocelescope in the real app

Ocelescope's primary surface is the **web UI** (Next.js pages router, `src/frontend/app`) backed by a **FastAPI** server (`ocelescope-backend`). The UI proxies every API call through `/api/external/*` to the backend, and every request carries an `ocelescope-session-id` header. Sessions, imported OCELs, and filters exist only in backend memory plus temp files. Other surfaces are the HTTP API (driven here only to check side effects), the `ocelescope` Python library (covered by `pnpm test`), and docs (`pnpm dev:docs`), which this skill does not cover.

All helpers live in `.claude/skills/verify-ocelescope/scripts/` and `journeys/`. Run them from the repo root. `S=.claude/skills/verify-ocelescope` below.

## Isolation rules (read first)

- The user often runs their own `pnpm dev:app` on **3000/8000**. Other stacks may also hold ports (for example a docker `pr623` stack on 3001). **Never drive, stop, or reuse an instance this run did not start.** Never kill anything by port or process name.
- `launch.sh` picks free ports starting at **8101** (backend) and **3101** (frontend). It skips ports that are listening or published by docker.
- Next.js refuses a second `next dev` in `src/frontend/app`, so launch copies the app shell to `src/frontend/.verify-app-<run>` (same depth, so tsconfig paths resolve) and symlinks `node_modules`. That copy is **verification scaffolding**. It is excluded via `.git/info/exclude` and deleted by cleanup.
- The backend gets scratch `DATA_DIR` (a copy of `data/` with the 4 default OCELs), an empty `PLUGIN_DIR`, and `TMPDIR` inside the run dir, so session DuckDB files and plugin uploads never touch the user's dirs. It runs without `src/backend/.env`.
- Several runs can coexist; each gets its own `RUN_ID`, ports, and dirs.

## One-time setup

```sh
$S/scripts/setup-tools.sh
```

This installs Playwright and Chromium into `~/.cache/ocelescope-verify/tools`, outside the repo. Override the location with `VERIFY_TOOLS`. Repo deps must already be installed (`pnpm run init` or `pnpm run sync`). If `src/frontend/packages/*/dist` is missing, the UI fails to compile. Fix that with `pnpm run api:sync`.

## Launch

```sh
RUN_ID=my-check $S/scripts/launch.sh        # RUN_ID optional; default is a timestamp
```

- Starts the backend: `uv run --frozen ocelescope-backend serve --host 127.0.0.1 --port $BACKEND_PORT`, with `FRONTEND_URL`, `DATA_DIR`, `PLUGIN_DIR`, `TMPDIR`, and `EXPOSE_ERROR_DETAILS=true`.
- Starts the frontend: `next dev --hostname 127.0.0.1 --port $FRONTEND_PORT`, with `EXTERNAL_API_BASE_URL=http://127.0.0.1:$BACKEND_PORT`. That one variable drives both the `/api/external` rewrite and the SSE proxy.
- Each process runs in its own process group (`setsid`). PIDs go in `$RUN_DIR/state/*.pid` and logs in `$RUN_DIR/state/logs/{backend,frontend}.log`.
- **Ready** means the script prints `READY /tmp/ocelescope-verify/<run>` followed by the env block. By then the backend has served `/modules/ocel/v1/default` and Next.js has compiled and served `/management/management`. A cold first compile takes about 20–60 s.
- Everything the other scripts need is in `$RUN_DIR/env`: `FRONTEND_URL`, `BACKEND_URL`, `EVIDENCE`, `GIT_REV`, and the rest.

There is no migration or seed step. An empty session is the starting state, and the four default OCELs (Container Logistics, Order Management, Procure-To-Payment, Hinge Production) can be imported from the UI.

## Doctor

```sh
$S/scripts/doctor.sh /tmp/ocelescope-verify/<run>
```

This check is read-only. It verifies that both process groups are alive, that the ports are owned by **this run's** process groups, that the backend issues session ids and lists exactly 4 default OCELs (proving the scratch `DATA_DIR`), that the frontend proxies to this backend, that the Resources page renders, and that the checkout is still at the launch revision (`<sha>[-dirty]` over `src/`). It exits non-zero on any `FAIL`. Run it first whenever anything looks off. If the revision check fails, relaunch: `next dev` hot-reloads, but the backend runs without `--reload`.

## Drive

```sh
node $S/scripts/drive.mjs /tmp/ocelescope-verify/<run> $S/journeys/filter-activity.mjs
HEADED=1 node $S/scripts/drive.mjs ...     # visible browser for debugging
```

`drive.mjs` opens a fresh Chromium context. A fresh context means a fresh `localStorage`, so the journey gets a **new, empty backend session**. It then runs the journey's default export with:

| arg               | meaning                                                                                                                                                                       |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `page`, `context` | Playwright objects, viewport 1440x900                                                                                                                                         |
| `base`            | `FRONTEND_URL`                                                                                                                                                                |
| `shot(label)`     | writes `NN-label.png` (full page) and `NN-label.aria.yml` (ARIA snapshot of `body`)                                                                                           |
| `api(path, init)` | `fetch` to the backend **with the browser's session id** (read from `localStorage["ocelescope-session-id"]`), logged with status and body. Use it only to check side effects. |
| `log(msg)`        | appends to `journey.log`                                                                                                                                                      |
| `out`, `env`      | evidence dir for this journey, and the run env                                                                                                                                |

It also logs `console.error`, page errors, and HTTP 5xx responses to `journey.log`, takes a `failure` shot on any throw, and exits 1. Journeys can import `importDefaultOcel(page, base, name)` and `navTo(page, linkLabel, path)` from `journeys/lib.mjs`.

Shipped journeys (all proven):

- `journeys/filter-activity.mjs`: import Order Management, add an Activity filter, apply it, and check that Log Overview drops from 21,008 to 4,000 events, that the backend reports `filter_applied`, and that the result survives a reload.
- `journeys/download-upload-roundtrip.mjs`: import Procure-To-Payment, download it as `.json` through the row menu, upload that file through the dropzone, and check that `p2p-roundtrip` appears in the table and in the backend session.

For a new journey, write a `.mjs` file into the scratchpad or `journeys/` following the recipes in `features/`. Prefer ARIA roles and names (see each feature's handles). URLs are `/<module>` or `/<module>/<route>`: `/management`, `/logOverview`, `/exploration`, `/filter`, `/discovery`, `/variants`, `/plugins`.

## Evidence

Everything for run `<run>` lands under `/tmp/ocelescope-verify/<run>/evidence/`:

- `<journey>/NN-*.png` and `NN-*.aria.yml`: the action and resulting state at each step
- `<journey>/journey.log`: steps, API side-effect checks, console errors and 5xx responses, and PASS/FAIL with the stack trace
- `<journey>/*` downloads, such as the round-trip `.json` (about 13 MB)
- `logs/backend.log` and `logs/frontend.log`, copied in by cleanup

Proof standards:

- Drive the real user path: click nav links, menus, dropzones, and list options. Do not call mutating endpoints like `POST /modules/ocel/v1/default` or `/filter` to set up the state you claim to prove. `api()` is for reading back side effects.
- Shoot before and after the action, not just the final screen. An ARIA snapshot is the assertion artifact. A screenshot is for humans.
- Verify side effects in a second view: a backend read (`/modules/ocel/v1/ocels` → `filter_applied`, the list of names), another page (Log Overview counts after filtering), or a reload.
- `journey.log` must show `PASS` and no unexpected `console.error`, `pageerror`, or `http 5xx` lines. Report any you see, even if the journey passed.
- No mocks. Default OCELs come from the real `data/` copy.
- Report the run's `GIT_REV` with the evidence path.

## Cleanup

```sh
$S/scripts/cleanup.sh /tmp/ocelescope-verify/<run>
```

This sends SIGTERM, then SIGKILL, to **this run's two process groups only** (by recorded PGID). It deletes `src/frontend/.verify-app-<run>` and `$RUN_DIR/state` (scratch data, plugins, session temp files), copies the logs into `evidence/logs/`, then lists what survives. **`evidence/` is never deleted.** Run cleanup after every run, including failed attempts. Afterwards, `ss -ltn | grep -E ':(8101|3101)\b'` (or the run's ports) should print nothing, and `git status` should be unchanged.

Remove old evidence yourself when it is no longer needed: `rm -rf /tmp/ocelescope-verify/<run>`.

## Helpers

| script                   | invocation                                                                             |
| ------------------------ | -------------------------------------------------------------------------------------- |
| `scripts/setup-tools.sh` | `$S/scripts/setup-tools.sh` (once per machine)                                         |
| `scripts/launch.sh`      | `[RUN_ID=x] [BACKEND_PORT=n] [FRONTEND_PORT=n] [VERIFY_ROOT=dir] $S/scripts/launch.sh` |
| `scripts/doctor.sh`      | `$S/scripts/doctor.sh <run-dir>`                                                       |
| `scripts/drive.mjs`      | `[HEADED=1] node $S/scripts/drive.mjs <run-dir> <journey.mjs>`                         |
| `scripts/cleanup.sh`     | `$S/scripts/cleanup.sh <run-dir>`                                                      |

## Feature map

Read [`features/README.md`](features/README.md) before driving. It is the maintained list of user-facing features, with their entry points and proofs. A proof through one convenient entry point is incomplete when the map lists others.
