#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

CARD_ID=""
if [[ "${1:-}" == "--card" && -n "${2:-}" ]]; then
  CARD_ID="$2"
fi

CB_SCRIPT="$(cd "$PROJECT_DIR/../.." && pwd)/scripts/circuit_breaker.py"
STATE_FILE="${PROJECT_DIR}/.agents/.circuit_breaker.json"
BOARD_FILE="${PROJECT_DIR}/kanban/BOARD.md"

run_step() {
  local label="$1"
  shift
  echo "==> ${label}"
  local tmp_out
  tmp_out="$(mktemp)"
  set +e
  "$@" 2>&1 | tee "$tmp_out"
  local rc="${PIPESTATUS[0]}"
  set -e
  if [[ "$rc" -ne 0 ]]; then
    if [[ -n "$CARD_ID" && -f "$CB_SCRIPT" ]]; then
      set +e
      python3 "$CB_SCRIPT" record --card "$CARD_ID" --step "$label" --log-file "$tmp_out" --state "$STATE_FILE" --board "$BOARD_FILE"
      local cb_rc=$?
      set -e
      rm -f "$tmp_out"
      if [[ "$cb_rc" -eq 2 ]]; then
        exit 2
      fi
    else
      rm -f "$tmp_out"
    fi
    exit "$rc"
  fi
  rm -f "$tmp_out"
}

run_step "[1/3] biome lint" ./node_modules/.bin/biome lint src tests
run_step "[2/3] tsc strict" ./node_modules/.bin/tsc --noEmit
run_step "[3/3] vitest" ./node_modules/.bin/vitest run

if [[ -n "$CARD_ID" && -f "$CB_SCRIPT" ]]; then
  python3 "$CB_SCRIPT" reset --card "$CARD_ID" --state "$STATE_FILE"
fi
echo "ALL GATES PASSED."
