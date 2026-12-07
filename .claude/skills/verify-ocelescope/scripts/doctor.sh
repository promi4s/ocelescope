#!/usr/bin/env bash
set -uo pipefail

RUN_DIR="${1:?usage: doctor.sh <run-dir>}"
# shellcheck disable=SC1091
. "$RUN_DIR/env"
fail=0
check() { if eval "$2" >/dev/null 2>&1; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }

owns_port() {
  local pid port=$2
  pid=$(cat "$STATE/$1.pid" 2>/dev/null) || return 1
  ss -ltnpH "( sport = :$port )" | grep -oE 'pid=[0-9]+' | cut -d= -f2 | while read -r p; do
    [ "$(ps -o sid= -p "$p" | tr -d ' ')" = "$pid" ] && echo yes
  done | grep -q yes
}

check "backend process alive" "kill -0 $(cat "$STATE/backend.pid" 2>/dev/null || echo 0)"
check "frontend process alive" "kill -0 $(cat "$STATE/frontend.pid" 2>/dev/null || echo 0)"
check "backend port $BACKEND_PORT owned by this run" "owns_port backend $BACKEND_PORT"
check "frontend port $FRONTEND_PORT owned by this run" "owns_port frontend $FRONTEND_PORT"
check "backend issues session ids" "curl -sf -D - -o /dev/null --max-time 10 $BACKEND_URL/modules/ocel/v1/ocels | grep -qi '^ocelescope-session-id:'"
check "backend lists 4 default OCELs from scratch DATA_DIR" "[ \$(curl -sf --max-time 10 $BACKEND_URL/modules/ocel/v1/default | grep -o '\"key\"' | wc -l) -eq 4 ]"
check "frontend proxies to this backend" "curl -sf -D - -o /dev/null --max-time 60 $FRONTEND_URL/api/external/modules/ocel/v1/ocels | grep -qi '^ocelescope-session-id:'"
check "frontend renders Resources page" "curl -sf --max-time 120 $FRONTEND_URL/management/management | grep -q '__NEXT_DATA__'"
current="$(git -C "$REPO" rev-parse --short HEAD)$(git -C "$REPO" diff --quiet HEAD -- src || echo -dirty)"
check "checkout still at launch revision ($GIT_REV)" "[ '$current' = '$GIT_REV' ]"
echo "run=$RUN_ID frontend=$FRONTEND_URL backend=$BACKEND_URL evidence=$EVIDENCE"
exit $fail
