# ai-engineering-rail 任务看板

> 熔断红线：同一报错连续失败 **3 次** 或单卡超过 **8 轮**，立即停机将卡片移入 `Blocked` 并记录报错指纹交给人处理。

## Todo
- *(v0.4 全局 `rail` CLI 与三大自包含语言包已全部交付；下一阶段：Part 3 `zhaojian` 补齐五大支柱插座与错误/Token 遥测闭环)*

## In Progress
- *(空；认领新卡时按标准契约填写)*
<!--
- **`CARD-XX` 卡片标题** `[tier: high|medium|low | route: single|research+single|parallel | scope: dirA,dirB | depends: none|CARD-YY]`
  - 边界：<明确不做什么>
  - AC：<可执行验收命令与通过判据>
-->

## Blocked
- *(暂无卡点)*

## Done
- **`V07-01` ~ `V07-03` 原生 `/plan` 契约升级：第一性原理 3 条硬原则 + `kanban/PLAN.md` 单文件覆盖落盘**（v0.7）：在 `rules/AGENTS.md`（32 行 ≤ 40 行红线）前置固化 3 条第一性原理思考准则与 `kanban/PLAN.md` 唯一落盘规则，同步 `skills/run/SKILL.md` 与 `rail_cli.py` 模板、补齐单测，并在本仓与 `examples/ts-smoke-demo` 完成全链路实测。
- **`V06-01` ~ `V06-03` 可插拔外部执行器微内核架构与本机 Gemini.app（GeminiDock）路由接入**（v0.6）：`route_check.py` 与 `rail_cli.py` 实现零厂商硬编码的通用 `<runner>:<model>` 解析、动态发现 `scripts/runners/*.py` 与 0-Token 探活自动降级；新增可插拔适配器 `scripts/runners/gemini_app.py`（含 `resolve-mount` 探活、`.gemini-task/` 自动排除与 `rail review --ai gemini-app`）；同步 `rules/AGENTS.md`、`skills/{run,review}/SKILL.md` 及本机 `~/.config/ai-engineering-rail/routing.yml`（`medium`/`low` 优先 `gemini-app:Neon`），全量门禁与本机 Gemini.app 实测通过。
- **`V05-01` 统一 4 处门禁测试守卫识别 `.rail-unlock` 单钥匙并加入 `rail init` 排除列表**（v0.5）：`guard_tests.py` 与 C++/Python/TS 三大 runner 统一识别项目根 `.rail-unlock`（兼容 `ALLOW_TEST_MODIFY=1`），`rail_cli.py` 自动将 `.rail-unlock` 写入 `.git/info/exclude` 防误提交，补齐 2 个隔离单测。
- **`V05-02` 在全局契约与 `rail-run` 中沉淀高风险卡「独立出题 + 考卷只读」红绿双 Agent 规范**（v0.5）：更新 `rules/AGENTS.md`（27 行）与 `skills/run/SKILL.md`（Red / Lock / Green / Dispute 四步协议）。
- **`CARD-01` 插件底座与零依赖护栏脚本**（v0.1）：初始化 `plugin.json`、`hooks.json`、`rules/AGENTS.md`（≤35 行原生 Plan 增补契约）、`pyproject.toml`、`scripts/`（`pre_tool_guard.py` 修复串联命令误伤、`guard_tests.py`、`circuit_breaker.py`、`validate_plugin.py`、`gate_check.sh`、`install.sh`）。
- **`CARD-02` 六大按需工程技能与 C++ 模板**（v0.1）：落地 `rail-init`、`rail-commit`、`rail-review`、`rail-cpp-review`（含默认 `.clang-format`/`.clang-tidy` 模板）、`rail-run`、`rail-prune`。
- **`CARD-03` 端到端自测、CI 门禁与初版发布**（v0.1）：补齐 `tests/test_plugin_structure.py`、`tests/test_guardrails.py`、`.github/workflows/ci.yml`、`README.md`，全量 6 道门禁通过并推送 `origin/main`。
- **`CARD-04` 三端原生支持与安装器升级**（v0.2）：新增 `.claude-plugin/plugin.json`；升级 `scripts/install.sh` 支持 `--target all|antigravity|claude-code|codex` 与 `--uninstall`（自动备份 Claude `settings.json` 与 Codex 标记块安全注入）；补齐临时 `$HOME` 端到端单测。
- **`CARD-05` 0-Token Prompt 静态体检器**（v0.2）：新增 `skills/prune/scripts/prompt_audit.py`（检测超行超字节、工具重复废话、死路径引用、缺来源标签与 `Blocked` 热点）；`ruff` 与 `mypy --strict` 同步覆盖 `skills/prune/scripts/`。
- **`CARD-06` 隔离 Worktree 消融器与 `rail-prune` 闭环**（v0.2）：新增 `skills/prune/scripts/ablation_eval.py`（自动创建并清理隔离 `git worktree` 跑 `Baseline vs Candidate` 输出 `KEEP`/`CUT` 判定）；升级 `skills/prune/SKILL.md` 串联体检与消融闭环并补齐全量单测。
- **`RAIL-01` ~ `RAIL-04` 语言无关事前守卫、`ts-review` 与零依赖路由引擎**（v0.3）：`pre_tool_guard.py` 彻底去语言化；新增 `skills/ts-review/` 与 `prompt_audit.py` 的 Biome/tsc 识别；固化 `/plan` 固定看板模板与 3 条路由规则，新增零依赖 2 层 YAML 解析器、`scripts/route_check.py`（5 条路由硬拦截）及 `install.sh` 自动初始化 `~/.config/ai-engineering-rail/routing.yml`。
- **`CLI-01` 实现全局 `rail` CLI 微内核与 `install.sh` 挂载**（v0.4）：新增 `bin/rail`、`scripts/rail_cli.py`（语言包动态发现、`init`/`format`/`check`/`review`、`.git/info/exclude` 零污染 IDE 同步），升级 `scripts/install.sh` 挂载 `~/.local/bin/rail`。
- **`CLI-02` ~ `CLI-04` C++ / Python / TS 三大自包含语言包**（v0.4）：3 路并发落地 `skills/{cpp,py,ts}-review/` 的统一规则文件、薄 `Makefile.tpl` 与零依赖 `scripts/runner.py`（含规则本地覆盖优先级与细粒度测试防篡改）。
- **`CLI-05` 技能升级、示例靶场薄 Makefile 切换与全量验收**（v0.4）：更新 `rail-init`/`rail-review`/`rail-run`，将 `examples/{cpp,ts}-smoke-demo` 瘦身为 14 行薄 `Makefile` 并补齐 `tests/test_rail_cli.py` 端到端单测。
