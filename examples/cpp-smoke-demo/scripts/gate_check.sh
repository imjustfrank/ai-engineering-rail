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
BUILD_DIR="${PROJECT_DIR}/build"

run_step() {
  local label="$1"
  shift
  echo "==> ${label}"
  local tmp_out
  tmp_out="$(mktemp)"
  set +e
  (set -euo pipefail; "$@") 2>&1 | tee "$tmp_out"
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

check_format() {
  if ! command -v clang-format >/dev/null 2>&1; then
    echo "[skip] 本机未安装 clang-format，跳过格式检查。"
    return 0
  fi
  local files=()
  while IFS= read -r f; do
    files+=("$f")
  done < <(find src tests -type f \( -name '*.hpp' -o -name '*.cpp' \) | sort)
  clang-format --dry-run -Werror "${files[@]}"
}

build_and_tidy() {
  if command -v cmake >/dev/null 2>&1 && command -v ctest >/dev/null 2>&1; then
    cmake -S . -B "$BUILD_DIR"
    cmake --build "$BUILD_DIR"
    if command -v clang-tidy >/dev/null 2>&1 && [[ -f "${BUILD_DIR}/compile_commands.json" ]]; then
      local tidy_files=()
      while IFS= read -r f; do
        tidy_files+=("$f")
      done < <(find src -type f -name '*.cpp' | sort)
      clang-tidy -p "$BUILD_DIR" "${tidy_files[@]}"
    else
      echo "[skip] 未检测到 clang-tidy 或 compile_commands.json，跳过静态分析。"
    fi
    return 0
  fi

  local cxx=""
  if command -v clang++ >/dev/null 2>&1; then
    cxx="clang++"
  elif command -v g++ >/dev/null 2>&1; then
    cxx="g++"
  else
    echo "未找到 clang++ 或 g++ 编译器。" >&2
    return 1
  fi

  echo "[fallback] 未检测到 cmake/ctest，使用 ${cxx} -std=c++20 -Wall -Wextra -Wpedantic -Werror 编译。"
  mkdir -p "$BUILD_DIR"
  "$cxx" -std=c++20 -Wall -Wextra -Wpedantic -Werror -Isrc src/index.cpp tests/smoke_test.cpp -o "${BUILD_DIR}/smoke_test"
  if [[ -f src/mod_a/text.cpp && -f tests/mod_a_test.cpp ]]; then
    "$cxx" -std=c++20 -Wall -Wextra -Wpedantic -Werror -Isrc src/mod_a/text.cpp tests/mod_a_test.cpp -o "${BUILD_DIR}/mod_a_test"
  fi
  if [[ -f src/mod_b/math.cpp && -f tests/mod_b_test.cpp ]]; then
    "$cxx" -std=c++20 -Wall -Wextra -Wpedantic -Werror -Isrc src/mod_b/math.cpp tests/mod_b_test.cpp -o "${BUILD_DIR}/mod_b_test"
  fi
}

run_tests() {
  if command -v ctest >/dev/null 2>&1 && [[ -f "${BUILD_DIR}/CTestTestfile.cmake" ]]; then
    ctest --test-dir "$BUILD_DIR" --output-on-failure
    return 0
  fi
  "${BUILD_DIR}/smoke_test"
  if [[ -x "${BUILD_DIR}/mod_a_test" ]]; then
    "${BUILD_DIR}/mod_a_test"
  fi
  if [[ -x "${BUILD_DIR}/mod_b_test" ]]; then
    "${BUILD_DIR}/mod_b_test"
  fi
}

run_step "[1/3] clang-format" check_format
run_step "[2/3] build & warnings" build_and_tidy
run_step "[3/3] unit tests" run_tests

if [[ -n "$CARD_ID" && -f "$CB_SCRIPT" ]]; then
  python3 "$CB_SCRIPT" reset --card "$CARD_ID" --state "$STATE_FILE"
fi
echo "ALL GATES PASSED."
