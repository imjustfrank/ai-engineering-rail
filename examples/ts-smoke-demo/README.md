# rail-smoke-demo —— `ai-engineering-rail` 全链路实战教学靶场

本仓库是一个极简的 TypeScript + Vitest 教学靶场，用于 **5 分钟跑通并验证** `ai-engineering-rail` 的完整 AI 工程化自动化流程（人只管 `/plan`、看板与异常处理，执行、路由、门禁与提交由 AI 自动收敛）。

## 整体流程原理

```text
1. 全局安装控制面 (install.sh)
   └── 自动注入全局 rules/AGENTS.md + 7 个按需技能 + PreToolUse 事前安全保安 + 用户级 routing.yml
        │
2. 业务库注入插座 (rail-init)
   └── 生成 ≤30 行 AGENTS.md + kanban/BOARD.md + 本地 scripts/gate_check.sh
        │
3. 原生 /plan 自动按契约拆卡
   └── 全局规则自动要求输出：边界 + AC + 固定 [tier|route|scope|depends] 卡片 + 3 条路由判定
        │
4. 0-Token 路由守卫校验 (route_check.py)
   └── 校验 6 条红线（scope 重叠/依赖未完/超并发/disabled/卡内乱切/配额回退）→ 解析实际模型
        │
5. 按卡执行与确定性门禁收敛 (rail-run + gate_check.sh)
   └── 独立模块并发 Sub-Agent（最小 4 样上下文）；同错连败 3 次自动熔断写入 BOARD.md Blocked 列
        │
6. 原子提交 + 专项评审 + 静态体检 (rail-commit / rail-ts-review / rail-prune)
```

---

## 6 步实操命令速查

### 第 1 步：安装全局控制面并配置你的模型映射（仅首次）

```bash
# 一键软链安装至 Antigravity / Claude Code / Codex，并生成默认路由配置
bash ../../scripts/install.sh

# 按自己拥有的模型编辑本机路由映射（支持 high/medium/low、disabled 与逗号备选链）
cat ~/.config/ai-engineering-rail/routing.yml
```

### 第 2 步：确认仓库门禁底座正常

```bash
cd examples/ts-smoke-demo
bash scripts/gate_check.sh
```

> **一键还原重跑**：仓库默认保留跑完后的成品参考态。如果想从零重新演练（建议先复制到临时目录再玩，以免弄脏参考样板），执行：
>
> ```bash
> bash scripts/reset.sh
> ```
>
> 该脚本仅清理 `src/mod-a/`、`src/mod-b/`、`tests/mod-a.test.ts`、`tests/mod-b.test.ts`、`.agents/.circuit_breaker.json` 并把 `kanban/BOARD.md` 恢复到只有 `DEMO-01` 的初始状态，不会碰基线代码与配置文件。

### 第 3 步：在新会话中直接用原生 `/plan` 拆卡

无需记任何复杂提示词，直接输入需求即可（全局 `rules/AGENTS.md` 会自动约束输出格式）：

```text
/plan 新增两个互不依赖的纯函数模块 src/mod-a/text.ts 与 src/mod-b/math.ts 及对应单测，先出计划不要改代码
```

将审阅通过的卡片贴入 `kanban/BOARD.md` 的 `## Todo` 列，标准格式如下：

```markdown
- **`DEMO-02` 实现文本模块 `mod-a`** `[tier: medium | route: parallel | scope: src/mod-a,tests/mod-a.test.ts | depends: DEMO-01]`
- **`DEMO-03` 实现数学模块 `mod-b`** `[tier: medium | route: parallel | scope: src/mod-b,tests/mod-b.test.ts | depends: DEMO-01]`
```

### 第 4 步：派单前跑 0-Token 路由守卫

```bash
# 正常校验：输出解析后的模型（如 Gemini Neon (Medium)）与可并行批次
python3 ../../scripts/route_check.py \
  --board kanban/BOARD.md \
  --profile antigravity \
  --cards DEMO-02,DEMO-03 --json

# 模拟主模型无额度时的备选链自动回退
python3 ../../scripts/route_check.py \
  --board kanban/BOARD.md \
  --profile antigravity \
  --cards DEMO-02 --exhausted "Gemini Neon (Medium)" --json
```

### 第 5 步：执行卡片并体验 3 次同错自动熔断

```bash
# 正常按卡验收（通过后自动重置熔断计数）
bash scripts/gate_check.sh --card DEMO-02

# 体验熔断：在 src/ 临时制造一个类型报错后连续跑 3 次，第 3 次返回退出码 2 并自动写入 BOARD.md 的 Blocked 列
printf "export const bad: number = 'err'\n" > src/broken_tmp.ts
bash scripts/gate_check.sh --card DEMO-FAIL || true
bash scripts/gate_check.sh --card DEMO-FAIL || true
bash scripts/gate_check.sh --card DEMO-FAIL || true
grep -A 3 "## Blocked" kanban/BOARD.md
rm -f src/broken_tmp.ts
```

### 第 6 步：原子提交、TS 评审与 Prompt 静态体检

```bash
# 查看按功能拆分的原子提交记录（Conventional Commits）
git log --oneline -n 5

# 0-Token 静态体检（自动识别 biome/tsc，检查超行、死路径与 Blocked 热点）
python3 ../../skills/prune/scripts/prompt_audit.py .
```

> **提示**：开发初期若需人工临时放开当前目录测试/脚本修改锁，由人在终端执行 `touch` 创建解锁标记文件即可，稳定后删除恢复严格保护（AI 无法自行开关）。
