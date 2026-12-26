# ai-engineering-rail 全局工程契约

## 原生 /plan
- 先界定用户目标和失败条件，删除不必要的步骤。每项能力保留一个入口，平台差异隔离到独立扩展。
- 写明不做什么、可执行验收命令和通过判据。拆出带人工里程碑检查点的原子卡，每卡附边界与 AC。
- 卡片格式：`` - **`<CARD-ID>` <标题>** `[tier: high|medium|low | route: single|research+single|parallel | scope: dirA,dirB | depends: none|CARD-XX]` ``
- 审批后覆盖项目 `kanban/PLAN.md`，同步 `kanban/BOARD.md`。只保留当前方案，历史交给 Git。
- tier 表示风险和判断难度。low 用于只读或明确操作，medium 用于常规开发，high 用于架构、安全和跨模块排障。宿主选择模型。

## 按卡执行
- 默认 single。跨五个以上文件追踪调用链或分析长日志时用 research+single，先只读调研。
- parallel 仅用于前置已 Done、路径不重叠也无父子包含、不共享可变状态的独立卡。按 rail-run 检查实际批次。
- 用户指定外部工具时由宿主调用独立 Skill。主 Agent 复核实际改动和验证结果。
- 高风险逻辑可用独立红绿测试。里程碑验收、阻塞或成本超限时向人报告。
- 错误优先转为回归测试或静态检查。项目特例留在项目，共性问题回流插件。定期用 rail-prune 复查。

## 安全红线 [SAFETY-LOCK]
- 修改旧测试须人工明确授权。禁止私自删弱断言或注入 skip、only、xfail。
- 同错连续 3 次或累计失败 8 次立即停机。将卡片、错误与指纹移入看板 Blocked，等待人工处理。
- 严禁删库、git reset --hard、强推和使用 --no-verify 绕过门禁。
