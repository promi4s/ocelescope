# Contributing

Thanks for helping improve Ocelescope.

## Issues

Please use the issue templates:

- Bug report: <https://github.com/promi4s/ocelescope/issues/new?template=bug-report.yml>
- Feature request: <https://github.com/promi4s/ocelescope/issues/new?template=feature-request.yml>
- Package update (plugin environment): <https://github.com/promi4s/ocelescope/issues/new?template=plugin-package-request.yml>
- Plugin listing request (add plugin to the docs page): <https://github.com/promi4s/ocelescope/issues/new?template=plugin-submission.yml>

## Pull Requests

If you want to contribute code/docs, please follow GitHub’s fork → branch → PR flow:
<https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-a-project>

Fork: <https://github.com/promi4s/ocelescope/fork>

### Branch naming

Use:

`<type>/<short-description>`

Types: `fix`, `feat`, `docs`, `chore`, `ci`

Examples:

- `fix/plugin-runner-crash`
- `feat/add-filter-preset-dropdown`
- `docs/update-plugin-environment-docs`

### PR titles

We use gitmoji in **PR titles only**: <https://gitmoji.dev/>

Format:

`<gitmoji> <short description>`

Examples:

- 🐛 Fix plugin runner crash on missing metadata
- ✨ Add filter preset dropdown
- 📝 Update plugin environment documentation

### What to include in a PR

- Summary (what changed and why)
- Link to the issue (or `Closes #123`)
- How to test (steps/commands)
- Screenshots/logs if it changes UI or runtime behavior

### Before you open a PR

Run `pnpm run check`. It runs the same checks as CI: formatting, lint, import layers, types, spelling, and tests. `pnpm run init` installs it as a pre-push hook.

Some problems need a reviewer, such as building a second system beside an existing one. For AI-assisted changes, run the review skill in `.claude/skills/ocelescope-review` before asking for review.

## More details (wiki)

For more details about the project and internal step-by-step guides, see the repo wiki:

- Home: <https://github.com/promi4s/ocelescope/wiki>
- Development setup: <https://github.com/promi4s/ocelescope/wiki/Development-Setup>
- Repository structure: <https://github.com/promi4s/ocelescope/wiki/Repository-Structure>
- Contribution notes: <https://github.com/promi4s/ocelescope/wiki/Contributing>
