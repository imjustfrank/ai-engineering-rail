# ai-engineering-rail 仓库路由（AGENTS.md）

> 本仓库本身是一个原生 Antigravity Plugin（兼顾 Claude Code 护栏格式），所有运行时脚本严格使用 Python 3 标准库（零第三方依赖）。

| 路径 | 职责 | 修改说明 |
| :--- | :--- | :--- |
| `plugin.json` & `hooks.json` | 插件清单与根级生命周期钩子 | `hooks.json` 必须位于仓库根目录，cwd 为根目录 |
| `rules/AGENTS.md` | 全局常驻规则（原生 Plan 增补契约 + 安全红线） | 严控在 40 行以内，严禁堆砌长篇规范 |
| `skills/*/SKILL.md` | 按需渐进式加载的 6 大工程技能 | 必须含合规 YAML frontmatter（`name` / `description`） |
| `scripts/` | 0-Token 护栏、熔断器、插件自检与安装脚本 | 仅用 Python 标准库，须通过 `mypy --strict` |
| `tests/` | 插件结构端到端自测与护栏边界单测 | 严禁未授权删改既有断言 |
| `kanban/BOARD.md` | 版本卡片与 `Blocked` 熔断记录 | 动手前看当前卡片状态 |

## 验收命令
- 全量门禁：`bash scripts/gate_check.sh`
