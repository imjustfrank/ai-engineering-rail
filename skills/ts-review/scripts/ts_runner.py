"""Self-contained TypeScript language runner for `rail` CLI.

Runs deterministic formatting, linting, strict typechecking, optional architecture lint,
unit tests, and git-diff test anti-tampering using only Python 3.9+ standard library.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

LANG = "ts"
IDE_RULE_FILES = ("biome.json",)

TS_TEST_FILE_RE = re.compile(r"(?:\.test|\.spec)\.(?:[cm]?[jt]sx?)$")
EXPECT_CALL_RE = re.compile(r"\bexpect\s*\(")
FORBIDDEN_ADDED_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (".skip(", re.compile(r"\.skip\s*\(")),
    (".only(", re.compile(r"\.only\s*\(")),
    ("xit/xtest", re.compile(r"\b(?:xit|xtest|xdescribe)\s*\(")),
)


def detect(project_dir: Path) -> bool:
    """Detect a TypeScript project by presence of package.json and tsconfig.json."""
    return (project_dir / "package.json").is_file() and (project_dir / "tsconfig.json").is_file()


def _resolve_tool(project_dir: Path, tool: str) -> str | None:
    """Resolve a CLI tool, preferring project-local `node_modules/.bin/<tool>` over PATH."""
    local_bin = project_dir / "node_modules" / ".bin" / tool
    if local_bin.is_file():
        return str(local_bin)
    return shutil.which(tool)


def _biome_config_args(project_dir: Path, resources_dir: Path) -> list[str]:
    """Use local non-symlink biome config if present; otherwise fall back to plugin resources."""
    for name in ("biome.json", "biome.jsonc"):
        candidate = project_dir / name
        if candidate.exists() and not candidate.is_symlink():
            return []
    return ["--config-path", str(resources_dir)]


def _read_package_scripts(project_dir: Path) -> dict[str, str]:
    """Read `scripts` mapping from package.json safely."""
    pkg_file = project_dir / "package.json"
    if not pkg_file.is_file():
        return {}
    try:
        data = json.loads(pkg_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    scripts = data.get("scripts")
    if not isinstance(scripts, dict):
        return {}
    return {str(k): str(v) for k, v in scripts.items()}


def _run_cmd(cmd: list[str], cwd: Path) -> int:
    proc = subprocess.run(cmd, cwd=cwd, check=False)
    return proc.returncode


def run_format(project_dir: Path, resources_dir: Path, *, write: bool) -> int:
    """Check or apply Biome formatting for a TypeScript project."""
    biome = _resolve_tool(project_dir, "biome")
    if biome is None:
        print("[ts] [skip] 未找到 biome，跳过格式化。")
        return 0
    cfg_args = _biome_config_args(project_dir, resources_dir)
    cmd = [biome, "format", *cfg_args]
    if write:
        cmd.append("--write")
    cmd.append(".")
    return _run_cmd(cmd, project_dir)


def check_ts_test_diff(diff_text: str) -> list[str]:
    """Inspect a unified git diff of TS/JS test files for assertion weakening or skips."""
    violations: list[str] = []
    current_file: str | None = None
    file_counts: dict[str, list[int]] = {}

    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            candidate = line[6:].strip()
            current_file = candidate if TS_TEST_FILE_RE.search(candidate) else None
            if current_file is not None and current_file not in file_counts:
                file_counts[current_file] = [0, 0]  # [added_expects, removed_expects]
            continue
        if line.startswith(("---", "+++")) or current_file is None:
            continue
        if line.startswith("+"):
            body = line[1:]
            for label, pattern in FORBIDDEN_ADDED_PATTERNS:
                if pattern.search(body):
                    violations.append(
                        f"[{current_file}] 禁止新增测试跳过/独占标记 ({label}): {body.strip()}"
                    )
            file_counts[current_file][0] += len(EXPECT_CALL_RE.findall(body))
        elif line.startswith("-"):
            body = line[1:]
            file_counts[current_file][1] += len(EXPECT_CALL_RE.findall(body))

    for fname, (added, removed) in file_counts.items():
        if removed > added:
            violations.append(
                f"[{fname}] 检测到删弱既有 expect() 断言数量（删除 {removed} / 新增 {added}）。"
            )
    return violations


def _collect_ts_test_diff(project_dir: Path) -> str:
    """Collect unified=0 git diff against HEAD for tracked test files."""
    if shutil.which("git") is None or not (project_dir / ".git").exists():
        return ""
    head_check = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=project_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    if head_check.returncode != 0:
        return ""
    proc = subprocess.run(
        ["git", "diff", "HEAD", "--unified=0"],
        cwd=project_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.stdout if proc.returncode == 0 else ""


def _run_guard_ts_tests(project_dir: Path) -> int:
    if (project_dir / ".rail-unlock").exists():
        print(
            "[ts] [guard] 检测到人工解锁标记 .rail-unlock，"
            "跳过测试防篡改检查（完成后请及时 rm .rail-unlock）。"
        )
        return 0

    if os.environ.get("ALLOW_TEST_MODIFY") == "1":
        print("[ts] [guard] ALLOW_TEST_MODIFY=1 已授权，跳过 TS 测试防篡改检查。")
        return 0
    diff_text = _collect_ts_test_diff(project_dir)
    if not diff_text:
        return 0
    violations = check_ts_test_diff(diff_text)
    if violations:
        print("[ts] [GUARD-BLOCKED] 检测到未授权的 TS 测试篡改：", file=sys.stderr)
        for item in violations:
            print(f"  - {item}", file=sys.stderr)
        print(
            "[ts] 如确需修改既有测试，请先征得人工同意并设置 ALLOW_TEST_MODIFY=1。",
            file=sys.stderr,
        )
        return 1
    print("[ts] [guard] TS 测试防篡改检查通过。")
    return 0


def run_check(project_dir: Path, resources_dir: Path) -> int:
    """Run deterministic 0-Token TypeScript quality gates in sequence."""
    scripts = _read_package_scripts(project_dir)
    npm = shutil.which("npm")

    # 1. Biome lint & format
    biome = _resolve_tool(project_dir, "biome")
    if biome is None:
        print("[ts] [skip] 未找到 biome，跳过 lint 与 format 检查。")
    else:
        cfg_args = _biome_config_args(project_dir, resources_dir)
        rc = _run_cmd([biome, "lint", *cfg_args, "."], project_dir)
        if rc != 0:
            return rc
        rc = _run_cmd([biome, "format", *cfg_args, "."], project_dir)
        if rc != 0:
            return rc

    # 2. Strict typecheck (npm run typecheck or tsc --noEmit)
    tsc = _resolve_tool(project_dir, "tsc")
    if "typecheck" in scripts and npm is not None:
        rc = _run_cmd([npm, "run", "typecheck"], project_dir)
        if rc != 0:
            return rc
    elif tsc is not None:
        rc = _run_cmd([tsc, "--noEmit"], project_dir)
        if rc != 0:
            return rc
    else:
        print("[ts] [skip] 未找到 tsc 或 npm typecheck 脚本，跳过类型检查。")

    # 3. Optional architecture lint (scripts/arch_lint.mjs)
    arch_lint = project_dir / "scripts" / "arch_lint.mjs"
    if arch_lint.is_file():
        node = shutil.which("node")
        if node is None:
            print("[ts] [skip] 存在 scripts/arch_lint.mjs 但未找到 node，跳过架构检查。")
        else:
            rc = _run_cmd([node, "scripts/arch_lint.mjs"], project_dir)
            if rc != 0:
                return rc

    # 4. Unit tests (vitest run or npm test)
    vitest = _resolve_tool(project_dir, "vitest")
    test_script = scripts.get("test", "")
    has_real_npm_test = bool(test_script.strip()) and "no test specified" not in test_script
    if vitest is not None:
        rc = _run_cmd([vitest, "run"], project_dir)
        if rc != 0:
            return rc
    elif has_real_npm_test and npm is not None:
        rc = _run_cmd([npm, "test"], project_dir)
        if rc != 0:
            return rc
    else:
        print("[ts] [skip] 未找到 vitest 或有效 npm test 脚本，跳过单元测试。")

    # 5. TS git diff test anti-tampering guard
    return _run_guard_ts_tests(project_dir)
