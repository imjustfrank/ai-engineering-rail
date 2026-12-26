# ai-engineering-rail 仓库路由（AGENTS.md）

> 本仓库是跨工具（**Antigravity / Claude Code / Codex CLI**）的轻量全局 AI 研发插件包，所有运行时脚本严格使用 Python 3 标准库（零第三方依赖）。

| 路径 | 职责 | 特有 / 通用说明 |
| :--- | :--- | :--- |
| `plugin.json` & `hooks.json` | Antigravity 插件清单与根级钩子 | **Antigravity 特有**；`hooks.json` 须在根目录 |
| `.claude-plugin/plugin.json` | Claude Code 插件清单 | **Claude Code 特有** |
| `rules/AGENTS.md` | 全局常驻契约（原生 Plan 增补 + 安全红线） | **三端通用**；严控 ≤40 行 |
| `skills/*/SKILL.md` | 5 个核心 Skill与 `skills/prune/scripts/` | **三端通用**；须含合法 YAML frontmatter |
| `language-packs/{cpp,py,ts}/` | 独立检查脚本、风险清单、语言模板 | 不注册顶层 Skill |
| `scripts/` | 跨技能护栏、熔断器、插件自检与三端安装器 | **三端通用**；仅用标准库且须过 `mypy --strict` |
| `tests/` | 插件结构、三端安装、护栏与消融工具单测 | 严禁未授权删改既有断言 |
| `kanban/BOARD.md` | 版本卡片与 `Blocked` 熔断记录 | 动手前看当前卡片状态 |

## 验收命令
- 首次运行准备：`uv sync --frozen`、`npm ci --prefix examples/ts-smoke-demo`，并提供 C++20 编译器、CMake、CTest 与 Clang 工具。
- 全量门禁：`bash scripts/gate_check.sh`
