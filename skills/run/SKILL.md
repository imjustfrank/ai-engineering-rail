---
name: rail-run
description: Execute an approved milestone from kanban/PLAN.md and BOARD.md. Use for card dispatch, dependency checks, validation, handoff and failure tracking.
---

# 按卡执行

从当前项目根目录运行。下文 `$RAIL_ROOT` 为本 Skill 真实目录向上两级的插件根目录。

1. 核对批准的目标、边界和 AC。仅选 Todo 或 In Progress 的卡，默认单卡。跨模块只读调研仅返回事实和依据。
2. 派发前执行 `python3 "$RAIL_ROOT/scripts/route_check.py" --cards "$IDS"`，IDS 为实际卡号列表。退出码非零即停。并行时另读[并行条件](./references/parallel.md)。
3. 宿主选模型。每卡只交接目标、允许改动的路径、适用约束和验收命令。仅在用户指定时调用独立 Skill，禁止递归派单，未确认返回状态前不得重复派发。高风险卡按计划使用[红绿验证](./references/red-green.md)。
4. 检查实际 diff，逐条验证 AC。需要评审时用 rail-review 自带的门禁，其余场景用项目门禁。同一工作区状态避免重复跑同一项。记录命令、退出码、测试数和未执行项。
5. 失败时由主 Agent 串行记账一次，使用真实失败日志执行 `python3 "$RAIL_ROOT/scripts/circuit_breaker.py" record --card "$ID" --log-file "$LOG"`。若项目门禁已记账，勿重复。非零即停，核实 Blocked 与指纹。未熔断先找根因再修复。
6. 验证通过后执行 `python3 "$RAIL_ROOT/scripts/circuit_breaker.py" reset --card "$ID"`。按授权用 rail-commit 提交，再更新看板。里程碑汇总各卡、提交、验证证据和剩余风险。
