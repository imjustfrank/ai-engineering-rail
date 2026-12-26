# ai-engineering-rail v0.8 实施方案

v0.8 聚焦架构精简和可靠性修复。宿主选择模型，Rail 提供五个核心 Skill、可独立扩展的语言包和可验证的工程检查。

# v0.8 范围与验收目标

- **M1　移除模型路由**。验证新装无需配置，旧文件不变，外部执行器只能通过独立 Skill 按需调用。

- **M2　统一评审入口**。三端只暴露五个核心 Skill，C++、Python、TypeScript 三套语言包可发现、可执行，混合改动按需加载清单。

- **M3　修复可靠性问题**。覆盖混合变更、未执行检查、看板注释和阻塞卡、重复失败熔断，以及消融两组全部失败的判定。

- **M4　统一交付**。重写全部插件测试，重新设计两个示例项目及业务测试。更新全局契约、Skill、安装器、使用文档和 M5 流程文档。验证三端安装、升级与卸载。运行 `bash scripts/gate_check.sh`，六项通过且退出码为 0。

# 暂不纳入 v0.8

M5 只交付流程文档。暂不开发新的评测工具、数据采集或仪表盘，不跑正式对照评测。现有消融判据的正确性修复仍在 M3 内。

# 设计约束

- 画出三端共用的工作流，区分 Skill 指引、脚本检查和人工决策。

- 宿主自主选择模型。`rail-run` 描述执行策略，脚本继续校验任务状态、依赖、范围冲突、并发上限和熔断。

- **一次性移除旧模型路由**。取消 `routing.yml` 模板、专用解析器、厂商映射、模型备选链和内置外部执行器，不设兼容期。新安装不生成配置，升级提示原文件已失效，原样保留用户文件。旧的禁用档位和成本偏好不会自动转为宿主限制。

- 外部执行器由用户按需指定。没有安装 Gemini.app 的用户也能完成初始化、执行、检查和评审。

- 采用 **5 个核心 Skill + N 个独立语言包**。保留 `rail-init`、`rail-run`、`rail-review`、`rail-commit`、`rail-prune` 五个用户入口，新增语言无需注册新 Skill。

- 对照公开 Skill，说明哪些机制值得借鉴、如何验证。

# 外部执行器由独立 Skill 处理

**默认路径**　宿主执行卡片并完成语义评审。Rail 负责提供差异、检查清单和门禁结果。生成材料本身不能算评审通过。

**显式委派**　用户说“这张卡交给 Gemini.app”时，宿主把目标、范围、约束和验收命令交给独立的 `gemini-app` Skill。只读评审也可以交付上述评审包。执行器检查环境并返回结果，宿主验证代码差异和门禁后再更新看板。选择只对本次任务生效。

**隔离边界**　Rail 核心不保留厂商专属适配器、探活、目录排除和 `rail review --ai gemini-app` 快捷命令。调用能力由用户按需安装的独立 Skill 提供。

**迁移影响**　旧版 `rail review` 的 `auto` 会自动选用外部执行器，`rail init` 会写入外部工具排除项。建议已移除的模型参数明确报错，并指向宿主与独立 Skill 的调用方式。

**建议验收**　在隔离的用户目录中验证全新安装、升级、重复安装和卸载。确认不生成路由配置、已有文件字节不变、损坏的旧配置也不影响校验。确认外部工具已安装时仍不会自动调用，未完成依赖和冲突任务仍会被拦截。

# 五个核心 Skill 与独立语言包

## 先避免漏审

混合变更模拟中，已暂存的 `a.py` 让默认评审遗漏未暂存的 `b.ts`。模拟 Git 返回 128 时，`_collect_git_diff` 返回空字符串。建议默认覆盖已暂存和未暂存的受跟踪改动，单列未跟踪文件，明确 `--staged` 的范围。读取失败要报错，截断或缺少必要检查时不得给出完整通过结论。

## 统一评审流程，按需加载风险清单

**统一入口**　`rail-review` 负责评审流程和结论。C++、Python、TypeScript 各自保留检查脚本、模板和专项清单。按改动加载相关清单，项目级门禁仍按项目要求执行。

例如，一个 Python 与 TypeScript 混合项目只修改了 Python 代码时，评审只读通用和 Python 清单。若同时修改 TypeScript，追加 TypeScript 清单，仍只出一份报告。

**升级建议**　三个旧语言 Skill 迁往独立语言包。安装器仅清理经确认指向本插件的旧软链接，保留同名用户目录和第三方链接。升级说明列出旧入口对应的统一评审命令。

