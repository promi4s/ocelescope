#!/usr/bin/env bash
set -uo pipefail

RUN_DIR="${1:?usage: cleanup.sh <run-dir>}"
# shellcheck disable=SC1091
. "$RUN_DIR/env"

for name in frontend backend; do
  pid=$(cat "$STATE/$name.pid" 2>/dev/null) || continue
  kill -TERM -- "-$pid" 2>/dev/null
  for _ in $(seq 20); do kill -0 -- "-$pid" 2>/dev/null || break; sleep 0.5; done
  kill -KILL -- "-$pid" 2>/dev/null
done

case "$APP_COPY" in
  "$REPO"/src/frontend/.verify-app-*) rm -rf "$APP_COPY" ;;
esac
mkdir -p "$EVIDENCE/logs"
cp "$STATE"/logs/*.log "$EVIDENCE/logs/" 2>/dev/null
rm -rf "$STATE"

echo "cleaned $RUN_ID; evidence kept at $EVIDENCE"
ls -R "$EVIDENCE"
