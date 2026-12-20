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

在人审完里程碑 Plan（已覆盖落盘至 `kanban/PLAN.md`）与 `kanban/BOARD.md` 拆卡后，以 `kanban/PLAN.md` 为设计依据、以 `kanban/BOARD.md` 为状态墙按卡稳步推进，把人工介入收敛到**里程碑验收与异常处理**。

## 核心规则

1. **派单前必跑 0-Token 路由守卫（只管两件事：不冲突 + 找模型）**：
   - 从本机 `~/.config/ai-engineering-rail/routing.yml`（默认模板见 `config/routing.default.yml`）读取 `high` / `medium` / `low` 档位到当前工具实际模型（及备选链）的映射；支持 `<runner>:<model>` 可插拔外部执行器（由 `scripts/runners/<runner>.py` 提供探活与适配）；
   - 派发前执行 `route_check.py --project-dir <repo>` 校验 `kanban/BOARD.md` 与目标卡片批次，命中任一物理硬红线即刻拦截（外部执行器探活未就绪时自动顺延同链下一个原生模型）：
     - `ROUTE-01`：并行卡 `scope` 存在目录重叠或父子包含 → 强制降级 `single` 串行；
     - `ROUTE-02`：前置 `depends` 尚未进入 `Done` 列 → 禁止提前派发；
     - `ROUTE-03`：并发 Sub-Agent 数超出 `max_parallel_subagents` → 限流排队；
     - `ROUTE-04`：缺 `scope`、档位非法、或该工具已将该档位设为 `disabled` → 拦截提示；
     - `ROUTE-QUOTA`：主模型额度耗尽时优先按逗号备选链顺延；若整条备选链均无额度，立刻暂停并交给人切换模型，绝不空转。
2. **一卡一干净上下文 + Sub-Agent 最小投喂契约（含外部执行器防套娃）**：
   - 默认 `single` 单 Agent 干净上下文推进，禁止在超长历史窗口跨卡盲跑；
   - 派发 `low` 只读调研或 `parallel` Sub-Agent 时，**只允许传 4 样**：单卡目标边界 + 授权 `scope` 路径 + 对应模块 `AGENTS.md` / 相关难点 + 验收命令 AC；**严禁透传主会话冗长历史或其他并发卡上下文**；
   - 当 `resolved_targets` 命中外部执行器（`runner != native`，如 `gemini-app`）时：优先调同名 MCP 或 `scripts/runners/` 对应适配器派发，并在任务书中显式声明**禁止在外部执行器内再次递归调用 `rail-run` 或外部派活工具（防套娃）**；若卡片需要联网（`curl`/装包/`git push`）或本机钥匙串命令（`gh`/`ssh`），派单校验时传 `--exhausted <runner>` 一键跳过并顺延原生模型。
3. **纯粹门禁 + 极简失败级联（`low → medium → high → Blocked`）**：
   - 代码质量检查统一跑纯粹的 `make check`（即 `rail check`，不带 `--card` 耦合）；
   - 外层调度调用 `circuit_breaker.py record --card <CARD-ID>` 记账并在通过后 `reset`，遵循固定自然阶梯：**`low` 门禁失败 1 次直接升档 `medium`**，**`medium` 同错连败 2 次升档 `high`**，**任何卡同错连续 3 次（或总计 8 次）立即熔断写回 `Blocked` 交给人**。
4. **提交前精简评审与里程碑交付汇报**：
   - 单卡 `make check` 全绿后按需跑 `make review`（`rail review` 两段式省 Token 评审），随后按 `rail-commit` 原子提交并更新 `BOARD.md`；
   - 里程碑全部完成后输出汇总单（已完成卡片与 commit、门禁结果、高频错误指纹及高花费/低缓存命中率卡片）。

## 高风险卡可选：红绿双 Agent（Red-Green TDD）

涉及核心/高风险逻辑卡时，可按以下 4 步执行独立出题与实现，防止自写自测产生假绿：

1. **Red（独立出题 Agent）**：零实现上下文，仅投喂需求规格、接口签名与边界输入，严禁读取或修改 `src/`，只写 `tests/` 用例并跑 `make check` 确认合理红灯；
2. **Lock（考卷只读锁）**：测试落盘后自动受 `pre_tool_guard.py` + `rail check` 只读保护，无需额外操作；
3. **Green（独立答题 Agent）**：仅看 `tests/` 契约与规格、只改 `src/`，严禁删改任何测试断言，直至 `make check` 全绿；
4. **Dispute（规格争议停机）**：若答题 Agent 认为测试用例规格本身有误，禁止私自改测试，必须停机汇报原因交由人工决策或回到 Red 阶段修订契约。
