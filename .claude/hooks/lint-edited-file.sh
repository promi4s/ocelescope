#!/bin/sh
root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel)}"
cd "$root" || exit 0

file=$(node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{try{const i=JSON.parse(s).tool_input??{};process.stdout.write(i.file_path??"")}catch{}})')
[ -n "$file" ] && [ -f "$file" ] || exit 0
rel=${file#"$root"/}

findings=""
gate() {
  output=$("$@" 2>&1) || findings="$findings$output
"
}

case "$rel" in
  src/frontend/*.ts | src/frontend/*.tsx)
    [ -x node_modules/.bin/oxlint ] || exit 0
    gate node_modules/.bin/oxlint --type-aware --quiet "$rel"
    ;;
  src/frontend/*.css)
    [ -x node_modules/.bin/stylelint ] || exit 0
    gate node_modules/.bin/stylelint --quiet "$rel"
    ;;
  src/*.py)
    [ -d .venv ] || exit 0
    gate uv run --no-sync ruff check --no-fix --quiet "$rel"
    gate uv run --no-sync ty check --quiet "$rel"
    gate uv run --no-sync lint-imports
    ;;
esac

[ -z "$findings" ] && exit 0
printf '%s' "$findings" >&2
exit 2
