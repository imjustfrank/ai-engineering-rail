[English](README.en.md)

![ai-engineering-rail v0.8](assets/readme/hero-zh.svg)

# ai-engineering-rail v0.8

为 Antigravity、Claude Code 与 Codex CLI 提供五个工程 Skill。宿主选模型，Rail 在本地检查代码与任务边界。运行时 Python 脚本只依赖标准库，项目仍需相应的编译器、检查工具和测试框架。

## 深入了解 Rail

- [系统设计与流程图](docs/README.md) 解释五个 Skill 如何交接、宿主和脚本各自负责什么、失败时谁来决定停止。
- [脚本手册](scripts/README.md) 按脚本名或错误信息查调用链、读写路径、退出码和测试。
- [跟着一张卡做实验](docs/walkthrough.md) 在临时项目里复现失败、修复和评审，亲自验证工作树与暂存区的区别。

## 安装与升级

在插件仓库根目录中执行。默认安装三端，单独安装可传 `--target antigravity`、`--target claude-code` 或 `--target codex`。

```sh
bash scripts/install.sh
export PATH="$HOME/.local/bin:$PATH"
rail --help
# 卸载时执行 bash scripts/install.sh --uninstall
```

Antigravity 连接插件目录。Claude Code 连接 Skill 并更新 PreToolUse，已有设置保留备份。Codex 连接 Skill 并更新全局 AGENTS.md 的标记区块。请从同一安装路径升级或卸载。安装器会保留其他来源的文件与链接，若目标被占用则停止并报告。

**从 v0.7 升级**　重新运行安装器，刷新技能链接和契约。原有 `~/.config/ai-engineering-rail/routing.yml` 原样保留但不再生效；新装不生成配置。原有禁用档位、成本偏好和备选链不会迁移，请核对宿主设置。原有语言专项入口改用 `rail-review`。用 `rail review` 替代旧的 `--ai` 和 `--model` 调用。要独立评审时，明确指定已经安装的第三方 Skill。Rail 不探测外部应用。

## 使用

![从计划到复盘](assets/readme/workflow-zh.svg)

| 入口 | 行为 |
| --- | --- |
| rail-init | 在业务仓库运行 `rail init`，保留已有文件。自动识别失败时可用 `--lang cpp,py,ts` 的子集。 |
| rail-run | 审批原生 /plan 后，从项目 PLAN.md 与 BOARD.md 读取目标、验收条件和状态，按卡工作。 |
| rail-review | `rail review` 执行本地检查，按改动生成含风险清单的评审包。宿主核对需求、差异和覆盖范围。 |
| rail-commit | 核验实际暂存区，按授权原子提交，保留无关修改。 |
| rail-prune | [体检与消融](skills/prune/README.md)。后续评测实施见 [M5 评测流程](docs/M5-evaluation.md)。 |

```sh
# 在业务仓库根目录执行，RAIL_ROOT 指向本插件源码根目录
rail init
rail format                     # 仅检查，显式 --write 才格式化
rail check
rail review --staged            # 评审材料限暂存区，门禁检查当前工作树
python3 "$RAIL_ROOT/scripts/route_check.py" --cards TASK-01
```

不传 `--cards` 只扫描结构。实际派发须显式给出卡号。默认 single，并行需 2～3 卡且无未完成依赖、重叠路径或共享可变状态。宿主记录真实失败日志，连续同错 3 次或累计失败 8 次停机，人工处理 Blocked。具体命令见 [rail-run](skills/run/SKILL.md)。

默认评审分别收集项目内暂存与未暂存改动。未跟踪文件仅列名。二进制、未跟踪或超过 24,000 字符的差异会标记 INCOMPLETE 并返回 2。Git 读取错误或必查项失败时停止，检查工具的非零退出码可原样返回。退出 0 只说明命令完成，不能代替语义评审。若要评审待提交快照，须确认当前工作树与暂存区一致或在隔离副本复验。

## 语言包与验证

每个 [语言包](language-packs/) 提供 `runner.py`、`checklist.md` 和 `resources/`。共同配置变更加载所有已检测语言的清单。新增语言参考 [包接口](language-packs/README.md)。

- C++20 使用 CMake、CTest 和 Clang 工具。无 CMake 时可用 clang++ 或 g++ 回退编译。未执行的格式与静态分析须单列。[队列示例](examples/cpp-smoke-demo/README.md)
- Python 使用 Ruff，按项目配置运行 mypy 和 pytest。缺必需工具会阻止交付。
- TypeScript 使用 Biome、tsc 或项目 typecheck、Vitest 或 npm test。[状态机示例](examples/ts-smoke-demo/README.md)

在插件根目录准备 Python 3.12、uv、Node 24、npm 和上述 C++ 工具，执行以下命令。CI 使用同一入口。

```sh
uv sync --frozen
npm ci --prefix examples/ts-smoke-demo
bash scripts/gate_check.sh
```

测试会在临时目录演练故障。用户手工设置的 `.rail-unlock` 或 `ALLOW_TEST_MODIFY=1` 会跳过对应测试保护。正式验收还应在未解锁的干净副本中运行，不能把跳过计作通过。
