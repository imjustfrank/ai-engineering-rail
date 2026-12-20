---
name: rail-py-review
description: >-
  Review Python code changes using deterministic ruff, mypy, and pytest checks
  followed by a focused Python risk checklist (mutable defaults, bare except,
  resource leaks, input validation, and test tampering). Use whenever reviewing
  Python files (.py) or setting up Python quality gates.
---

# Python 专项评审规范（rail-py-review）

先由确定性工具（`ruff` + `mypy` + `pytest` + 测试防篡改）过滤低级语法、格式与类型问题，再由 AI 聚焦 Python 高危工程风险。

## 执行步骤

1. **第一道防线：确定性静态检查与测试（必跑）**：
   - 优先执行 `rail check`（或 `make check`）；
   - 规则优先级：项目已配置 `[tool.ruff]` 或本地非软链 `ruff.toml`/`.ruff.toml` 时优先使用项目配置，否则回退插件默认模板 [默认 ruff.toml](./resources/ruff.toml)；
   - 若工具未安装或跳过了某项检查，必须在评审报告顶部如实注明“未运行项”。
2. **第二道防线：Python 高危风险专项审查**：
   - **可变默认参数**：函数签名是否使用 `[]`、`{}`、`set()` 等可变对象作为默认参数导致跨调用状态污染；
   - **异常吞没与裸 `except:`**：是否存在裸 `except:` 或过宽的 `except Exception: pass` 静默吞掉关键异常、掩盖真实根因；
   - **资源上下文管理**：文件、网络连接、数据库连接、锁等资源是否均通过 `with` / `contextlib` 上下文管理器成对释放，防止句柄泄漏；
   - **外部输入校验边界**：CLI 参数、HTTP/RPC 载荷、配置文件、环境变量及反序列化数据是否缺少类型与取值边界校验；
   - **测试真实性与防篡改**：是否未经人工授权删除既有 `assert` 断言，或新增 `pytest.mark.skip` / `pytest.mark.xfail` / `pytest.skip` 绕过失败用例。
3. **输出分级报告**：先列 `rail check` / `make check` 客观结果，再按 **P0 / P1 / P2** 输出带文件路径与行号的事实型结论。
