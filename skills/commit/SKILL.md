---
name: rail-commit
description: Stage and create atomic Git commits when the user requests a commit or split. Push only on explicit request. Do not trigger for explaining a past commit.
---

# 原子提交

1. 用 `git status --short`、`git diff` 和 `git diff --cached` 识别既有工作。遇到未完成的 merge、rebase、cherry-pick 或 revert 先确认意图。
2. 按独立可回滚的目标分组，显式暂存授权路径。逐项核对暂存清单与差异，排除凭据、临时文件及无关内容。不重置用户暂存区，有混合改动时仅提交确认过的内容。
3. 优先执行项目 `bash scripts/gate_check.sh`，否则使用项目约定门禁。若同一快照已有完整证据则复核结果。禁止跳过钩子或强推。
4. 按仓库历史语言使用 Conventional Commits。用 `git show --stat HEAD` 和 `git status --short` 核实实际提交与剩余修改。仅按明确请求推送。
