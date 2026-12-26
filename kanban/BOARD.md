# ai-engineering-rail 任务看板

> v0.8 同错连续 3 次或累计失败 8 次移入 Blocked。
>
> v0.8 已验收。隔离 HOME 验证三端安装、升级、重装和卸载。无解锁标记的干净副本通过全部六项门禁，pytest 53/53。示例通过 CTest 1/1、Vitest 3/3。M5 仅交付[流程文档](../docs/M5-evaluation.md)。

## Todo

## In Progress

## Blocked

## Done
- **`V08-01` 从任务校验中移除模型策略** `[tier: high | route: single | scope: scripts/route_check.py,tests | depends: none]`
  - 边界：保留看板校验，移除选模、配额链和切换策略。禁止依赖宿主 YAML。
  - AC：`uv run pytest -q tests/test_dispatch.py`。无配置与损坏的旧配置给出相同结果。依赖、并发上限和父子目录冲突仍可拦截。
- **`V08-02` 移除内置执行器与安装器配置生成** `[tier: high | route: research+single | scope: scripts,config,skills/run,skills/review,tests | depends: V08-01]`
  - 边界：取消自动调用、专属排除、模板及适配器。保留通用评审包，用户已有文件不删不改。
  - AC：`uv run pytest -q tests/test_install.py tests/test_review.py`。临时 HOME 新装不建 YAML，升级时提示旧配置失效，内容不变。旧选模参数报错，外部程序即使存在也不启动。
- **`V08-03` 迁移三套独立语言包** `[tier: high | route: research+single | scope: skills,language-packs,scripts,pyproject.toml,tests | depends: V08-02]`
  - 边界：按包聚合检查脚本、模板和清单。同步发现路径、静态检查范围和安装器，只清理确属本插件的旧链接。
  - AC：`uv run pytest -q tests/test_contract.py tests/test_language_packs.py tests/test_install.py`。只发现五个顶层 Skill。三种语言可分别识别，混合项目不丢包，原有项目文件与第三方同名目录不被覆盖。
- **`V08-04` 按改动加载评审清单** `[tier: medium | route: single | scope: skills/review,scripts/rail_cli.py,language-packs,tests | depends: V08-03]`
  - 边界：统一评审包，只拼入通用要求和涉及语言的风险清单。保留项目级必查范围。
  - AC：`uv run pytest -q tests/test_review.py tests/test_language_packs.py`。单语言、跨语言及公共配置变更都有对应审查范围，清单无重复，生成材料不等于语义评审通过。
- **`V08-05` 校验看板与熔断状态** `[tier: high | route: single | scope: scripts/route_check.py,scripts/circuit_breaker.py,skills/run,tests | depends: V08-04]`
  - 边界：只派发可执行卡，记录当前项目真实错误，不让旧卡因重复状态再次入选。
  - AC：`uv run pytest -q tests/test_dispatch.py tests/test_guardrails.py`。注释、非法路由、Blocked 和未完成依赖不可派发。连续同错 3 次或累计失败 8 次仅阻塞一次，跨项目不串账，通过后清零。
- **`V08-06` 防止漏审和误报通过** `[tier: high | route: research+single | scope: scripts/rail_cli.py,language-packs,skills/review,tests | depends: V08-05]`
  - 边界：默认覆盖两种受跟踪差异。明确暂存模式，列出未跟踪文件和未覆盖范围，不自动纳入未知敏感文件。
  - AC：`uv run pytest -q tests/test_review.py tests/test_language_packs.py`。Git 出错时失败，超长差异分批或标记不完整。必查项缺失不能全绿，可选项未运行有说明。
- **`V08-07` 纠正消融判断** `[tier: medium | route: single | scope: skills/prune,tests | depends: V08-06]`
  - 边界：在现有消融器中按任务比较，不开发 M5 平台。
  - AC：`uv run pytest -q tests/test_prune.py`。双零通过或缺少有效对照时调查。关键用例退化时保留原规则。隔离回放、工作区清理和安全锁仍有效。
- **`V08-08` 重设计两个示例及其业务测试** `[tier: medium | route: single | scope: examples,tests/test_e2e.py | depends: V08-07]`
  - 边界：重写 C++ 和 TypeScript 的源码、测试、构建入口与配套看板。在临时副本制造失败，仓库中的示例保持可运行。
  - AC：`uv run pytest -q tests/test_e2e.py`。验证两种示例的成功、失败和修复。用临时混合项目覆盖 Python、TypeScript 跨语言评审。
- **`V08-09` 同步工程契约、五个 Skill 与安装说明** `[tier: medium | route: research+single | scope: rules,skills,AGENTS.md,README.md,README.en.md,assets,scripts,tests,.claude-plugin,pyproject.toml,uv.lock | depends: V08-08]`
  - 边界：统一三端文档、版本和流程。明确宿主选模、显式委派、暂存区保护及旧入口迁移。
  - AC：`uv run python scripts/validate_plugin.py && uv run pytest -q tests/test_contract.py tests/test_install.py`。全局契约不超过 40 行，安全红线保留，三端安装、重复安装、升级、卸载均在隔离环境验证。
- **`V08-10` 交付 M5 评测流程文档** `[tier: medium | route: single | scope: docs,README.md,skills/prune,tests/test_contract.py | depends: V08-09]`
  - 边界：只交付文档、示例和模板。不引入真实评测服务、遥测或依赖。
  - AC：`uv run pytest -q tests/test_contract.py && test -s docs/M5-evaluation.md`。从 README 和 rail-prune 能进入文档。人工按示例核对输入、对照环境、指标、判定、报告和回滚，示例数据明确标注。
- **`V08-11` 总验收与测试覆盖核对** `[tier: high | route: single | scope: tests,scripts/gate_check.sh,.github/workflows,kanban | depends: V08-10]`
  - 边界：核对所有旧插件测试和示例均按新行为重建，检查所有迁移目录进入门禁。只报告实测结果。
  - AC：`bash scripts/gate_check.sh`。六项门禁全部通过。核实两套示例的实际构建和单测日志，未运行的必查项不得算作成功。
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
