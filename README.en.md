<p align="center">
  <a href="./README.md">简体中文</a> · <strong>English</strong>
</p>

<p align="center">
  <img src="./assets/readme/hero-en.svg" width="100%" alt="ai-engineering-rail — Zero-dependency Python 3.12 global AI engineering control plane for Antigravity, Claude Code, and Codex CLI with 0-token guardrails, 3-language gates, routing, and 8 engineering skills">
</p>

**ai-engineering-rail** is a lightweight, cross-project global AI engineering plugin bundle—**one codebase simultaneously compatible with Antigravity, Claude Code, and Codex CLI**, built strictly on the **Python 3.12 standard library** with zero third-party runtime dependencies.

It decouples the **global control plane** (first-principles `/plan` contracts, 0-token pre/post guardrails, unified `rail` CLI for C++/Python/TypeScript gates, milestone routing with pluggable external runners, and prompt ablation pruning) from business repositories, keeping each repo's local footprint razor-thin (`AGENTS.md` + `kanban/BOARD.md` + thin `Makefile`).

## One-Line Install & Uninstall (All 3 Platforms by Default)

```bash
# Remote install: clones to ~/.ai-engineering-rail and configures Antigravity + Claude Code + Codex CLI
curl -fsSL https://raw.githubusercontent.com/imjustfrank/ai-engineering-rail/main/scripts/install.sh | bash

# Install for a single platform (antigravity | claude-code | codex | all)
curl -fsSL https://raw.githubusercontent.com/imjustfrank/ai-engineering-rail/main/scripts/install.sh | bash -s -- --target claude-code

# Safe uninstall (removes symlinks, hooks, and injected blocks with automatic backup)
curl -fsSL https://raw.githubusercontent.com/imjustfrank/ai-engineering-rail/main/scripts/install.sh | bash -s -- --uninstall
```

<details>
<summary>Local clone development mode</summary>

```bash
git clone git@github.com:imjustfrank/ai-engineering-rail.git
cd ai-engineering-rail
bash scripts/install.sh             # Defaults to --target all, symlinking directly to this clone
bash scripts/install.sh --uninstall
```

</details>

## 6-Station Engineering Loop

<p align="center">
  <img src="./assets/readme/workflow-en.svg" width="100%" alt="ai-engineering-rail 6-station engineering loop: /plan, rail-run routing, pre_tool_guard, rail check with 3x circuit breaker, two-stage review and atomic commit, and rail-prune worktree ablation">
</p>

- **`bin/rail` (`scripts/rail_cli.py`)**: Unified global CLI providing `rail init` (10-second socket setup with silent IDE excludes), `rail check` (auto-detects C++ / Python / TypeScript for linting, typechecking, test-tamper guards, and full tests), and `rail review` (runs 0-token checks first, then outputs a lean diff and risk checklist).
- **`scripts/pre_tool_guard.py`** (Pre-execution): Blocks irreversible destructive commands (`git reset --hard`, force push, `--no-verify`, DB drops, deleting test assertions) *before* execution, and prompts `ask` when editing guardrails or files outside the active workspace.
- **`scripts/guard_tests.py`** (Post-execution): Scans `git diff` under `tests/` during gate checks to block assertion deletions or injected `skip`/`xfail` markers.
- **`scripts/circuit_breaker.py`** (Loop breaker): Computes timing-normalized error fingerprints; trips automatically after **3 consecutive identical failures** (or **8 total retries**) and writes the card into `kanban/BOARD.md`'s `Blocked` column.
- **`scripts/route_check.py` & `scripts/runners/`** (Compute routing & pluggable runners): Maps `high / medium / low` tiers and fallback chains from `~/.config/ai-engineering-rail/routing.yml`, validates `depends` and parallel `scope` isolation, and supports pluggable external runners (e.g., local `gemini-app` preflight with automatic native fallback).

## 8 On-Demand Engineering Skills (Cross-Platform)

