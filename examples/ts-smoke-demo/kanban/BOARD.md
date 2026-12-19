# rail-smoke-demo 任务看板

> 熔断红线：同一报错连续失败 **3 次** 立即停机写入 `Blocked` 列交给人处理。

## Todo
- **`DEMO-02` 实现文本纯函数模块 `mod-a` 及独立单测** `[tier: medium | route: parallel | scope: src/mod-a,tests/mod-a.test.ts | depends: DEMO-01]`
  - 边界：仅新建 `src/mod-a/text.ts` 与 `tests/mod-a.test.ts`，不触碰既有文件。
  - AC：`bash scripts/gate_check.sh --card DEMO-02` 全绿。
- **`DEMO-03` 实现数学纯函数模块 `mod-b` 及独立单测** `[tier: medium | route: parallel | scope: src/mod-b,tests/mod-b.test.ts | depends: DEMO-01]`
  - 边界：仅新建 `src/mod-b/math.ts` 与 `tests/mod-b.test.ts`，不触碰既有文件。
  - AC：`bash scripts/gate_check.sh --card DEMO-03` 全绿。

## In Progress
- *(空)*

## Blocked
- **`DEMO-FAIL`** [熔断: 同错连续 3 次 | 指纹 `9d6df8761d44` | 2026-12-19 10:40Z]: [2/3] tsc strict: src/broken_tmp.ts(1,14): error TS2322: Type 'string' is not assignable to type 'number'.

## Done
- **`DEMO-01` 初始化 TS 靶场与 `rail-init` 插座**：完成最小仓库骨架与初次门禁验证。
