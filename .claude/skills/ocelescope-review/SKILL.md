---
name: ocelescope-review
description: "Review an ocelescope change for the problems the maintainer fixes that no lint rule catches, such as a second system beside an existing one, a hand-written copy of a dependency, growth of the published ocelescope library, unreadable code, and wrong edge-case behavior. Use before opening a PR, or for 'review this', 'is this mergeable', or 'what would grkmr say'."
---

# Ocelescope review

Review a change the way the maintainer does after merge, so the fix happens before it. Every rule here comes from a fix the maintainer made in a colleague's PR. Report findings. Do not apply them.

## Scope

Use the files or diff the user names. Otherwise use the branch diff against `main`, including uncommitted changes.

Run `pnpm run check` first. It covers formatting, spelling, types, tests, and the Biome, oxlint and import-layer rules. Do not repeat anything those checks decide. If the check fails, report the failure and stop.

## Prove every finding

A finding must name the existing code that makes it a problem, with a path. "Extend `ocelescope_module_plugin/registry.py` instead of adding a registry" is a finding. "Consider reusing existing code" is not, so drop it.

For a behavior finding, run something. A failing test, a script, or a request against the dev server counts. If you cannot run it, label the finding unproven.

## The rules

### A second system beside an existing one

Flag a change that adds its own registry, routes, task type, form, store, or result view for something an existing system already handles.

The case it comes from is #428. Discovery had its own registry (`app/internal/registry/discovery.py`), routes, task, form, and store beside the plugin system. The maintainer deleted all of it and ran discovery through the plugin system and `packages/plugin-components`. That rewrite replaced 1,313 lines.

Check these before accepting a new system:

- Backend features: `src/backend/modules/ocelescope-module-plugin` (`registry.py`, `tasks.py`, `base_plugin.py`)
- Plugin forms and results: `src/frontend/packages/plugin-components`
- Pickers, charts, upload, and layout: `src/frontend/packages/core/src/components`
- Resource viewers: `src/frontend/packages/resources`

### A hand-written copy of a dependency

Flag code that does by hand what a dependency in `pnpm-workspace.yaml` or `pyproject.toml` already does.

The case is the #95 review. The maintainer asked for `@mantine/hooks` debouncing instead of a `setTimeout` effect, `zustand` instead of hand-built state, and `zod` instead of a hand-written graph validator. The validator was later deleted. Lint already rejects `setTimeout` in packages and modules. This rule covers the rest, such as resize handlers, local storage sync, and schema checks.

### Growth of the published `ocelescope` library

Flag registries, managers, or framework code added under `src/ocelescope`. They belong in the backend. Also flag a public function that needs more than one import to call.

The case is the #95 review. The maintainer asked to keep the ocelescope library as simple as possible, and objected that "I need to import two things just to call a discovery function." Lint already rejects the library importing the backend.

### Code a reader cannot follow

Flag a module whose data flow you cannot explain after one read, a validation layer for data that is already typed, and a pipeline of steps where one function would do.

The case is GraphFlow in #95. "Reading and understanding it is a huge nightmare. Currently I have no idea what is doing what." Its validation pipeline was later removed.

### Wrong behavior at the edges

Flag behavior that is right for the common case and wrong for an edge case. Prove each one with a run.

The cases are #359, where the XES export used each object's last state instead of its state at each event, and #228, where edge labels used fixed pixel offsets that broke for any edge that was not horizontal.

## Not findings

- `React.FC<Props>` against plain typed props. The codebase uses both, and the choice was disputed in review.
- Anything `pnpm run check` decides.
- Style or naming without a concrete cost to a reader.

## Output

1. The result of `pnpm run check`.
2. Each finding with the rule it breaks, the file and line, the existing code it should use or the command that proves it, and the smallest fix.
3. Findings you dropped, with the reason.

Write "No findings." when nothing survives.

## Add a rule

When the maintainer leaves a review comment that this skill missed, add it under **Learned patterns** in this shape. Promote a pattern to a rule above once the maintainer has raised it twice. If a lint rule can catch it, add the rule instead, and do not add text here.

```markdown
### <short name>

- Confidence: candidate | recurring
- Flag when: <the code shape>
- Do not flag when: <the exceptions>
- Source: <PR number and the maintainer's words>
```

## Learned patterns

### Pydantic model defaults use `default_factory`

- Confidence: candidate
- Flag when: a pydantic field defaults to a model instance, as in `style: NodeStyle = NodeStyle()`.
- Do not flag when: the default is a `PrivateAttr()` or an immutable value.
- Source: #95. The maintainer asked for `default_factory` on model defaults, just to be safe, even where pydantic copies the default.
