# rail-smoke-demo 仓库路由（AGENTS.md）

> **项目目的**：用于验证 `ai-engineering-rail` 全链路路由、护栏与门禁的极简 TypeScript 靶场。

| 路径 | 职责 |
| :--- | :--- |
| `src/` | 业务纯函数模块源码（每个独立模块独占子目录） |
| `tests/` | Vitest 单元测试 |
| `kanban/BOARD.md` | 任务看板与 `Blocked` 熔断记录 |
| `scripts/gate_check.sh` | 本地确定性门禁（`biome` + `tsc` + `vitest` + 熔断联动） |

## 安全红线（[SAFETY-LOCK]）
- 严禁未授权删改既有测试断言或注入 `.skip`/`.only`。
- 同一报错连败 3 次自动熔断写入 `kanban/BOARD.md` 的 `Blocked` 列。

## 验收命令
- 全量门禁：`bash scripts/gate_check.sh --card <CARD-ID>`
