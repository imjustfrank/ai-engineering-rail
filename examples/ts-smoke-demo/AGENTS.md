# rail-smoke-demo 仓库路由（AGENTS.md）

> **项目目的**：用于验证 `ai-engineering-rail` 全链路路由、护栏与门禁的极简 TypeScript 靶场。

| 路径 | 职责 |
| :--- | :--- |
| `src/` | 业务纯函数模块源码（每个独立模块独占子目录） |
| `tests/` | Vitest 单元测试 |
| `kanban/PLAN.md` & `kanban/BOARD.md` | 当前里程碑最新设计方案（覆盖更新）与任务看板 / `Blocked` 熔断记录 |
| `Makefile` | 本地极薄命令入口（`make check` / `make format` / `make review` 均转发全局 `rail` CLI） |
| `scripts/reset.sh` | 一键还原至初始演练基线 |

## 安全红线（[SAFETY-LOCK]）
- 严禁未授权删改既有测试断言或注入 `.skip`/`.only`。
- 同一报错连败 3 次自动熔断写入 `kanban/BOARD.md` 的 `Blocked` 列。

## 验收命令
- 0-Token 门禁：`make check`（或 `rail check`）
- 提交前评审：`make review`（或 `rail review`）
