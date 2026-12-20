---
name: rail-ts-review
description: >-
  Review TypeScript/JavaScript and React/Node changes using deterministic
  Biome/ESLint, strict tsc typecheck, and Vitest checks followed by a focused TS
  risk checklist. Use whenever reviewing .ts/.tsx/.mjs files or setting up
  TypeScript quality gates.
---

# TypeScript 专项评审规范（rail-ts-review）

先由确定性工具（Biome / ESLint + 严格 `tsc` + Vitest）过滤低级语法与类型问题，再由 AI 聚焦高价值工程风险。

## 执行步骤

1. **第一道防线：确定性静态检查与测试（必跑）**：
   - 推荐优先运行 `rail check` 或 `make check`（自动串联统一 Biome 规则、严格 `tsc`、`scripts/arch_lint.mjs`、Vitest 与测试防篡改守卫）；
   - 若未安装 `rail` CLI 且项目存在 `scripts/gate_check.sh`，可直接运行；否则依次执行 `biome lint .` & `biome format .` → `tsc --noEmit` → `vitest run`（或 `npm test`）；未安装项须在报告顶部如实注明。
2. **第二道防线：TypeScript / React / Node 高危风险审查**：
   - **类型安全边界**：是否滥用 `as any`、`@ts-ignore` 或非空断言 `!` 绕过严格类型检查；外部不可信输入（HTTP/RPC/配置文件/LLM 输出）是否缺少运行期 Schema 校验；
   - **异步与资源生命周期**：`Promise` 是否遗漏 `await` 或吞掉异常、事件监听/定时器/子进程/文件流是否在卸载或退出时成对清理；
   - **模块边界与单例隔离**：是否跨模块/跨插件私自相对路径 `import`、前端外部模块是否可能触发 React 多实例冲突；
   - **测试真实性**：是否新增 `.skip`/`.only` 或删弱既有 `expect()` 断言，新逻辑是否覆盖空值与异常边界。
3. **输出分级报告**：先列工具客观结果，再按 **P0 / P1 / P2** 输出带文件路径与行号的事实型结论。
