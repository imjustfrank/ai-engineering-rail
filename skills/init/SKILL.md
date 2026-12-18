---
name: rail-init
description: >-
  Initialize a lightweight, deterministic engineering socket inside any business
  repository (Python, C++, Go, TypeScript). Use when bootstrapping a new project
  or onboarding an existing repo to ai-engineering-rail with minimal AGENTS.md,
  kanban/BOARD.md, and a language-matched gate_check.sh.
---

# 业务项目极简插座初始化（rail-init）

为业务仓库注入最薄的“数据面插座”，不把跨项目路由或冗长规范塞进业务代码。

## 执行步骤

1. **识别项目技术栈**：只读检查仓库根目录构建文件（`pyproject.toml`、`CMakeLists.txt`、`go.mod`、`package.json`），判断语言与现有 linter/测试命令。
2. **生成或精简根 `AGENTS.md`（严控 ≤ 30 行）**：
   - 仅写三块：项目一句话定位、目录功能路由表（严禁盲扫全库）、验收命令与 `[SAFETY-LOCK]` 安全红线。
   - 严禁把语言常识、模型路由或过长教程写进根 `AGENTS.md`。
3. **初始化 `kanban/BOARD.md` 与 `.gitignore`**：
   - 看板包含 `Todo`、`In Progress`（附卡片最小契约模板：目标边界 / 涉及文件 / 验收命令 / 建议档位）、`Blocked`、`Done` 四列；
   - 在业务仓库 `.gitignore` 中补充 `.rail-unlock` 与 `.agents/.circuit_breaker.json`（方便用户项目初期按需 `touch .rail-unlock` 放开本目录自由修改且绝不误提交）。
4. **接入本地确定性门禁 `scripts/gate_check.sh`**：
   - **Python**：串联 `ruff check` → `ruff format --check` → `mypy` → `pytest`。
   - **C++**：串联 `clang-format --dry-run -Werror` → `cmake --build` → `clang-tidy` → `ctest`。
   - **Go / TS**：对应串联 `go vet` / `golangci-lint` / `go test` 或 `tsc --noEmit` / `eslint` / `vitest`。
   - 仅当仓库已存在对应配置时才启用，绝不强行引入未安装的依赖。
5. **验证落地**：运行一次新建的 `bash scripts/gate_check.sh`，确认退出码为 `0` 后汇报新增文件清单。
