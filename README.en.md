[简体中文](README.md)

![ai-engineering-rail v0.8](assets/readme/hero-en.svg)

# ai-engineering-rail v0.8

Five engineering skills for Antigravity, Claude Code and Codex CLI. The host selects the model. Rail checks project changes and dispatch constraints locally. Runtime scripts use the Python standard library. Projects supply their own build and test tools.

Detailed guides in Chinese cover [architecture and Skill handoffs](docs/README.md), [script behavior and troubleshooting](scripts/README.md), and [a hands-on walkthrough in a temporary project](docs/walkthrough.md).

## Install and migrate

Run from this checkout. Use `--target antigravity`, `--target claude-code` or `--target codex` to install one host.

```sh
bash scripts/install.sh
export PATH="$HOME/.local/bin:$PATH"
rail --help
# To uninstall, run bash scripts/install.sh --uninstall
```

The installer links the Antigravity plugin, registers Claude Code skills and a PreToolUse hook, and links Codex skills with a managed global rules block. Use the same source directory for upgrades and removal.

**Upgrading from v0.7** Run the installer again. Existing routing.yml files remain untouched and inactive. Review disabled tiers, spending preferences and fallback choices in your host. Replace language-specific skills with rail-review and calls using --ai or --model with `rail review`. Request an independent third-party skill explicitly for external work.

![Workflow](assets/readme/workflow-en.svg)

## Workflow

1. **rail-init** runs `rail init` in the project. Keep existing project files. Use `--lang cpp,py,ts` or a subset to select packs.
2. **rail-run** works from the approved PLAN.md and BOARD.md. From the project root use `python3 "$RAIL_ROOT/scripts/route_check.py" --cards TASK-01`, with RAIL_ROOT set to the plugin checkout. Without --cards the script only checks structure. Parallel batches require 2–3 independent cards. Stop after three consecutive matching failures or eight failures overall.
3. **rail-review** runs local checks and prepares review material for the host. Default scope includes staged and unstaged tracked changes separately. `--staged` narrows the diff while checks still run on the working tree. Untracked names, binaries and diffs over 24,000 characters require follow-up. An incomplete bundle exits 2. Tool failures also propagate. Exit 0 does not certify semantic review.
4. **rail-commit** checks the actual index, isolates authorized changes and preserves unrelated work.
5. **rail-prune** audits instructions and compares isolated task replays. See the [M5 evaluation plan](docs/M5-evaluation.md).

## Verify

Install Python 3.12, uv, Node 24, npm, a C++20 compiler, CMake, CTest, clang-format and clang-tidy. Run from the plugin root.

```sh
uv sync --frozen
npm ci --prefix examples/ts-smoke-demo
bash scripts/gate_check.sh
```

Use `rail format` to check formatting or add `--write` to apply it. Run `rail check` in a project. Review skipped checks separately. A local .rail-unlock or ALLOW_TEST_MODIFY=1 suppresses test protection. Verify in a clean, locked checkout.

See the [language pack interface](language-packs/README.md), [C++ queue](examples/cpp-smoke-demo/) and [TypeScript state machine](examples/ts-smoke-demo/).
