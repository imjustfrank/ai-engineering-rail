# cpp-smoke-demo 任务看板

> 熔断红线：同一报错连续失败 **3 次** 立即停机写入 `Blocked` 列交给人处理。

## Todo
- **`CPP-02` 实现文本纯函数模块 `mod_a` 及独立单测** `[tier: medium | route: parallel | scope: src/mod_a,tests/mod_a_test.cpp | depends: CPP-01]`
  - 边界：仅新建 `src/mod_a/text.hpp`、`src/mod_a/text.cpp` 与 `tests/mod_a_test.cpp`，不触碰既有文件。
  - AC：`bash scripts/gate_check.sh --card CPP-02` 全绿。
- **`CPP-03` 实现数学纯函数模块 `mod_b` 及独立单测** `[tier: medium | route: parallel | scope: src/mod_b,tests/mod_b_test.cpp | depends: CPP-01]`
  - 边界：仅新建 `src/mod_b/math.hpp`、`src/mod_b/math.cpp` 与 `tests/mod_b_test.cpp`，不触碰既有文件。
  - AC：`bash scripts/gate_check.sh --card CPP-03` 全绿。

## In Progress
- *(空)*

## Blocked
- *(暂无卡点)*

## Done
- **`CPP-01` 初始化 C++20 靶场与 `rail-init` 插座**：完成最小仓库骨架与初次门禁验证。
