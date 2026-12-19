# ai-engineering-rail 任务看板

> 熔断红线：同一报错连续失败 **3 次** 或单卡超过 **8 轮**，立即停机将卡片移入 `Blocked` 并记录报错指纹交给人处理。

## Todo
- *(v0.1 与 v0.2 均已完成；后续规划：结合 `token-ledger` 输出消融前后的真实 Token 费用对比)*

## In Progress
- *(空；认领新卡时按下方最小契约填写，供跨会话干净接力)*
<!--
- **`CARD-XX` 卡片标题**
  - 目标与边界：<一句话目标；明确不做什么>
  - 涉及文件：<最小文件列表>
  - 验收标准：<可脚本验证的 AC>
  - 建议档位：`strong` / `fast`
-->

## Blocked
- *(暂无卡点)*

## Done
- **`CARD-01` 插件底座与零依赖护栏脚本**（v0.1）：初始化 `plugin.json`、`hooks.json`、`rules/AGENTS.md`（≤35 行原生 Plan 增补契约）、`pyproject.toml`、`scripts/`（`pre_tool_guard.py` 修复串联命令误伤、`guard_tests.py`、`circuit_breaker.py`、`validate_plugin.py`、`gate_check.sh`、`install.sh`）。
- **`CARD-02` 六大按需工程技能与 C++ 模板**（v0.1）：落地 `rail-init`、`rail-commit`、`rail-review`、`rail-cpp-review`（含默认 `.clang-format`/`.clang-tidy` 模板）、`rail-run`、`rail-prune`。
- **`CARD-03` 端到端自测、CI 门禁与初版发布**（v0.1）：补齐 `tests/test_plugin_structure.py`、`tests/test_guardrails.py`、`.github/workflows/ci.yml`、`README.md`，全量 6 道门禁通过并推送 `origin/main`。
- **`CARD-04` 三端原生支持与安装器升级**（v0.2）：新增 `.claude-plugin/plugin.json`；升级 `scripts/install.sh` 支持 `--target all|antigravity|claude-code|codex` 与 `--uninstall`（自动备份 Claude `settings.json` 与 Codex 标记块安全注入）；补齐临时 `$HOME` 端到端单测。
- **`CARD-05` 0-Token Prompt 静态体检器**（v0.2）：新增 `skills/prune/scripts/prompt_audit.py`（检测超行超字节、工具重复废话、死路径引用、缺来源标签与 `Blocked` 热点）；`ruff` 与 `mypy --strict` 同步覆盖 `skills/prune/scripts/`。
- **`CARD-06` 隔离 Worktree 消融器与 `rail-prune` 闭环**（v0.2）：新增 `skills/prune/scripts/ablation_eval.py`（自动创建并清理隔离 `git worktree` 跑 `Baseline vs Candidate` 输出 `KEEP`/`CUT` 判定）；升级 `skills/prune/SKILL.md` 串联体检与消融闭环并补齐全量单测。
- **`RAIL-01` ~ `RAIL-04` 语言无关事前守卫、`ts-review` 与零依赖路由引擎**（v0.3）：`pre_tool_guard.py` 彻底去语言化；新增 `skills/ts-review/` 与 `prompt_audit.py` 的 Biome/tsc 识别；固化 `/plan` 固定看板模板与 3 条路由规则，新增零依赖 2 层 YAML 解析器、`scripts/route_check.py`（5 条路由硬拦截）及 `install.sh` 自动初始化 `~/.config/ai-engineering-rail/routing.yml`。
