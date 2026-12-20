---
name: rail-init
description: >-
  Initialize a lightweight, deterministic engineering socket inside any business
  repository (C++, Python, TypeScript) using the global `rail init` CLI to
  create minimal AGENTS.md, kanban/BOARD.md, a thin unified Makefile, and silent
  IDE rule links via .git/info/exclude.
---

# 业务项目极简插座初始化（rail-init）

为业务仓库注入最薄的“数据面插座”，规则文件与门禁执行器统一由全局 `rail` 插件托管，绝不在业务库复制臃肿脚本或规则副本。

## 执行步骤

1. **一键执行全局 `rail init`**：
   - 在目标业务仓库根目录运行 `rail init`（自动按特征文件识别 C++ / Python / TS，也可显式传 `--lang cpp|py|ts`）；
   - 该命令自动完成 4 件事：① 生成 ≤25 行 `AGENTS.md`；② 生成 `kanban/BOARD.md`；③ 生成全组统一 5 目标的极薄 `Makefile`（`build`/`test`/`format`/`check`/`review`）；④ 本机静默挂载 IDE 规则软链并写入 `.git/info/exclude`（零 Git 污染、不改 `.gitignore`）。
2. **微调项目专属路由表（严控 ≤ 30 行）**：
   - 仅将 `AGENTS.md` 中的一句话定位与目录路由表替换为当前项目的真实路径，严禁把语言常识、模型路由或格式细节写进 `AGENTS.md`。
3. **验证落地**：
   - 执行 `make check`（或 `rail check`），确认 0-Token 确定性门禁通过（退出码 `0`）且 `git status` 无多余规则软链噪音后汇报结果。
