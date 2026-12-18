# ai-engineering-rail

面向应用落地的轻量、跨项目全局 AI 研发工程插件包（Antigravity 原生 Plugin，护栏脚本同步兼容 Claude Code）。

**核心理念**：将**全局控制面**（原生 Plan 增补契约、原子提交、通用/C++ 评审 SOP、里程碑接力与算力路由、Prompt 消融瘦身、0-Token 安全护栏）从具体业务仓库解耦出来，按需渐进式加载；让每个业务仓库只保留极薄的“项目专属插座”（≤30 行 `AGENTS.md` + `kanban/BOARD.md` + 本地门禁脚本）。

## 一、目录结构

```text
ai-engineering-rail/
├── plugin.json                  # Antigravity 原生插件清单
├── hooks.json                   # 全局 0-Token PreToolUse 安全护栏
├── rules/
│   └── AGENTS.md                # 极薄全局契约（原生 Plan 增补 + 安全红线，≤35 行）
├── skills/                      # 按需渐进式加载的 6 大工程技能
│   ├── init/SKILL.md            # rail-init: 新业务项目 10 秒插座注入
│   ├── commit/SKILL.md          # rail-commit: 原子性 git-commit 与门禁规范
│   ├── review/SKILL.md          # rail-review: 确定性优先的通用代码评审
│   ├── cpp-review/              # rail-cpp-review: clang-format / clang-tidy + C++ 风险清单
│   │   ├── SKILL.md
│   │   └── resources/(.clang-format, .clang-tidy)
│   ├── run/SKILL.md             # rail-run: 里程碑按卡接力、按需算力路由与熔断止损
│   └── prune/SKILL.md           # rail-prune: 错题代码化、分层回流与 Prompt 瘦身
├── scripts/                     # 纯 Python 标准库（零第三方运行时依赖）
│   ├── pre_tool_guard.py        # 事前硬拦截（高危命令 / 删改测试 / 护栏自改 ask）
│   ├── guard_tests.py           # 事后 git diff 防篡改测试检查
│   ├── circuit_breaker.py       # 同错 3 次熔断 + 自动写入 BOARD.md Blocked 列
│   ├── validate_plugin.py       # 0-Token 插件结构与 hooks.json 端到端校验器
│   ├── gate_check.sh            # 6 道确定性门禁一键验收
│   └── install.sh               # 幂等软链安装/卸载到 ~/.gemini/config/plugins/
└── tests/                       # 插件结构端到端自测与护栏边界单测
```

## 二、快速安装与使用

```bash
git clone git@github.com:imjustfrank/ai-engineering-rail.git
cd ai-engineering-rail

# 1. 幂等软链安装为本地全局插件（不会覆盖非软链目录）
bash scripts/install.sh

# 如需卸载软链
bash scripts/install.sh --uninstall
```

安装后在 Antigravity 的 **Customizations / Plugins** 页面启用 `ai-engineering-rail` 即可在所有业务项目中生效。

## 三、开发与全量门禁验收

```bash
uv sync
bash scripts/gate_check.sh
```
