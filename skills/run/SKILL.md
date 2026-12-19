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
3. **动态微调边界（仅限两项）**：
   - **脏活隔离**：执行中临时需翻大段日志或跨模块搜调用链时，按需派 `low` 档只读子 Agent 带回浓缩结论；
   - **连败升档**：`medium` 档位同错连败 **2 次** 时，第 3 次自动升档交回 `high` 攻坚；仍失败立刻熔断。
4. **硬性停机与里程碑交付汇报**：
   - 每张卡必须跑通项目 `bash scripts/gate_check.sh --card <CARD-ID>`；触发熔断、配额耗尽或高危 `ask` 审批时**立刻停机**交给人；
   - 单卡全绿后按 `rail-commit` 原子提交并更新 `BOARD.md`；里程碑全部完成后输出汇总单（已完成卡片与 commit、门禁结果、高频错误指纹及高花费/低缓存命中率卡片）。
