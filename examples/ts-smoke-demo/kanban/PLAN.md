# rail-smoke-demo 当前里程碑方案（PLAN.md）

> 本文件与 `kanban/BOARD.md` 一一对应，仅保留当前里程碑最新方案（历史由 Git 追溯）。

## 1. 目标与设计思路
- 验证 `ai-engineering-rail` 在 TypeScript 项目中的全链路工作流：统一 `rail check` 门禁、并行卡物理 `scope` 隔离路由（`route_check.py`）、`gemini-app:Neon` 外部执行器探活与自动降级，以及测试防篡改守卫。
- 将两个无依赖的业务纯函数模块（`src/mod-a` 与 `src/mod-b`）拆分到完全隔离的子目录与单测文件，确保满足 `ROUTE-01` 并行派发物理隔离红线。

## 2. 明确边界（本次不做什么）
- 不引入任何第三方业务运行时依赖（仅使用 Vitest / Biome / TypeScript 开发依赖）。
- 不修改 `DEMO-01` 已验收通过的底座与既有测试断言。
- 不将 `DEMO-FAIL` 熔断示例强行绕过门禁。

## 3. 前置验收标准（AC）
- `rail check`（等价 `make check`）：Biome lint/format、严格 `tsc --noEmit`、Vitest 单测与 TS 测试防篡改全部通过。
- `route_check.py --board kanban/BOARD.md --profile antigravity --project-dir . --json`：`DEMO-02` 与 `DEMO-03` 校验 `ok: true` 且进入 `parallel_batch`。

## 4. 里程碑拆卡对照（同步见 `kanban/BOARD.md`）
- **`DEMO-01`**（Done）：初始化 TS 靶场与 `rail-init` 插座。
- **`DEMO-02`**（Todo · `medium` · `parallel` · `scope: src/mod-a,tests/mod-a.test.ts` · `depends: DEMO-01`）：文本纯函数模块 `mod-a` 及独立单测。
- **`DEMO-03`**（Todo · `medium` · `parallel` · `scope: src/mod-b,tests/mod-b.test.ts` · `depends: DEMO-01`）：数学纯函数模块 `mod-b` 及独立单测。
