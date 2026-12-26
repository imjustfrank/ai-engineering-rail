---
name: rail-review
description: Review C++, Python, TypeScript and mixed repository changes against acceptance criteria. Use for working tree or staged review before delivery.
---

# 统一评审

1. 明确验收标准和范围。运行 `rail review`，仅评暂存区时用 `rail review --staged`。两种模式都对当前工作树跑门禁，暂存区与工作树不一致时单独验证待提交快照。
2. 先读实际执行结果。退出 1 处理失败，退出 2 检查未跟踪清单、二进制或截断范围。按文件补审并注明未覆盖项，禁止把材料生成成功当作评审通过。
3. 结合包内通用要求和语言清单逐条核对需求。必要时读取上下游源码，检查数据边界、权限、失败路径、测试真实性与回滚。仅在用户指定时交给独立 Skill。
4. 逐项给出严重度、文件行号、触发条件、影响和复现证据。P0 阻止交付，P1 建议本轮修复，P2 可延后。完整覆盖且无问题才给出 PASS。
