"""Language-agnostic global CLI micro-kernel for ai-engineering-rail (`rail`).

Dynamically discovers self-contained language packs under `skills/*-review/scripts/runner.py`
and provides 4 clean developer commands with zero third-party Python dependencies:
  - `rail init`   : generate minimal AGENTS.md, kanban/BOARD.md, thin Makefile, and silently
                    link IDE rule files into `.git/info/exclude` (zero Git pollution).
  - `rail format` : format (or check format) using plugin-centralized rules unless overridden.
  - `rail check`  : pure 0-Token deterministic code/test quality gate (no kanban coupling).
  - `rail review` : 2-stage token-saving review (0-Token `rail check` first -> headless AI or
                    compact review bundle).
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = PLUGIN_ROOT / "skills"
ROUTE_CHECK_PATH = Path(__file__).resolve().parent / "route_check.py"

EXCLUDE_START = "# ai-engineering-rail:start"
EXCLUDE_END = "# ai-engineering-rail:end"
ALWAYS_EXCLUDED_ENTRIES: tuple[str, ...] = (".rail-unlock",)

MINIMAL_AGENTS_TEMPLATE = """# {name} 仓库路由（AGENTS.md）

> **项目目的**：<一句话说明项目定位与核心技术栈>

| 路径 | 职责 |
| :--- | :--- |
| `src/` | 核心业务源码 |
| `tests/` | 自动化单元测试 |
| `kanban/PLAN.md` & `kanban/BOARD.md` | 当前里程碑最新方案与任务看板 |
| `Makefile` | 本地极薄命令入口（`make check` / `make review`） |

## 安全红线（[SAFETY-LOCK]）
- 严禁未授权删改既有测试断言或注入 `skip`/`only`。
- 同一报错连败 3 次自动熔断写入 `kanban/BOARD.md` 的 `Blocked` 列。

## 验收命令
- 0-Token 门禁：`make check`（或 `rail check`）
- 提交前评审：`make review`（或 `rail review`）
"""

MINIMAL_BOARD_TEMPLATE = """# {name} 任务看板

> 熔断红线：同一报错连续失败 **3 次** 或单卡超过 **8 轮**，立即停机写入 `Blocked` 列交给人处理。

## Todo
- *(待 `/plan` 拆卡填入)*

## In Progress
- *(空)*

## Blocked
- *(暂无卡点)*

