---
name: rail-run
description: >-
  Execute milestone tasks from kanban/BOARD.md with clean per-card context,
  on-demand model tiering and read-only research subagent routing, circuit-breaker
  protection, and milestone summary reporting. Use when running a multi-card
  milestone after the user has approved the Plan.
---

# 里程碑接力执行与按需路由（rail-run）

在人审完里程碑 Plan 与看板拆卡后，按卡稳步推进，把人工介入收敛到**里程碑验收与异常处理**。

## 核心规则

1. **一卡一干净上下文（防上下文腐化）**：
   - 从 `kanban/BOARD.md` 认领下一张已对齐卡片，先填好 `In Progress` 契约（目标边界 / 涉及文件 / AC）；
   - 只读取与当前卡直接相关的文件，禁止在超长历史窗口里跨多张卡盲跑。
2. **三类按需算力路由（严禁单卡中途乱切模型断缓存）**：
   - **开卡静态定档**：架构/接口设计、疑难排障卡使用 `strong` 旗舰档位；接口已框死的 CRUD / 采集器 / 补单测 / 文档卡使用 `fast` 高性价比档位；
   - **脏活隔离路由**：需要全库搜调用链、翻大段报错日志或调研外部文档时，派只读 `research` 子 Agent 去查，只带回简洁结论，保护主上下文；
   - **连败自动升档**：轻量档位在同一报错连败 **2 次** 时，第 3 次自动交回 `strong` 旗舰档位攻坚一次；仍失败则立即触发熔断。
3. **硬性停机与自动写回 `Blocked`**：
   - 每张卡必须跑通项目 `bash scripts/gate_check.sh --card <CARD-ID>`；
   - 触发 3 次同错熔断、单卡预算超标或高危 `ask` 审批时，**立刻停机**交由人工决策，禁止盲目重试。
4. **里程碑交付汇报**：
   - 单卡通过后按 `rail-commit` 做原子提交并更新 `BOARD.md`；
   - 里程碑全部卡片完成后，输出汇总单：已完成卡片与 commit 列表、门禁验收结果，以及（若已启用 `token-ledger`）**花费最高的 Top 卡片与缓存命中率异常卡片**。
