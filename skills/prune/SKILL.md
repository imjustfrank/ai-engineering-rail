---
name: rail-prune
description: >-
  Audit a project's AGENTS.md, CLAUDE.md, and skills using deterministic static
  checks and isolated git-worktree A/B ablation to codify recurring errors into
  0-Token scripts and prune redundant or obsolete prompts. Use after a milestone
  review, after repeated Blocked failures, or after a major base-model upgrade.
---

# 错题代码化与 Prompt 消融瘦身（rail-prune）

防止工程规范“只进不出”越积越厚：先用 0-Token 脚本采集客观体检事实，再结合当前项目特点分析与修正。

## 执行步骤

1. **第一步：先跑 0-Token 静态体检（免费拿事实，绝不盲猜）**
   - 运行内嵌体检脚本 [prompt_audit.py](./scripts/prompt_audit.py)：
     ```bash
     python3 ./scripts/prompt_audit.py <target_repo_path>
     ```
   - 收集客观指标：根规则行数/字节是否超标（`BLOAT_ROOT`）、与已配工具（`ruff`/`mypy`/`clang-format`/`clang-tidy`）重复的废话（`REDUNDANT_WITH_TOOL`）、不存在的死路径引用（`BROKEN_REF`）、缺少 `[YYYY-MM 来源]` 标签的补丁（`UNTAGGED_RULE`）及 `kanban/BOARD.md` 中的 `BLOCKED_HOTSPOT`。
2. **第二步：因项目制宜做分层回流与删减决策**
   - **严禁触碰 `[SAFETY-LOCK]` 安全红线**；
   - **先代码化、后 Prompt**：能转成 `ruff`/`clang-tidy`/AST 守卫或回归单测的高频坑，先写 0-Token 代码检查，再立刻删除原文字规则；
   - **区分局部 vs 全局回流**：业务专属坑留本项目模块 `AGENTS.md` 并补 `[YYYY-MM 来源]` 标签；跨项目共性坑提炼回流到 `ai-engineering-rail`；
   - 结合 `token-ledger`（若有）排查“成功但很贵 / 缓存命中率偏低”的高花费卡片，检查是否因冗长上下文导致反复重读。
3. **第三步：大里程碑或模型升级后跑隔离 Worktree 消融实证（可选）**
   - 对拿不准能否删除的旧规则，调用 [ablation_eval.py](./scripts/ablation_eval.py) 在隔离 `git worktree` 中用项目 5～10 道历史真实任务跑 `Baseline vs Candidate` 对比：
     - `KEEP`：删后通过率下降 → 保留；
     - `CUT`：删后通过率不降且节省上下文 → 经人确认后删除。
4. **第四步：验证并汇报瘦身对比**
   - 修正完成后跑通目标项目的 `gate_check.sh`，输出清晰对比：下沉了几条 0-Token 检查、删减了多少行/字节 Prompt、以及建议回流全局的共性条目。
