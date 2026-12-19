---
name: rail-commit
description: >-
  Enforce atomic Git commits with pre-commit gate verification and Conventional
  Commits messages. Use whenever the user asks to commit, stage, split commits,
  or push changes cleanly without mixing unrelated concerns.
---

# 原子性提交规范（rail-commit）

确保每次提交职责单一、可独立回滚、且 100% 通过确定性门禁。

## 执行步骤

1. **检查工作区变更**：运行 `git status --short` 与 `git diff --stat`，按业务/工程职责将改动划分为独立的原子集合（例如：`护栏/CI` 与 `业务功能` 拆开，禁止一次提交混入无关模块）。
2. **提交前必过门禁**：
   - 若项目存在 `scripts/gate_check.sh`，先运行确认全绿；
   - **严禁使用 `git commit --no-verify` 或 `-n` 绕过 pre-commit 钩子**；
   - 严禁使用 `git push --force` / `-f` 覆盖远端历史。
3. **分批原子暂存与提交**：
   - 显式 `git add <files...>`（慎用 `git add -A` 误带临时文件或 `.env`）；
   - 先执行 `git log --oneline -n 5` 确认仓库既有提交语言风格，摘要语言**必须与历史提交保持一致**（新仓库默认中文）；
   - 提交信息遵循 Conventional Commits：`<type>(<scope>): <简洁摘要>`（常用 type：`feat`、`fix`、`refactor`、`test`、`docs`、`chore`）；
   - 确保每个原子提交单独存在时均可编译、通过静态检查与单测。
4. **提交后核验**：运行 `git log --oneline -n 5` 与 `git status --short` 确认工作区干净；仅在用户明确要求时执行常规 `git push`。
