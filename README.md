# ai-engineering-rail

面向应用落地的轻量、跨项目全局 AI 研发工程插件包——**一份源码同时兼容 Antigravity、Claude Code 与 Codex CLI**，纯 Python 3.12 标准库，零第三方运行时依赖。

**核心理念**：将**全局控制面**（原生 Plan 增补契约、原子提交、通用/C++ 评审 SOP、里程碑接力与算力路由、Prompt 体检与消融瘦身、0-Token 安全护栏）从具体业务仓库解耦出来，按需渐进式加载；让每个业务仓库只保留极薄的“项目专属插座”（≤30 行 `AGENTS.md` + `kanban/BOARD.md` + 本地门禁脚本）。

---

## 一、三端一键安装与卸载（默认安装全部三端）

### 方式 A：远程 `curl` 一键安装（最简单，默认 `--target all`）

```bash
# 一键克隆至 ~/.ai-engineering-rail 并同时配置 Antigravity + Claude Code + Codex
curl -fsSL https://raw.githubusercontent.com/imjustfrank/ai-engineering-rail/main/scripts/install.sh | bash

# 如需仅安装某一端，可传 --target 参数
curl -fsSL https://raw.githubusercontent.com/imjustfrank/ai-engineering-rail/main/scripts/install.sh | bash -s -- --target claude-code

# 一键安全卸载（清理软链、钩子与注入块，自动备份且不伤既有配置）
curl -fsSL https://raw.githubusercontent.com/imjustfrank/ai-engineering-rail/main/scripts/install.sh | bash -s -- --uninstall
```

### 方式 B：本地克隆开发模式

```bash
git clone git@github.com:imjustfrank/ai-engineering-rail.git
cd ai-engineering-rail

# 默认 --target all，直接软链到当前克隆目录
bash scripts/install.sh
bash scripts/install.sh --uninstall
```

---

## 二、整体工作流与脚本职责说明

日常开发从 Plan 到复盘瘦身，**Skills 管流程判断（大脑），`scripts/` 管 0-Token 确定性兜底（护栏与手脚）**：

```mermaid
flowchart LR
    A["1. 原生 /plan<br/>(rules/AGENTS.md 增补边界/AC/拆卡)"] --> B["2. 里程碑按卡执行<br/>(rail-run + 按需路由)"]
    B --> C{"3. 事前硬拦截<br/>scripts/pre_tool_guard.py"}
    C -- "高危命令/改测试: deny<br/>改护栏: ask" --> B
    C -- "allow" --> D["4. 事后确定性门禁<br/>scripts/gate_check.sh"]
    D -- "失败: 记录指纹" --> E["scripts/circuit_breaker.py<br/>(同错3次自动写入 Blocked)"]
    E -- "熔断停机交给人" --> F["人工介入调整 Plan/Task"]
    D -- "全绿" --> G["5. 原子提交 & 评审<br/>(rail-commit / rail-review / rail-cpp-review)"]
    G --> H["6. 里程碑复盘瘦身<br/>(rail-prune: prompt_audit + ablation_eval)"]
```

- **`scripts/pre_tool_guard.py`**（事前拦截）：在 AI 执行终端命令或写文件**之前**拦截高危操作（`git reset --hard`、强推、`--no-verify`、删库、删改测试断言），修改护栏脚本或**超出当前工作目录**修改文件时弹 `ask` 交由人拍板。
- **`scripts/guard_tests.py`**（事后防篡改）：在门禁与提交阶段扫描 `tests/` 的 `git diff`，兜底拦截删除既有断言或注入 `skip`/`xfail`。
- **`scripts/circuit_breaker.py`**（死循环熔断）：剥离测试耗时抖动后计算错误指纹，同错连败 3 次或单卡超过 8 次自动停机并幂等写入 `kanban/BOARD.md` 的 `Blocked` 列。
- **`scripts/gate_check.sh`**（门禁总入口）：一键串联静态检查、类型检查、结构校验、`guard_tests.py` 与测试，并在失败时联动 `circuit_breaker.py`。
- **`scripts/validate_plugin.py`**（插件自检）：校验清单、Hook 端到端可执行性、规则行数预算与所有 `SKILL.md` Frontmatter。
- **`scripts/install.sh`**（三端安装器）：负责把同一份源码以软链/非破坏性合并方式部署到三端。

---

## 三、三端兼容矩阵（特有 vs 通用一览）

