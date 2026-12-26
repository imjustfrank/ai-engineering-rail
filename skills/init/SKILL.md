---
name: rail-init
description: Initialize Rail in a business repository or adapt its existing project checks. Use when onboarding a C++, Python, TypeScript or mixed project.
---

# 项目接入

1. 查看项目入口、既有构建命令、Git 状态和本地规则。确认所在目录是目标项目根目录。
2. 执行 `rail init`。自动识别失败时用 `--lang cpp,py,ts` 的适用子集。保留已有规则、Makefile 和业务配置，按需补充真实项目路径与验收命令。
3. 运行 `rail check` 和 `git status --short`。报告生成项、保留项、缺失工具和实际执行结果。已有 Makefile 未接入时直接使用 CLI。
