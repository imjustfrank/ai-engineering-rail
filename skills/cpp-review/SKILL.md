---
name: rail-cpp-review
description: >-
  Review C++ code changes using deterministic clang-format and clang-tidy checks
  followed by a focused C++ safety checklist (RAII, lifetime, concurrency, UB).
  Use whenever reviewing C/C++ files (.h, .hpp, .cc, .cpp) or setting up C++
  formatting and static analysis standards.
---

# C++ 专项评审规范（rail-cpp-review）

先由 `clang-format` / `clang-tidy` 给出确定性检查结果，再由 AI 深度审查工具抓不到的底层风险。

## 执行步骤

1. **检查项目级配置文件**：
   - 优先使用目标仓库根目录的 `.clang-format` 与 `.clang-tidy`（项目配置优先于全局）；
   - 若项目尚未配置，提示用户可参考默认模板：[默认 .clang-format](./resources/.clang-format) 与 [默认 .clang-tidy](./resources/.clang-tidy)。
2. **第一道防线：确定性格式与静态分析（必跑）**：
   - 推荐优先运行 `rail check` 或 `make check` 一键执行确定性门禁（`clang-format` + 构建 + 增量 `clang-tidy` + 单测 + 测试防篡改 + 可选架构检查）；
   - 如需手工分步复核，可提取本次变更的 C/C++ 文件列表（`git diff --name-only -- '*.h' '*.hpp' '*.cc' '*.cpp'`）：
     - **格式检查**：若本机已安装 `clang-format`，执行 `clang-format --dry-run -Werror <files>`；
     - **静态分析**：若本机已安装 `clang-tidy` 且存在 `compile_commands.json`（常见于 `build/`），执行 `clang-tidy -p build <files>`；若缺少编译数据库或工具未安装，必须在评审报告顶部如实注明“未运行项”。
3. **第二道防线：C++ 高危风险专项审查**：
   - **内存与生命周期**：裸指针所有权是否清晰、是否应改为 `std::unique_ptr` / RAII、异步回调/Lambda 捕获 `[&]` 是否存在悬垂引用或 `use-after-free`；
   - **并发与锁序**：共享可变状态是否全部受锁/原子保护、是否存在跨锁嵌套导致死锁、条件变量是否防虚假唤醒；
   - **未定义行为（UB）与数值边界**：有符号整数溢出、数组/迭代器失效、未初始化成员、隐式窄化转换；
   - **接口与编译卫生**：头文件是否最小包含（防编译膨胀）、析构/移动语义是否符合 Rule of Zero/Five、是否遗漏 `const` / `noexcept` / `override`。
4. **输出分级报告**：先列 `clang-format` / `clang-tidy` 客观结果，再按 P0 / P1 / P2 列出带文件行号的深度问题。
