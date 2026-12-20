<p align="center">
  <strong>简体中文</strong> · <a href="./README.en.md">English</a>
</p>

<p align="center">
  <img src="./assets/readme/hero-zh.svg" width="100%" alt="ai-engineering-rail — 跨 Antigravity、Claude Code 与 Codex CLI 的零依赖 Python 3.12 全局 AI 研发工程轨道，内置 0-Token 安全护栏、三语言门禁、算力路由与 8 大工程技能">
</p>

**ai-engineering-rail** 是一个轻量、跨项目的全局 AI 研发工程插件包——**一份源码同时兼容 Antigravity、Claude Code 与 Codex CLI**，全部运行时脚本仅使用 **Python 3.12 标准库**（零第三方运行时依赖）。

它将**全局控制面**（原生 `/plan` 第一性原理契约、0-Token 事前/事后护栏、三语言确定性门禁 `rail` CLI、里程碑按卡路由、可插拔外部执行器与 Prompt 消融瘦身）从具体业务仓库解耦出来，让每个业务仓库只保留极薄的“工程插座”（`AGENTS.md` + `kanban/BOARD.md` + 薄 `Makefile`）。

## 一键安装与卸载（默认安装全部三端）

```bash
# 远程一键安装：克隆至 ~/.ai-engineering-rail 并同时配置 Antigravity + Claude Code + Codex CLI
curl -fsSL https://raw.githubusercontent.com/imjustfrank/ai-engineering-rail/main/scripts/install.sh | bash

# 仅安装某一端（支持 antigravity / claude-code / codex / all）
curl -fsSL https://raw.githubusercontent.com/imjustfrank/ai-engineering-rail/main/scripts/install.sh | bash -s -- --target claude-code

# 一键安全卸载（清理软链、钩子与注入块，自动备份且不伤既有配置）
curl -fsSL https://raw.githubusercontent.com/imjustfrank/ai-engineering-rail/main/scripts/install.sh | bash -s -- --uninstall
```

<details>
<summary>本地克隆开发模式</summary>

```bash
git clone git@github.com:imjustfrank/ai-engineering-rail.git
cd ai-engineering-rail
bash scripts/install.sh             # 默认 --target all，直接软链到当前克隆目录
bash scripts/install.sh --uninstall
```

</details>

## 研发轨道闭环

<p align="center">
  <img src="./assets/readme/workflow-zh.svg" width="100%" alt="ai-engineering-rail 6 站研发轨道闭环：/plan、rail-run、pre_tool_guard、rail check 与 3 次熔断、两段式评审与原子提交、rail-prune 消融瘦身">
</p>

- **`bin/rail`（`scripts/rail_cli.py`）**：全局统一 CLI，提供 `rail init`（10 秒注入极薄插座 + 静默 IDE 排除）、`rail check`（自动识别 C++ / Python / TypeScript 并执行静态检查、类型检查、测试防篡改与全量单测）与 `rail review`（先过 0-Token 门禁，再输出精简 Diff 与风险清单）。
- **`scripts/pre_tool_guard.py`**（事前拦截）：在 AI 执行终端命令或改文件**之前**拦截高危操作（`git reset --hard`、强推、`--no-verify`、删库、删改测试断言），修改护栏或越出当前工作目录时弹窗 `ask` 交给人拍板。
- **`scripts/guard_tests.py`**（事后防篡改）：门禁阶段扫描 `tests/` 的 `git diff`，兜底拦截删除既有断言或注入 `skip`/`xfail`。
- **`scripts/circuit_breaker.py`**（死循环熔断）：剥离耗时抖动计算错误指纹，同错连败 **3 次** 或单卡超过 **8 次** 自动停机并幂等写入 `kanban/BOARD.md` 的 `Blocked` 列。
- **`scripts/route_check.py` & `scripts/runners/`**（算力路由与可插拔执行器）：读取 `~/.config/ai-engineering-rail/routing.yml` 映射 `high / medium / low` 档位与备选链，校验 `depends` 与并行 `scope` 冲突，并支持可插拔外部执行器（如本机 `gemini-app` 探活与自动顺延原生模型）。

## 8 大按需工程技能（三端通用）

