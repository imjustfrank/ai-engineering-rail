#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

echo "==> 正在将 cpp-smoke-demo 还原到初始演练基线（保留 src/index.*、tests/smoke_test.cpp 与配置）..."

rm -rf src/mod_a src/mod_b build
rm -f tests/mod_a_test.cpp tests/mod_b_test.cpp
rm -f .agents/.circuit_breaker.json

mkdir -p kanban
cat <<'EOF' > kanban/BOARD.md
# cpp-smoke-demo 任务看板

> 熔断红线：同一报错连续失败 **3 次** 立即停机写入 `Blocked` 列交给人处理。

## Todo
- *(待 `/plan` 拆卡填入)*

## In Progress
- *(空)*

## Blocked
- *(暂无卡点)*

## Done
- **`CPP-01` 初始化 C++20 靶场与 `rail-init` 插座**：完成最小仓库骨架与初次门禁验证。
EOF

echo "==> 还原完成。现在可以直接复制 README 中的 /plan 指令重新演练。"
