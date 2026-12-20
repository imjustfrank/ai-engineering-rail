---
name: rail-review
description: >-
  Perform fact-based, deterministic-first code review using the 2-stage `rail
  review` CLI (0-Token `rail check` gate first, then lean zero-history diff +
  language checklist review) to save tokens and eliminate subjective guesswork.
---

# 通用代码评审流程（rail-review）

采用两段式漏斗：先由 `rail check` 0-Token 过滤格式、类型、静态分析与单测问题，全绿后再用纯净最小上下文做高价值语义评审。

## 执行步骤

1. **优先运行两段式 `rail review`（或 `make review`）**：
   - 默认 `--ai auto` 会先跑 `rail check`（不过则 0-Token 直接阻断），通过后优先选用探活就绪的可插拔外部执行器（如 `--ai gemini-app`，可配 `--model`），否则依次回退至 `claude` / `codex` 无历史单次评审，或输出 `bundle`；
   - 在 Antigravity IDE 或需要查看审查包时：执行 `rail review --ai bundle`，0-Token 一步完成门禁并生成精简的 `git diff` + 对应语言风险清单包，由独立只读 Sub-Agent 单轮判卷（严禁带着几万 Token 的主对话历史反复跑命令）。
2. **聚焦 5 项高价值语义风险**（配合 `rail-cpp-review` / `rail-py-review` / `rail-ts-review` 专项清单）：
   - **正确性与边界**：空输入、零值、越界、并发竞态、幂等与异常回滚；
   - **数据与安全**：注入风险、越权、静默丢数据；
   - **测试真实性**：确认未删弱既有断言或加 `skip`，新逻辑覆盖边界；
   - **架构边界**：是否跨层直调底层依赖或引入重依赖；
   - **可维护性**：是否遗留死代码、文档与代码口径漂移。
3. **按严重度输出事实型结论**：分 **P0（必须修复）** / **P1（建议本轮修复）** / **P2（可延后）**，每条附带精确 `file:line`。