三语言模拟中，一行差异生成了 6,773 字节的评审包，其中包含三份完整 Skill。建议评审包只包含验收标准、已覆盖和遗漏的文件、检查结果、通用与相关语言风险、差异。参考 [OpenAI 的按需加载设计](https://github.com/openai/skills/blob/main/skills/.system/skill-creator/SKILL.md#L107-L138) 和 [Superpowers 的评审交接](https://github.com/obra/superpowers/blob/main/skills/requesting-code-review/SKILL.md)。

## 其余四个入口

- `rail-init` 保留项目判断、既有文件保护、初始化后的验证。脚本负责生成文件和说明哪些文件保持原样。

- `rail-run` 只编排选卡、执行、验证、熔断和交付。失败必须携带真实日志，Blocked 卡不可重派。高风险红绿流程按需读取。参考 [Superpowers 的完成验证](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md)。

- `rail-commit` 以实际暂存内容为准，确保未意外包含用户其他工作。参考 [GitHub 的 git-commit](https://github.com/github/awesome-copilot/blob/main/skills/git-commit/SKILL.md)。

- `rail-prune` 对同一组真实任务逐项比较。两组均为零通过、证据不足时需调查，关键样例回退时保留原规则。评测思路参考 [Anthropic 的评测流程](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md)。

# 新测试的验收依据

用户已授权删除并重写 `tests/` 下原有 6 个文件中的 29 个测试函数，以及两个示例项目中的 6 个业务测试文件。按新行为组织用例，不以测试数量作为验收指标。先列出仍有效的行为，再按模块用新套件替换原测试，防止丢失关键安全覆盖。

- 覆盖全新安装、升级、重复安装、卸载及用户文件保护。验证旧配置文件存在、缺失、损坏时，宿主选模均不受影响。

- 覆盖五个入口、三种语言包、混合语言评审和范围完整性。检查真实失败、未运行和截断均不会误报通过。

- 覆盖危险操作拦截、测试防篡改、依赖与并发冲突、阻塞后不可重派、连续同错 3 次和累计失败 8 次熔断。禁止用跳过标记或关闭护栏代替验证。

- 覆盖消融的安全锁、隔离工作区、历史任务回放和零通过判定。

## 两个可复现的示例项目

重新设计两个项目的业务代码、构建方式、测试、看板、说明与复现步骤。建议沿用现有目录，降低迁移成本。以下业务主题为建议，可在保持验收目标的前提下调整。

- **C++**　使用有容量限制的任务队列，覆盖空队列、满队列和先进先出。临时引入边界错误，确认构建成功、CTest 失败并被门禁拦截，修复后通过。

- **TypeScript**　使用任务状态流转，覆盖合法路径、非法输入和阻塞后重派。分别制造类型错误和运行时错误，验证类型检查和 Vitest 各自能拦截。

- **跨语言**　用临时 Python 与 TypeScript 混合项目验证已暂存和未暂存修改都会进入默认评审，`--staged` 只覆盖暂存范围。单独变更一种语言时只加载相关专项清单。

所有故障样例仅注入临时副本，仓库中的示例保持可运行。验收记录应包含实际命令、退出码、失败原因和修复后结果。

# M5 评测流程文档（M4 交付）

建议路径为 `docs/M5-evaluation.md`，从 README 与 `rail-prune` 链接。目标是后续实施者能根据文档准备一次可复现的比较，并清楚区分现有工具与待开发能力。

1. 说明评测目标和适用时机。为每个 Skill 准备应触发、不应触发、易混淆请求与真实任务。示例应区分“提交本次改动”和“解释上次提交”。

2. 定义样例字段、预期行为和验证命令。对照现有 `ablation_eval.py` 的任务 ID、提示、基准提交、测试文件与重复次数，单列将来要新增的触发预期和关键安全条件。

3. 描述如何固定宿主、模型、输入、初始提交和运行次数，在隔离工作区分别运行基线和候选版本。记录原始结果、错误、耗时、Token 来源及缺失数据。

4. 定义误触发、漏触发、完成率、首次通过率、安全违规、耗时和 Token 的统计口径。先检查逐例回退，再汇总。缺测不记零，两组全失败不得建议删除规则。

5. 提供示例输入、报告模板、失败复查与回滚流程。用一个标为示意的案例走通保留、采纳或继续调查的决策，避免将示例当成实测数据。

# 实施卡片

审批后将当前方案写入 `kanban/PLAN.md` 并同步 `kanban/BOARD.md`。以下命令均在仓库根目录执行，测试路径为计划中的目标路径。所有卡按依赖串行，`tier` 只标注任务难度与风险，不绑定模型。

每张卡同步交付对应的新测试，按新行为替换旧用例。先复现缺陷，再验证修复。使用项目授权的测试重写流程，保留安全检查与反例。不改用户主目录，不调用外部模型，不发布版本。

# M1　清除旧路由

- **`V08-01` 从任务校验中移除模型策略** `[tier: high | route: single | scope: scripts/route_check.py,tests | depends: none]`
  - 边界：保留看板校验，移除选模、配额链和切换策略。禁止依赖宿主 YAML。
  - AC：`uv run pytest -q tests/test_dispatch.py`。无配置与损坏的旧配置给出相同结果。依赖、并发上限和父子目录冲突仍可拦截。

- **`V08-02` 移除内置执行器与安装器配置生成** `[tier: high | route: research+single | scope: scripts,config,skills/run,skills/review,tests | depends: V08-01]`
  - 边界：取消自动调用、专属排除、模板及适配器。保留通用评审包，用户已有文件不删不改。
  - AC：`uv run pytest -q tests/test_install.py tests/test_review.py`。临时 HOME 新装不建 YAML，升级时提示旧配置失效，内容不变。旧选模参数报错，外部程序即使存在也不启动。

**人工检查点**　核对升级提示、被移除的参数清单和旧文件原样保留的证据。

# M2　统一入口并拆出语言包

- **`V08-03` 迁移三套独立语言包** `[tier: high | route: research+single | scope: skills,language-packs,scripts,pyproject.toml,tests | depends: V08-02]`
  - 边界：按包聚合检查脚本、模板和清单。同步发现路径、静态检查范围和安装器，只清理确属本插件的旧链接。
  - AC：`uv run pytest -q tests/test_contract.py tests/test_language_packs.py tests/test_install.py`。只发现五个顶层 Skill。三种语言可分别识别，混合项目不丢包，原有项目文件与第三方同名目录不被覆盖。

- **`V08-04` 按改动加载评审清单** `[tier: medium | route: single | scope: skills/review,scripts/rail_cli.py,language-packs,tests | depends: V08-03]`
  - 边界：统一评审包，只拼入通用要求和涉及语言的风险清单。保留项目级必查范围。
  - AC：`uv run pytest -q tests/test_review.py tests/test_language_packs.py`。单语言、跨语言及公共配置变更都有对应审查范围，清单无重复，生成材料不等于语义评审通过。

**人工检查点**　对照单语言与混合变更的评审包，确认五个用户入口和三个独立语言包。

# M3　修复可靠性问题

- **`V08-05` 校验看板与熔断状态** `[tier: high | route: single | scope: scripts/route_check.py,scripts/circuit_breaker.py,skills/run,tests | depends: V08-04]`
  - 边界：只派发可执行卡，记录当前项目真实错误，不让旧卡因重复状态再次入选。
  - AC：`uv run pytest -q tests/test_dispatch.py tests/test_guardrails.py`。注释、非法路由、Blocked 和未完成依赖不可派发。连续同错 3 次或累计失败 8 次仅阻塞一次，跨项目不串账，通过后清零。

- **`V08-06` 防止漏审和误报通过** `[tier: high | route: research+single | scope: scripts/rail_cli.py,language-packs,skills/review,tests | depends: V08-05]`
  - 边界：默认覆盖两种受跟踪差异。明确暂存模式，列出未跟踪文件和未覆盖范围，不自动纳入未知敏感文件。
  - AC：`uv run pytest -q tests/test_review.py tests/test_language_packs.py`。Git 出错时失败，超长差异分批或标记不完整。必查项缺失不能全绿，可选项未运行有说明。

- **`V08-07` 纠正消融判断** `[tier: medium | route: single | scope: skills/prune,tests | depends: V08-06]`
  - 边界：在现有消融器中按任务比较，不开发 M5 平台。
  - AC：`uv run pytest -q tests/test_prune.py`。双零通过或缺少有效对照时调查。关键用例退化时保留原规则。隔离回放、工作区清理和安全锁仍有效。

**人工检查点**　查看门禁缺失、阻塞卡重派、混合差异和零通过对照的回归证据。

# M4　示例、测试和交付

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

**人工检查点**　准备好示例所需编译器、CMake、Node 与项目依赖后，在仓库根目录分别运行 `bash bin/rail --cwd examples/cpp-smoke-demo check` 和 `bash bin/rail --cwd examples/ts-smoke-demo check`。核实两者退出码为 0，构建、类型或静态检查和真实业务用例按各自要求执行。最终核对测试替换清单、安装报告和 M5 文档。
