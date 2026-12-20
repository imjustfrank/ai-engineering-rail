# ai-engineering-rail 当前里程碑方案（PLAN.md）

> 本文件与 `kanban/BOARD.md` 一一对应，仅保留当前里程碑最新方案（历史由 Git 追溯）。

## 1. 目标与设计思路（v0.7 原生 `/plan` 契约升级）
- **第一性原理前置约束**：复盘真实研发中 5 类过度设计反模式，在三端常驻全局契约 `rules/AGENTS.md` 顶部前置写入 3 条极简硬原则（先本质后代码、单一入口统一流程禁双模式、常规主干与特殊扩展隔离），不新增独立 Skill 或多余强制字段。
- **唯一方案落盘真相源**：固化「`/plan` 审批通过后必须覆盖写入项目 `kanban/PLAN.md`」，与 `kanban/BOARD.md` 成对维护，历史方案由 Git 追溯，解决换会话/换工具后设计思路断层问题。

## 2. 明确边界（本次不做什么）
- 不新建独立 `skills/plan/SKILL.md`，不在 `rail init` 预生成空壳 `kanban/PLAN.md`。
- 严守 `rules/AGENTS.md ≤ 40` 行红线（当前 32 行），不触碰任何既有测试断言。

## 3. 前置验收标准（AC）
- 主仓全量门禁：`bash scripts/gate_check.sh` 6/6 全部通过（29 个单测 + `validate_plugin.py`）。
- Demo 靶场实测：`examples/ts-smoke-demo` 下 `route_check.py`、`prompt_audit.py` 与 `rail check` 全部通过。

## 4. 里程碑拆卡对照（同步见 `kanban/BOARD.md`）
- **`V07-01`**（`low` · `single`）：固化 `kanban/PLAN.md` 落盘契约至 `rules/AGENTS.md`、`skills/run/SKILL.md` 与 `rail_cli.py` 模板并追加单测。
- **`V07-02`**（`low` · `single`）：在 `examples/ts-smoke-demo` 靶场与本仓落地 `kanban/PLAN.md` 并完成全链路实测。
- **`V07-03`**（`low` · `single`）：在 `rules/AGENTS.md` 前置增补 3 条第一性原理 `/plan` 硬原则并统一交付 v0.7。