| 仓库文件 / 目录 | 归属类型 | Antigravity | Claude Code | Codex CLI |
| :--- | :---: | :--- | :--- | :--- |
| `skills/*/SKILL.md` | **三端通用** | 插件自动加载 | 软链至 `~/.claude/skills/rail-*` | 软链至 `~/.codex/skills/rail-*` |
| `rules/AGENTS.md` | **三端通用** | 插件自动加载 | 按需引用 / 项目 `AGENTS.md` | 标记块注入 `~/.codex/AGENTS.md` |
| `scripts/pre_tool_guard.py` | **跨端兼容** | 由根 `hooks.json` 调用 | 由 `~/.claude/settings.json` 调用 | 由项目 `pre-commit` + `gate_check` 兜底 |
| `plugin.json` & `hooks.json` | **Antigravity 特有** | 原生插件发现与钩子入口 | 不使用 | 不使用 |
| `.claude-plugin/plugin.json` | **Claude Code 特有** | 不使用 | 插件清单发现 | 不使用 |

---

## 四、目录结构

```text
ai-engineering-rail/
├── plugin.json                  # [Antigravity 特有] 插件清单
├── hooks.json                   # [Antigravity 特有] 全局 0-Token PreToolUse 钩子
├── .claude-plugin/plugin.json   # [Claude Code 特有] 插件清单
├── rules/
│   └── AGENTS.md                # [三端通用] 极薄全局契约（原生 Plan 增补 + 安全红线，≤35 行）
├── skills/                      # [三端通用] 按需渐进式加载的 6 大工程技能
│   ├── init/SKILL.md            # rail-init: 新业务项目 10 秒插座注入
│   ├── commit/SKILL.md          # rail-commit: 原子性 git-commit 与门禁规范
│   ├── review/SKILL.md          # rail-review: 确定性优先的通用代码评审
│   ├── cpp-review/              # rail-cpp-review: clang-format / clang-tidy + C++ 风险清单
│   │   ├── SKILL.md
│   │   └── resources/(.clang-format, .clang-tidy)
│   ├── run/SKILL.md             # rail-run: 里程碑按卡接力、按需算力路由与熔断止损
│   └── prune/                   # rail-prune: 错题代码化、Prompt 静态体检与消融瘦身
│       ├── SKILL.md
│       └── scripts/
│           ├── prompt_audit.py  # 0-Token Prompt 静态体检器（只测不改）
│           └── ablation_eval.py # 隔离 git-worktree A/B 消融评测运行器
├── scripts/                     # 跨技能全局护栏、校验与三端安装脚本
└── tests/                       # 插件结构、三端安装、护栏与消融工具全量单测
```

---

## 五、Prompt 体检与消融工具速查

```bash
# 1. 对任意业务仓库跑 0-Token 静态体检（只读，不修改文件）
python3 skills/prune/scripts/prompt_audit.py /path/to/your-repo

# 2. 在隔离 git worktree 中跑 A/B 规则消融评测
python3 skills/prune/scripts/ablation_eval.py \
  --repo /path/to/your-repo \
  --tasks /path/to/tasks.json \
  --prompt-file AGENTS.md \
  --remove-text "<待消融规则片段>" \
  --runner-cmd "claude -p {prompt}"
```

## 六、业务项目初期快捷放开（`.rail-unlock`）

> **注意：`.rail-unlock` 必须创建在你的「具体业务项目根目录」（不是 `ai-engineering-rail` 仓库里）**，且建议写入业务项目的 `.gitignore` 防止误提交。

```bash
# 进入你的业务项目根目录
cd /path/to/your-business-repo

# 项目初期：人工开启本目录自由修改（放开当前目录内 tests/ 与 scripts/，减少弹窗打扰）
touch .rail-unlock

# 进入稳定期：人工一键切回严格护栏模式
rm .rail-unlock
```

- **目录边界硬隔离**：即使开启了 `.rail-unlock`，它也**只对当前业务项目目录内部生效**；一旦 AI 试图编辑当前目录以外的文件，仍会强制弹窗 `ask` 请人确认。
- **两条底线永不放开**：① 不可逆高危命令（`git reset --hard`、强推、`--no-verify`、删库）始终 `deny`；② AI 无法自己运行 `touch .rail-unlock` 或写该文件，开关权完全掌握在人手里。

## 七、开发与全量门禁验收

```bash
uv sync
bash scripts/gate_check.sh
```
