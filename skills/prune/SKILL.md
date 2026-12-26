---
name: rail-prune
description: Audit agent instructions after a milestone, repeated failures or a model change. Compare a proposed rule removal in isolated worktrees.
---

# 复盘与精简

1. 从本 Skill 目录运行 `python3 scripts/prompt_audit.py <repo>`。将体检发现与真实错误对照，优先补测试或静态检查，项目特例留在项目内。
2. 不删除 [SAFETY-LOCK]。对可疑冗余规则，按[回放说明](./README.md)在隔离工作区比较相同任务。只执行可信命令。
3. 逐例检查结果。KEEP 保留，INVESTIGATE 复查证据，CUT 仅代表可以提交删除建议，经人确认后再删。最终复跑项目门禁。
4. 输出规则变更、验证结果及剩余风险。未来的触发评测和指标定义见 [M5 评测流程](../../docs/M5-evaluation.md)。