| Skill | Role & Core Capabilities |
| :--- | :--- |
| `rail-init` | Initializes any C++ / Python / TypeScript repo via `rail init` with minimal `AGENTS.md`, `BOARD.md`, and thin `Makefile` |
| `rail-run` | Clean per-card milestone execution, `route_check.py` validation, tier escalation, circuit breaker & optional Red-Green TDD |
| `rail-commit` | Enforces passing quality gates, responsibility-scoped atomic staging, and Conventional Commits |
| `rail-review` | Two-stage token-efficient review (0-token `rail check` first, then zero-history diff + checklist review) |
| `rail-cpp-review` | Deterministic `clang-format` / `clang-tidy` checks + C++ RAII / lifetime / concurrency / UB checklist |
| `rail-py-review` | Deterministic `ruff` / `mypy` / `pytest` checks + Python mutable defaults / leaks / test-tampering checklist |
| `rail-ts-review` | Deterministic Biome / ESLint / strict `tsc` / Vitest checks + TypeScript / React / Node risk checklist |
| `rail-prune` | 0-token static prompt audit (`prompt_audit.py`) + isolated `git worktree` A/B & commit-replay ablation (`ablation_eval.py`) |

## Cross-Platform Compatibility Matrix

| Path | Scope | Antigravity | Claude Code | Codex CLI |
| :--- | :---: | :--- | :--- | :--- |
| `skills/*/SKILL.md` | **Universal** | Auto-loaded plugin | Symlinked to `~/.claude/skills/rail-*` | Symlinked to `~/.codex/skills/rail-*` |
| `rules/AGENTS.md` | **Universal** | Auto-loaded plugin | Referenced / project `AGENTS.md` | Marker block in `~/.codex/AGENTS.md` |
| `scripts/pre_tool_guard.py` | **Cross-platform** | Invoked by root `hooks.json` | Invoked by `~/.claude/settings.json` | Enforced via `pre-commit` + `rail check` |
| `plugin.json` & `hooks.json` | **Antigravity only** | Native plugin & hook entry | Unused | Unused |
| `.claude-plugin/plugin.json` | **Claude Code only** | Unused | Plugin manifest discovery | Unused |

## Power Tools

### 1. Early-Stage Project Unlock (`.rail-unlock`)

> Create `.rail-unlock` inside your **business repository root** (automatically excluded from Git by `rail init`):

```bash
cd /path/to/your-business-repo
touch .rail-unlock   # Early iteration: relaxes tests/ and scripts/ edit guards inside this workspace
rm .rail-unlock      # Stable phase: immediately restores strict guardrails
```

`.rail-unlock` applies **strictly within the current workspace**: edits outside the repo still trigger `ask`, while irreversible destructive commands and agent attempts to create `.rail-unlock` are always hard-denied (`deny`).

### 2. Static Prompt Audit & Worktree Ablation

```bash
# 0-token static prompt audit (read-only)
python3 skills/prune/scripts/prompt_audit.py /path/to/your-repo

# Isolated git worktree A/B ablation (also supports historical commit replay)
python3 skills/prune/scripts/ablation_eval.py \
  --repo /path/to/your-repo \
  --tasks /path/to/tasks.json \
  --prompt-file AGENTS.md \
  --remove-text "<rule snippet to ablate>" \
  --runner-cmd "claude -p {prompt}"
```

## Structure & Self-Check Gate

<details>
<summary>Expand full repository tree</summary>

```text
ai-engineering-rail/
├── plugin.json                  # [Antigravity] Plugin manifest
├── hooks.json                   # [Antigravity] Global 0-token PreToolUse hook
├── .claude-plugin/plugin.json   # [Claude Code] Plugin manifest
├── bin/rail                     # Unified global CLI (init / check / review)
├── config/routing.default.yml   # Default high / medium / low compute routing template
├── rules/AGENTS.md              # [Universal] Lean global contract (≤40 lines)
├── skills/                      # [Universal] 8 engineering skills & language configs
├── scripts/                     # Guardrails, circuit breaker, routing, CLI, runners/ & installer (stdlib only)
└── tests/                       # 29 unit & E2E tests covering structure, install, guards, routing & pruning
```

</details>

```bash
uv sync
bash scripts/gate_check.sh   # ruff + mypy --strict + validate_plugin + guard_tests + pytest (29 passed)
```
