---
name: rail-run
description: >-
  Execute milestone tasks from kanban/BOARD.md with clean per-card context,
  user-configured routing.yml model mapping (high/medium/low + fallback chain),
  0-Token route_check.py validation, on-demand research or parallel subagent
  dispatch, circuit-breaker protection, and milestone summary reporting. Use
  when running a multi-card milestone after the user has approved the Plan.
---

# 里程碑接力执行与按需路由（rail-run）

在人审完里程碑 Plan 与看板拆卡后，按卡稳步推进，把人工介入收敛到**里程碑验收与异常处理**。

## 核心规则

1. **派单前必跑 0-Token 路由守卫（严禁靠 AI 自觉）**：
   - 从本机 `~/.config/ai-engineering-rail/routing.yml`（默认模板见 `config/routing.default.yml`）读取 `high` / `medium` / `low` 档位到当前工具实际模型（及备选链）的映射；
   - 派发前执行 `route_check.py` 校验 `kanban/BOARD.md` 与目标卡片批次，命中任一红线即刻拦截：
     - `ROUTE-01`：并行卡 `scope` 存在目录重叠或父子包含 → 强制降级 `single` 串行；
     - `ROUTE-02`：前置 `depends` 尚未进入 `Done` 列 → 禁止提前派发；
     - `ROUTE-03`：并发 Sub-Agent 数超出 `max_parallel_subagents` → 限流排队；
     - `ROUTE-04`：缺 `scope`、档位非法、或该工具已将该档位设为 `disabled` → 拦截提示；
     - `ROUTE-05`：单卡未达 `escalate_after_failures`（默认 2 次）却试图切换模型 → 拦截保缓存；
     - `ROUTE-QUOTA`：主模型额度耗尽时优先按逗号备选链顺延；若整条备选链均无额度，立刻暂停并交给人切换模型，绝不空转。
2. **一卡一干净上下文 + Sub-Agent 最小投喂契约**：
   - 默认 `single` 单 Agent 干净上下文推进，禁止在超长历史窗口跨卡盲跑；
   - 派发 `low` 只读调研或 `parallel` Sub-Agent 时，**只允许传 4 样**：单卡目标边界 + 授权 `scope` 路径 + 对应模块 `AGENTS.md` / 相关难点 + 验收命令 AC；**严禁透传主会话冗长历史或其他并发卡上下文**。
3. **纯粹门禁 + 外层熔断解耦**：
   - 代码质量检查统一跑纯粹的 `make check`（即 `rail check`，不带 `--card` 耦合）；
   - 卡片失败计数与 3 次同错 / 8 次总计熔断由外层调度调用 `circuit_breaker.py record --card <CARD-ID>` 记账并在通过后 `reset`；`medium` 同错连败 **2 次** 自动升档 `high` 攻坚第 3 次，触发熔断或配额耗尽立刻停机写回 `Blocked` 交给人。
4. **提交前精简评审与里程碑交付汇报**：
   - 单卡 `make check` 全绿后按需跑 `make review`（`rail review` 两段式省 Token 评审），随后按 `rail-commit` 原子提交并更新 `BOARD.md`；
   - 里程碑全部完成后输出汇总单（已完成卡片与 commit、门禁结果、高频错误指纹及高花费/低缓存命中率卡片）。
