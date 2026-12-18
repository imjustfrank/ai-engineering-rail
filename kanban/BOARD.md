# ai-engineering-rail 任务看板

> 熔断红线：同一报错连续失败 **3 次** 或单卡超过 **8 轮**，立即停机将卡片移入 `Blocked` 并记录报错指纹交给人处理。

## Todo
- *(v0.1 初版已全部完成；v0.2 规划：自动 Worktree 消融运行器与 `token-ledger` 里程碑成本联动)*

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
