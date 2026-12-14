#!/usr/bin/env bash
set -euo pipefail
TOOLS="${VERIFY_TOOLS:-$HOME/.cache/ocelescope-verify/tools}"
mkdir -p "$TOOLS"
cd "$TOOLS"
[ -f package.json ] || echo '{"private":true}' >package.json
[ -d node_modules/playwright ] || npm install --no-audit --no-fund playwright@1
./node_modules/.bin/playwright install chromium
echo "tools ready in $TOOLS"