| 技能 | 定位与核心能力 |
| :--- | :--- |
| `rail-init` | 通过 `rail init` 为任意 C++ / Python / TypeScript 项目 10 秒注入极薄工程插座与静默排除规则 |
| `rail-run` | 里程碑按卡干净上下文推进、`route_check.py` 路由校验、失败级联升档、熔断与可选红绿双 Agent TDD |
| `rail-commit` | 强制门禁全绿 + 职责拆分原子暂存 + Conventional Commits 规范提交 |
| `rail-review` | 两段式省 Token 通用评审（先 0-Token `rail check`，再零历史 Diff + 清单复核） |
| `rail-cpp-review` | `clang-format` / `clang-tidy` 确定性门禁 + C++ RAII / 生命周期 / 并发 / UB 风险清单 |
| `rail-py-review` | `ruff` / `mypy` / `pytest` 确定性门禁 + Python 可变默认参数 / 资源泄漏 / 测试防篡改清单 |
| `rail-ts-review` | Biome / ESLint / 严格 `tsc` / Vitest 确定性门禁 + TypeScript / React / Node 风险清单 |
| `rail-prune` | 0-Token Prompt 静态体检（`prompt_audit.py`）+ 隔离 `git worktree` A/B 与历史 commit 回放消融评测（`ablation_eval.py`） |

## 三端兼容矩阵

| 仓库文件 / 目录 | 归属 | Antigravity | Claude Code | Codex CLI |
| :--- | :---: | :--- | :--- | :--- |
| `skills/*/SKILL.md` | **三端通用** | 插件自动加载 | 软链至 `~/.claude/skills/rail-*` | 软链至 `~/.codex/skills/rail-*` |
| `rules/AGENTS.md` | **三端通用** | 插件自动加载 | 按需引用 / 项目 `AGENTS.md` | 标记块注入 `~/.codex/AGENTS.md` |
| `scripts/pre_tool_guard.py` | **跨端兼容** | 由根 `hooks.json` 调用 | 由 `~/.claude/settings.json` 调用 | 由 `pre-commit` + `rail check` 兜底 |
| `plugin.json` & `hooks.json` | **Antigravity 特有** | 原生插件与钩子入口 | 不使用 | 不使用 |
| `.claude-plugin/plugin.json` | **Claude Code 特有** | 不使用 | 插件清单发现 | 不使用 |

## 常用进阶工具

### 1. 业务项目初期快捷放开（`.rail-unlock`）

> 在**具体业务项目根目录**创建 `.rail-unlock`（`rail init` 已将其加入静默排除列表）：

```bash
cd /path/to/your-business-repo
touch .rail-unlock   # 项目初期：放开当前目录内 tests/ 与 scripts/ 的修改拦截
rm .rail-unlock      # 进入稳定期：一键切回严格护栏模式
```

即使开启 `.rail-unlock`，也**仅对当前目录内生效**；越界修改目录外文件仍会弹窗 `ask`，且不可逆高危命令与 AI 私自创建 `.rail-unlock` 始终硬拦截（`deny`）。

### 2. Prompt 静态体检与 Worktree 消融评测

```bash
# 0-Token 静态体检（只读，不修改文件）
python3 skills/prune/scripts/prompt_audit.py /path/to/your-repo

# 隔离 git worktree A/B 消融评测（亦支持历史 commit 回放）
python3 skills/prune/scripts/ablation_eval.py \
  --repo /path/to/your-repo \
  --tasks /path/to/tasks.json \
  --prompt-file AGENTS.md \
  --remove-text "<待消融规则片段>" \
  --runner-cmd "claude -p {prompt}"
```

## 目录结构与自检门禁

<details>
<summary>展开查看完整目录树</summary>

```text
ai-engineering-rail/
├── plugin.json                  # [Antigravity] 插件清单
├── hooks.json                   # [Antigravity] 全局 0-Token PreToolUse 钩子
├── .claude-plugin/plugin.json   # [Claude Code] 插件清单
├── bin/rail                     # 全局统一 CLI 入口（init / check / review）
├── config/routing.default.yml   # 默认 high / medium / low 算力路由模板
├── rules/AGENTS.md              # [三端通用] 极薄全局契约（≤40 行：第一性原理 / Plan 字段 / 安全红线）
├── skills/                      # [三端通用] 8 大工程技能与语言包资源
├── scripts/                     # 护栏、熔断、路由、CLI、可插拔 runners/ 与三端安装器（纯标准库）
└── tests/                       # 29 项插件结构、三端安装、护栏、路由与消融全量单测
```

</details>

```bash
uv sync
bash scripts/gate_check.sh   # ruff + mypy --strict + validate_plugin + guard_tests + pytest (29 passed)
```
