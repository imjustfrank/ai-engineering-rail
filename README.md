# ai-engineering-rail

面向应用落地的轻量、跨项目全局 AI 研发工程插件包——**一份源码原生兼容 Antigravity、Claude Code 与 Codex CLI**，纯 Python 3.12 标准库，零第三方运行时依赖。

**核心理念**：将**全局控制面**（原生 Plan 增补契约、原子提交、通用/C++ 评审 SOP、里程碑接力与算力路由、Prompt 体检与消融瘦身、0-Token 安全护栏）从具体业务仓库解耦出来，按需渐进式加载；让每个业务仓库只保留极薄的“项目专属插座”（≤30 行 `AGENTS.md` + `kanban/BOARD.md` + 本地门禁脚本）。

## 一、目录结构

```text
ai-engineering-rail/
├── plugin.json                  # Antigravity 原生插件清单
├── .claude-plugin/plugin.json   # Claude Code 插件清单
├── hooks.json                   # 全局 0-Token PreToolUse 安全护栏
├── rules/
│   └── AGENTS.md                # 极薄全局契约（原生 Plan 增补 + 安全红线，≤35 行）
├── skills/                      # 三端共用的 6 大按需工程技能
│   ├── init/SKILL.md            # rail-init: 新业务项目 10 秒插座注入
│   ├── commit/SKILL.md          # rail-commit: 原子性 git-commit 与门禁规范
│   ├── review/SKILL.md          # rail-review: 确定性优先的通用代码评审
│   ├── cpp-review/              # rail-cpp-review: clang-format / clang-tidy + C++ 风险清单
│   │   ├── SKILL.md
│   │   └── resources/(.clang-format, .clang-tidy)
│   ├── run/SKILL.md             # rail-run: 里程碑按卡接力、按需算力路由与熔断止损
│   └── prune/                   # rail-prune: 错题代码化、Prompt 静态体检与消融瘦身
│       ├── SKILL.md
│       └── scripts/
│           ├── prompt_audit.py  # 0-Token Prompt 静态体检器（只测不改）
│           └── ablation_eval.py # 隔离 git-worktree A/B 消融评测运行器
├── scripts/                     # 跨技能全局护栏、校验与三端安装脚本
│   ├── pre_tool_guard.py        # 事前硬拦截（兼容 Antigravity & Claude Code）
│   ├── guard_tests.py           # 事后 git diff 防篡改测试检查
│   ├── circuit_breaker.py       # 同错 3 次熔断 + 自动写入 BOARD.md Blocked 列
│   ├── validate_plugin.py       # 0-Token 插件结构与 hooks.json 端到端校验器
│   ├── gate_check.sh            # 6 道确定性门禁一键验收
│   └── install.sh               # 三端幂等安装/卸载器（antigravity/claude-code/codex/all）
└── tests/                       # 插件结构、三端安装、护栏与消融工具全量单测
```

## 二、三端一键安装与卸载

```bash
git clone git@github.com:imjustfrank/ai-engineering-rail.git
cd ai-engineering-rail

# 一键安装到 Antigravity + Claude Code + Codex（或按需指定单个目标）
bash scripts/install.sh --target all
bash scripts/install.sh --target antigravity
bash scripts/install.sh --target claude-code
bash scripts/install.sh --target codex

# 安全卸载（自动还原，不伤既有配置）
bash scripts/install.sh --target all --uninstall
```

## 三、Prompt 体检与消融工具速查

```bash
# 1. 对任意业务仓库跑 0-Token 静态体检（只读，不修改文件）
python3 skills/prune/scripts/prompt_audit.py /path/to/your-repo

# 2. 在隔离 git worktree 中跑 A/B 规则消融评测
python3 skills/prune/scripts/ablation_eval.py \
  --repo /path/to/your-repo \
  --tasks /path/to/tasks.json \
  --prompt-file AGENTS.md \
  --remove-text "<待消融规则片段>" \
  --runner-cmd "claude -p {prompt}"
```

## 四、开发与全量门禁验收

```bash
uv sync
bash scripts/gate_check.sh
```
