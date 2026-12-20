# rail-prune 设计说明与使用指南

> 本文档面向**人类阅读与复盘**，解释 `rail-prune` 为什么这样设计以及何时使用；AI 执行时只加载同目录精简的 [SKILL.md](./SKILL.md)，不消耗额外上下文 Token。

---

## 一、核心定位：工程化的 Agent Prompt 检验与代谢系统

日常使用 AI 开发时，最常见的隐患是 **Prompt / 规则文档只进不出**：每踩一个坑就往 `AGENTS.md` 或 `CLAUDE.md` 追加几条文字。几个月后规则膨胀到几百行，不仅每次对话白烧 Token、稀释注意力，而且很多老补丁在新一代底座模型上早已多余，甚至与现有 Linter 重复。

`rail-prune` 把 Prompt 当作**需要定期重构和清理死代码的工程资产**，通过「初筛 → 分类下沉 → 消融验证」三层分工完成新陈代谢：

```mermaid
flowchart LR
    A["1. 0-Token 静态初筛<br/>scripts/prompt_audit.py"] --> B["2. 人机语义判别与分层消化<br/>确定性红线 → 写代码/单测<br/>灵活经验 → 留精简 Prompt"]
    B --> C["3. 按需隔离消融验证<br/>scripts/ablation_eval.py<br/>(git worktree Baseline vs Candidate)"]
    C -- "删后变差" --> D["KEEP 保留"]
    C -- "删后效果不降" --> E["CUT 经人确认后删除"]
```

---

## 二、三个容易误解的设计问题

### 1. `prompt_audit.py` 规则写死、局限性高，它的真正角色是什么？
它**不是用来直接删 Prompt 的决策器**，而是一份 **0-Token 客观体检单（初筛雷达）**。
它只负责扫描绝对客观、零歧义的硬指标：
- `BLOAT_ROOT`：根规则文件行数/字节是否超预算；
- `BROKEN_REF`：文档里引用的脚本或路径是否早已被删除（死链接）；
- `REDUNDANT_WITH_TOOL`：是否写了“使用 2 空格缩进 / 运行 ruff”这类已被工具配置覆盖的重复废话；
- `UNTAGGED_RULE`：新增补丁是否缺少 `[YYYY-MM 来源]` 标签（便于日后追溯清理）；
- `BLOCKED_HOTSPOT`：`kanban/BOARD.md` 中反复熔断的高频错题热点。

拿到这份免费体检单后，**真正的删留判断交由 AI 与人结合业务语义完成**，避免 AI 盲扫全库浪费 Token，也不遗漏肉眼容易忽略的死路径。

### 2. “先代码化、再删文字”是不是很僵硬、不够灵活？
恰恰相反，它的本质是**把“确定性红线”和“灵活性判断”分开托管**：
- **确定性、非黑即白的约束**（代码格式、类型检查、禁止插件跨目录 `import`、禁止删改既有测试断言）
  - 写在文字 Prompt 里只是**概率性软约束**（上下文一长 AI 仍可能忘记，且每轮对话都要花 Token 重复提醒）；
  - 下沉为 Linter / AST 守卫（如 `arch_lint.mjs`）或回归单测后，变成 **100% 必拦截的 0-Token 硬约束**，对应的长篇文字立刻可以删掉。
- **模糊的、需要结合场景权衡的经验**（架构取舍、交互品味、业务边界）
  - 本来就不适合写死成代码，继续以极简条目留在 Prompt 中。

### 3. 消融评测（`ablation_eval.py`）怎么运作？什么时候用？
借鉴机器学习里的 **Ablation Study（消融实验）**：
- 在自动创建并清理的隔离 `git worktree` 中，用项目的 5～10 道历史真实任务跑两组对照：
  - **Baseline**：保留某条待评估的 Prompt 规则；
  - **Candidate**：删掉该条 Prompt 规则。
- 观察通过率与返工情况：删后通过率下降 → `KEEP`；删后不降且省上下文 → `CUT`（经人确认后删除）。
- **使用时机**：因为需要真实调用模型、消耗时间与 Token，**平时日常开发不需要跑**；仅在**大里程碑复盘**、**反复出现 `Blocked` 熔断**、或**底座模型跨代升级后清理老模型补丁**时按需运行。

> **不可删除红线**：带有 `[SAFETY-LOCK]` 标记的安全底线（如禁删测试断言、死循环熔断、禁止破坏性 Git 命令）永久禁止消融删除。

---

## 三、常用命令速查（单一 JSON 驱动，跟随项目长期复测）

### 1. 0-Token 静态体检（日常随时跑，只读零修改）
```bash
python3 ~/.gemini/config/plugins/ai-engineering-rail/skills/prune/scripts/prompt_audit.py .
```

### 2. 拷贝消融样本模板到当前业务项目
推荐将样本文件放在业务仓 `kanban/ablation_tasks.json`，随项目长期沉淀，每 2～4 周或模型升级后复测一次：
```bash
cp ~/.gemini/config/plugins/ai-engineering-rail/skills/prune/resources/ablation_tasks.example.json \
   kanban/ablation_tasks.json
```

模板字段说明（见 [ablation_tasks.example.json](./resources/ablation_tasks.example.json)）：
- `id` / `prompt` / `verify_cmd`（必填）：卡片编号、任务描述与客观验收命令；
- `base_commit`（可选，默认 `HEAD`）：回放起点（通常填该卡完成 commit 的父提交，如 `ac28fdc^`）；
- `done_commit` + `test_files`（可选）：AI 跑完后自动从已完成 commit 拉回真实测试文件再跑 `verify_cmd` 判卷；
- `runs`（可选，默认 `1`）：单卡重复运行次数（如设为 `3` 可压住大模型随机抖动）。

### 3. 运行隔离 Git Worktree 消融评测（自动同步当前最新版 `AGENTS.md`）
```bash
python3 ~/.gemini/config/plugins/ai-engineering-rail/skills/prune/scripts/ablation_eval.py \
  --repo . \
  --tasks kanban/ablation_tasks.json \
  --prompt-file AGENTS.md \
  --remove-text "<待验证能否删除的规则片段>" \
  --runner-cmd "claude -p {prompt}"
```
