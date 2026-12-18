---
name: rail-review
description: >-
  Perform fact-based, deterministic-first code review on a git diff, PR, or
  milestone deliverable. Use when the user asks to review code, audit changes,
  or perform a milestone quality check before merging.
---

# 通用代码评审流程（rail-review）

用确定性工具先过滤低级错误，再聚焦人工高价值风险，拒绝空泛点评。

## 执行步骤

1. **先跑确定性工具（0 幻觉事实底座）**：
   - 优先执行项目门禁（如 `bash scripts/gate_check.sh` 或对应 linter/typecheck/test）；
   - 机器能抓的格式、类型、导入问题直接以工具输出为准，绝不用大模型肉眼瞎猜。
2. **精读变更切片**：运行 `git diff`（或 `git diff main...HEAD`），只针对真实改动范围审查 5 项高价值风险：
   - **正确性与边界**：空输入、零值、越界、并发竞态、幂等去重与异常回滚；
   - **数据与安全**：注入风险、越权、静默丢数据（如错误回退默认值却无告警）；
   - **测试真实性**：确认没有删弱既有断言或加 `skip`，且新逻辑有对应边界单测；
   - **架构边界**：是否跨层直调底层依赖或引入不必要的重依赖；
   - **可维护性**：是否遗留死代码、文档与代码口径漂移。
3. **按严重度输出事实型结论**：
   - **P0（必须修复）**：必然导致错误、静默失效、安全漏洞或数据丢失；
   - **P1（建议本轮修复）**：边界隐患、测试盲区、性能退化或明显口径不一致；
   - **P2（可延后）**：命名、结构微调等非阻塞改进。
   - 每条结论必须附带具体文件路径与行号。
