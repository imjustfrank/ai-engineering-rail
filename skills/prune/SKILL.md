---
name: rail-prune
description: >-
  Audit a project's AGENTS.md, rules, and skills to codify recurring errors into
  0-Token static checks and prune redundant, conflicting, or obsolete prompts.
  Use after a milestone review, after repeated Blocked failures, or after a major
  base-model upgrade to keep token bills low and accuracy high.
---

# 错题代码化与 Prompt 消融瘦身（rail-prune）

防止工程规范“只进不出”越积越厚，把踩过的坑变成 0-Token 代码护栏，并定期删掉过时提示词。

## 执行步骤

1. **收集输入事实**：
   - 读取目标项目的 `AGENTS.md`（含子目录规则）、`kanban/BOARD.md` 的 `Blocked` / `Done` 记录、近 10 次 `git log --stat`，以及（若有）`token-ledger` 的高花费/低命中率卡片统计。
2. **错题分层回流（先代码化、后 Prompt）**：
   - **可代码化项（第一优先）**：识别哪些反复靠嘴说的规范可直接写成 AST 守卫、`ruff`/`clang-tidy` 规则或回归单测；落地代码检查后**立刻删除原文字规则**；
   - **局部 vs 全局分流**：业务专属坑留在当前项目的模块 `AGENTS.md` 并标注 `[YYYY-MM 来源]`；跨项目共性坑（如通用 git/评审/安全问题）提炼回流到 `ai-engineering-rail` 全局插件。
3. **挖掘冗余与过时 Prompt（做减法）**：
   - 严禁触碰标注 `[SAFETY-LOCK]` 的安全红线；
   - 逐条审计其余规则，标记三类待删候选：① 与 Linter/编译器/AST 守卫重复的废话；② 互相冲突的指令；③ 针对旧模型的啰嗦微操拐杖。
4. **验证并输出瘦身报告**：
   - 删改规则后跑通项目 `gate_check.sh`（有历史错题集时做删前/删后通过率与 Token 对比）；
   - 输出简洁对比：下沉了几条 0-Token 规则、删减了多少行/字节 Prompt、以及建议回流全局的共性条目。
