# ai-engineering-rail 全局工程契约

> 定位：面向应用落地的轻量 AI 研发轨道（全局控制面）。平时保持极薄，具体工作流按需激活对应 `rail-*` Skill。

## 1. 原生 Plan 输出增补契约与路由判定规则
使用工具原生 `/plan` 产出方案时，除常规设计外必须补齐以下 4 项工程字段：
1. **明确边界**：显式列出本次**不做什么**，防止需求膨胀。
2. **前置验收标准（AC）**：给出可执行的验证命令与通过判据（如测试、Linter、`clang-tidy`）。
3. **固定看板卡片模板与里程碑**：拆出可直接挂入 `kanban/BOARD.md` 的原子卡片，并标注人工**里程碑检查点**：
   - ``- **`<CARD-ID>` <标题>** `[tier: high|medium|low | route: single|research+single|parallel | scope: dirA,dirB | depends: none|CARD-XX]` ``（附边界与 AC）
4. **路由与算力静态定档（3 条硬规则）**：
   - 默认一律 **`single`**（单 Agent 干净接力）；档位由本机 `~/.config/ai-engineering-rail/routing.yml`（支持 `disabled`、逗号备选链及 `<runner>:<model>` 可插拔外部执行器，环境未就绪时自动顺延原生模型）映射，按**确定性与失败级联**选档：
     - **`low`**：只读调研，或 `/plan` 已定死改法、无歧义且门禁/肉眼能直接兜住的简单卡；门禁失败 **1 次**直接升档 `medium`。
     - **`medium`**（默认）：需要设计实现或编写完整单测的常规开发；同错连败 **2 次**升档 `high`。
     - **`high`**：`/plan` 架构设计、核心/高风险模块、跨模块排障或失败升档。
   - 需跨 ≥5 文件摸清调用链或翻大段日志时，标 **`research+single`**（派 `low` 档只读子 Agent 隔离脏活）。
   - 仅当待并行卡 ≥2、前置 `depends` 均已 `Done` 且各卡 `scope` 100% 无交集/无父子包含时，才允许标 **`parallel`**；派单前须过 `scripts/route_check.py` 校验。
   - 涉及核心/高风险逻辑卡时，`/plan` 可标注采用**红绿双 Agent（独立出题 + 考卷只读）**，防止自写自测产生假绿。

## 2. 里程碑门控与错题回流原则
- **人机分工**：护栏就绪后，人在里程碑起点审完 Plan 与看板拆卡；执行期按卡干净上下文推进，仅在**里程碑验收、`Blocked` 熔断或成本超标**时叫人介入。
- **错题三层消化（先代码化、后 Prompt）**：优先沉淀为 0-Token 静态检查或单测；业务专属坑留本项目 `AGENTS.md`，跨项目共性坑回流至 `ai-engineering-rail`；定期用 `rail-prune` 做减法消融。

## 3. 安全红线（[SAFETY-LOCK] 消融测试不可删除）
- **严禁私自删改既有测试断言或注入 `skip`/`xfail`**：修改旧测试须人工明确授权。
- **死循环熔断**：同一报错连续 **3 次** 未解决，立即停机将报错与指纹写入 `kanban/BOARD.md` 的 `Blocked` 列交给人处理。
- **数据与仓库安全**：严禁删库、`git reset --hard`、强推主干或 `--no-verify` 绕过门禁。