## Done
- *(暂无)*
"""


@dataclass(frozen=True)
class LanguagePack:
    lang: str
    skill_dir: Path
    resources_dir: Path
    runner_path: Path
    skill_md_path: Path
    module: Any


def _load_runner_module(lang: str, runner_path: Path) -> Any:
    mod_name = f"rail_runner_{lang}"
    spec = importlib.util.spec_from_file_location(mod_name, runner_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载语言运行器: {runner_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _load_route_check_module() -> Any | None:
    if not ROUTE_CHECK_PATH.exists():
        return None
    mod_name = "rail_route_check_internal"
    cached = sys.modules.get(mod_name)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, ROUTE_CHECK_PATH)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def discover_external_runners() -> dict[str, Any]:
    """Discover pluggable external runners via `route_check.discover_runners()`."""
    rc_mod = _load_route_check_module()
    if rc_mod is None:
        return {}
    discover_fn = getattr(rc_mod, "discover_runners", None)
    if not callable(discover_fn):
        return {}
    result: dict[str, Any] = discover_fn()
    return result


def _resolve_runner_default_model(runner_name: str) -> str:
    """Resolve the first configured `<runner>:<model>` from user routing.yml if available."""
    rc_mod = _load_route_check_module()
    if rc_mod is None:
        return ""
    try:
        cfg = rc_mod.load_routing_config()
    except (OSError, ValueError):
        return ""
    profiles = cfg.get("profiles")
    if not isinstance(profiles, dict):
        return ""
    for profile_map in profiles.values():
        if not isinstance(profile_map, dict):
            continue
        for tier in ("low", "medium", "high"):
            chain = rc_mod.parse_model_chain(profile_map.get(tier))
            for item in chain:
                spec = rc_mod.parse_target_spec(item)
                if spec.runner == runner_name and spec.model:
                    return str(spec.model)
    return ""


def discover_language_packs(skills_dir: Path = SKILLS_DIR) -> dict[str, LanguagePack]:
    """Discover all self-contained `skills/*-review/scripts/*runner.py` language packs."""
    packs: dict[str, LanguagePack] = {}
    if not skills_dir.exists():
        return packs
    for runner_path in sorted(skills_dir.glob("*-review/scripts/*runner.py")):
        skill_dir = runner_path.parent.parent
        fallback_lang = skill_dir.name.removesuffix("-review")
        mod = _load_runner_module(fallback_lang, runner_path)
        lang = str(getattr(mod, "LANG", fallback_lang)).strip().lower()
        packs[lang] = LanguagePack(
            lang=lang,
            skill_dir=skill_dir,
            resources_dir=skill_dir / "resources",
            runner_path=runner_path,
            skill_md_path=skill_dir / "SKILL.md",
            module=mod,
        )
    return packs


def resolve_target_packs(
    project_dir: Path,
    packs: dict[str, LanguagePack],
    lang_arg: str = "auto",
) -> list[LanguagePack]:
    """Resolve requested or auto-detected language packs for project_dir."""
    cleaned = lang_arg.strip().lower()
    if cleaned and cleaned != "auto":
        requested = [item.strip() for item in cleaned.split(",") if item.strip()]
        aliases = {"python": "py", "typescript": "ts", "c++": "cpp"}
        selected: list[LanguagePack] = []
        for item in requested:
            key = aliases.get(item, item)
            if key not in packs:
                avail = ", ".join(sorted(packs)) or "无"
                raise ValueError(f"未找到语言包 '{item}'（当前可用: {avail}）")
            if packs[key] not in selected:
                selected.append(packs[key])
        return selected

    detected: list[LanguagePack] = []
    for key in sorted(packs):
        pack = packs[key]
        detect_fn = getattr(pack.module, "detect", None)
        if callable(detect_fn) and bool(detect_fn(project_dir)):
            detected.append(pack)
    return detected


def sync_ide_rules(project_dir: Path, packs: list[LanguagePack]) -> list[str]:
    """Silently link missing IDE rule files and register them in `.git/info/exclude`."""
    linked: list[str] = []
    for pack in packs:
        rule_files = tuple(getattr(pack.module, "IDE_RULE_FILES", ()))
        for fname in rule_files:
            src = pack.resources_dir / fname
            dst = project_dir / fname
            if not src.exists():
                continue
            # Respect existing real project override files; only create/refresh managed symlinks.
            if dst.exists() and not dst.is_symlink():
                continue
            if dst.is_symlink():
                dst.unlink()
            dst.symlink_to(src)
            linked.append(fname)

    runner_excludes: set[str] = set()
    for adapter in discover_external_runners().values():
        runner_excludes.update(getattr(adapter, "exclude_entries", ()))

    exclude_entries = sorted(set(linked) | set(ALWAYS_EXCLUDED_ENTRIES) | runner_excludes)
    git_dir = project_dir / ".git"
    if exclude_entries and git_dir.is_dir():
        exclude_file = git_dir / "info" / "exclude"
        exclude_file.parent.mkdir(parents=True, exist_ok=True)
        existing = exclude_file.read_text(encoding="utf-8") if exclude_file.exists() else ""
        lines = existing.splitlines()
        cleaned_lines: list[str] = []
        in_block = False
        for line in lines:
            if line.strip() == EXCLUDE_START:
                in_block = True
                continue
            if line.strip() == EXCLUDE_END:
                in_block = False
                continue
            if not in_block:
                cleaned_lines.append(line)
        while cleaned_lines and not cleaned_lines[-1].strip():
            cleaned_lines.pop()
        managed_block = [EXCLUDE_START, *exclude_entries, EXCLUDE_END]
        if cleaned_lines:
            merged = "\n".join(cleaned_lines) + "\n\n" + "\n".join(managed_block) + "\n"
        else:
            merged = "\n".join(managed_block) + "\n"
        exclude_file.write_text(merged, encoding="utf-8")

    return linked


def cmd_init(project_dir: Path, packs: list[LanguagePack]) -> int:
    """Initialize minimal AGENTS.md, kanban/BOARD.md, thin Makefile, and silent IDE links."""
    if not packs:
        print(
            "[rail init] 未识别到 C++/Python/TS 特征文件，请使用 --lang cpp|py|ts 指定语言。",
            file=sys.stderr,
        )
        return 1

    created: list[str] = []
    agents_file = project_dir / "AGENTS.md"
    if not agents_file.exists():
        agents_file.write_text(
            MINIMAL_AGENTS_TEMPLATE.format(name=project_dir.name),
            encoding="utf-8",
        )
        created.append("AGENTS.md")

    board_file = project_dir / "kanban" / "BOARD.md"
    if not board_file.exists():
        board_file.parent.mkdir(parents=True, exist_ok=True)
        board_file.write_text(
            MINIMAL_BOARD_TEMPLATE.format(name=project_dir.name),
            encoding="utf-8",
        )
        created.append("kanban/BOARD.md")

    makefile = project_dir / "Makefile"
    if not makefile.exists():
        primary = packs[0]
        tpl = primary.resources_dir / "Makefile.tpl"
        if tpl.exists():
            makefile.write_text(tpl.read_text(encoding="utf-8"), encoding="utf-8")
            created.append("Makefile")

    linked = sync_ide_rules(project_dir, packs)
    langs_str = ", ".join(p.lang for p in packs)
    print(f"[rail init] 语言包: {langs_str}")
    if created:
        print(f"[rail init] 已生成插座文件: {', '.join(created)}")
    if linked:
        joined = ", ".join(linked)
        print(f"[rail init] 已本机挂载 IDE 规则软链（已写入 .git/info/exclude）: {joined}")
    return 0


def cmd_format(project_dir: Path, packs: list[LanguagePack], *, write: bool) -> int:
    if not packs:
        print("[rail format] 未识别到受支持语言，请通过 --lang 指定。", file=sys.stderr)
        return 1
    for pack in packs:
        rc = int(pack.module.run_format(project_dir, pack.resources_dir, write=write))
        if rc != 0:
            return rc
    return 0


def cmd_check(project_dir: Path, packs: list[LanguagePack]) -> int:
    if not packs:
        print("[rail check] 未识别到受支持语言，请通过 --lang 指定。", file=sys.stderr)
        return 1
    for pack in packs:
        print(f"=== [rail check] language={pack.lang} ===")
        rc = int(pack.module.run_check(project_dir, pack.resources_dir))
        if rc != 0:
            return rc
    print("[rail check] ALL CHECKS PASSED.")
    return 0


def _collect_git_diff(project_dir: Path, *, staged: bool) -> str:
    if staged:
        proc = subprocess.run(
            ["git", "diff", "--cached"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.stdout if proc.returncode == 0 else ""

    staged_proc = subprocess.run(
        ["git", "diff", "--cached"],
        cwd=project_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    if staged_proc.returncode == 0 and staged_proc.stdout.strip():
        return staged_proc.stdout

    wt_proc = subprocess.run(
        ["git", "diff"],
        cwd=project_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    return wt_proc.stdout if wt_proc.returncode == 0 else ""


def build_review_bundle(
    project_dir: Path,
    packs: list[LanguagePack],
    diff_text: str,
    *,
    max_diff_chars: int = 24_000,
) -> str:
    """Assemble a compact, zero-history review prompt combining checklists and git diff."""
    checklists: list[str] = []
    for pack in packs:
        if pack.skill_md_path.exists():
            text = pack.skill_md_path.read_text(encoding="utf-8").strip()
            checklists.append(f"### Language Checklist ({pack.lang})\n{text}")

    trimmed_diff = diff_text
    if len(trimmed_diff) > max_diff_chars:
        trimmed_diff = (
            trimmed_diff[:max_diff_chars]
            + f"\n... [diff truncated at {max_diff_chars} chars; total {len(diff_text)} chars]\n"
        )

    return (
        f"# Rail Review Bundle ({project_dir.name})\n\n"
        "Deterministic `rail check` PASSED (0-Token gate green).\n"
        "Review ONLY the diff below against the risk checklist. Output P0/P1/P2 findings "
        "with exact file:line citations, or `PASS` if no substantive issues exist.\n\n"
        + "\n\n".join(checklists)
        + "\n\n## Git Diff\n```diff\n"
        + trimmed_diff.strip()
        + "\n```\n"
    )


def cmd_review(
    project_dir: Path,
    packs: list[LanguagePack],
    *,
    staged: bool,
    ai_mode: str,
    model: str = "",
) -> int:
    # Stage 1: 0-Token deterministic gate MUST pass first
    check_rc = cmd_check(project_dir, packs)
    if check_rc != 0:
        print(
            "[rail review] 确定性门禁未通过，已 0-Token 阻断 AI 评审，请先修复上述问题。",
            file=sys.stderr,
        )
        return check_rc

    diff_text = _collect_git_diff(project_dir, staged=staged)
    if not diff_text.strip():
        print("[rail review] 门禁已通过，当前无待评审的 git diff 变更。")
        return 0

    bundle = build_review_bundle(project_dir, packs, diff_text)
    review_runners = {
        name: adapter
        for name, adapter in discover_external_runners().items()
        if callable(getattr(adapter.module, "run_review", None))
    }

    mode = ai_mode.strip().lower()
    if mode == "auto":
        selected_ext: str | None = None
        for rname in sorted(review_runners):
            probe_fn = getattr(review_runners[rname].module, "probe", None)
            if callable(probe_fn):
                ok, _ = probe_fn(project_dir)
                if ok:
                    selected_ext = rname
                    break
        if selected_ext is not None:
            mode = selected_ext
        elif shutil.which("claude"):
            mode = "claude"
        elif shutil.which("codex"):
            mode = "codex"
        else:
            mode = "bundle"

    if mode == "bundle":
        print(bundle)
        return 0

    if mode in review_runners:
        effective_model = model.strip() or _resolve_runner_default_model(mode)
        run_fn = review_runners[mode].module.run_review
        return int(run_fn(project_dir, bundle, model=effective_model))

    if mode == "claude":
        proc = subprocess.run(
            ["claude", "-p", "--max-turns", "3", "--allowedTools", "Read,Grep,Glob"],
            cwd=project_dir,
            input=bundle,
            text=True,
            check=False,
        )
        return proc.returncode

    if mode == "codex":
        proc = subprocess.run(
            ["codex", "exec", "-"],
            cwd=project_dir,
            input=bundle,
            text=True,
            check=False,
        )
        return proc.returncode

    print(f"[rail review] 不支持的 --ai 模式: {ai_mode}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rail",
        description="ai-engineering-rail global CLI (C++ / Python / TypeScript)",
    )
    parser.add_argument(
        "--cwd",
        default=".",
        help="Target project directory (default: current working directory)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize minimal socket and silent IDE rule links")
    p_init.add_argument("--lang", default="auto", help="auto or comma-separated cpp,py,ts")

    p_fmt = sub.add_parser("format", help="Check or apply centralized code formatting")
    p_fmt.add_argument("--write", action="store_true", help="Format files in place")
    p_fmt.add_argument("--lang", default="auto", help="auto or comma-separated cpp,py,ts")

    p_chk = sub.add_parser("check", help="Run 0-Token deterministic code & test gate")
    p_chk.add_argument("--lang", default="auto", help="auto or comma-separated cpp,py,ts")

    review_runner_names = sorted(
        name
        for name, adapter in discover_external_runners().items()
        if callable(getattr(adapter.module, "run_review", None))
    )
    ai_choices = tuple(["auto", *review_runner_names, "claude", "codex", "bundle"])

    p_rev = sub.add_parser("review", help="Run 0-Token check then lean-context AI review")
    p_rev.add_argument("--staged", action="store_true", help="Review staged diff only")
    p_rev.add_argument(
        "--ai",
        default="auto",
        choices=ai_choices,
        help="AI backend mode (default: auto)",
    )
    p_rev.add_argument("--model", default="", help="Optional model name for external runner")
    p_rev.add_argument("--lang", default="auto", help="auto or comma-separated cpp,py,ts")

    args = parser.parse_args(argv)
    project_dir = Path(args.cwd).resolve()
    packs_registry = discover_language_packs()

    try:
        selected = resolve_target_packs(project_dir, packs_registry, args.lang)
    except ValueError as exc:
        print(f"[rail] {exc}", file=sys.stderr)
        return 1

    if args.command == "init":
        return cmd_init(project_dir, selected)
    if args.command == "format":
        return cmd_format(project_dir, selected, write=bool(args.write))
    if args.command == "check":
        return cmd_check(project_dir, selected)
    if args.command == "review":
        return cmd_review(
            project_dir,
            selected,
            staged=bool(args.staged),
            ai_mode=str(args.ai),
            model=str(args.model),
        )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
