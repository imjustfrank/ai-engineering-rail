"""Self-contained Python language pack runner for `ai-engineering-rail`."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

LANG = "py"
IDE_RULE_FILES = ("ruff.toml",)

_DELETED_ASSERT_RE = re.compile(r"^-\s*assert\b")
_ADDED_SKIP_RE = re.compile(r"^\+.*(?:pytest\.mark\.skip|pytest\.skip|pytest\.mark\.xfail)")
_MYPY_FILES_RE = re.compile(r"^\s*files\s*=", re.MULTILINE)


def detect(project_dir: Path) -> bool:
    """Detect whether project_dir is a Python project."""
    return (project_dir / "pyproject.toml").is_file() or (project_dir / "setup.py").is_file()


def _read_text_safe(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _resolve_tool_cmd(project_dir: Path, tool: str) -> list[str] | None:
    """Resolve tool command: `uv run` -> `.venv/bin/<tool>` -> system PATH."""
    if (project_dir / "uv.lock").is_file() and shutil.which("uv"):
        return ["uv", "run", tool]

    venv_bin = project_dir / ".venv" / "bin" / tool
    if venv_bin.is_file():
        return [str(venv_bin)]

    system_tool = shutil.which(tool)
    if system_tool:
        return [system_tool]

    return None


def _has_project_ruff_config(project_dir: Path) -> bool:
    """Return True if project has explicit ruff config (excluding managed symlinks)."""
    pyproject = project_dir / "pyproject.toml"
    if pyproject.is_file() and "[tool.ruff" in _read_text_safe(pyproject):
        return True

    for name in ("ruff.toml", ".ruff.toml"):
        candidate = project_dir / name
        if candidate.exists() and not candidate.is_symlink():
            return True

    return False


def _ruff_config_args(project_dir: Path, resources_dir: Path) -> list[str]:
    if _has_project_ruff_config(project_dir):
        return []
    bundled = resources_dir / "ruff.toml"
    if bundled.is_file():
        return ["--config", str(bundled)]
    return []


def _has_mypy_config(project_dir: Path) -> bool:
    pyproject = project_dir / "pyproject.toml"
    if pyproject.is_file() and "[tool.mypy" in _read_text_safe(pyproject):
        return True
    return (project_dir / "mypy.ini").is_file() or (project_dir / ".mypy.ini").is_file()


def _mypy_has_explicit_files(project_dir: Path) -> bool:
    for name in ("pyproject.toml", "mypy.ini", ".mypy.ini"):
        path = project_dir / name
        if path.is_file() and _MYPY_FILES_RE.search(_read_text_safe(path)):
            return True
    return False


def _run_cmd(cmd: list[str], cwd: Path) -> int:
    proc = subprocess.run(cmd, cwd=cwd, check=False)
    return proc.returncode


def run_format(project_dir: Path, resources_dir: Path, *, write: bool) -> int:
    """Run ruff format (in-place when write=True, check-only otherwise)."""
    ruff_cmd = _resolve_tool_cmd(project_dir, "ruff")
    if ruff_cmd is None:
        print("[py-review] 未找到 ruff，请安装 ruff 或通过 uv sync 准备环境。", file=sys.stderr)
        return 1

    config_args = _ruff_config_args(project_dir, resources_dir)
    cmd = [*ruff_cmd, "format", *config_args]
    if not write:
        cmd.append("--check")
    cmd.append(".")
    return _run_cmd(cmd, project_dir)


def _check_test_tampering(project_dir: Path) -> int:
    """Block unauthorized test assertion deletions or skip/xfail injections."""
    if (project_dir / ".rail-unlock").exists():
        print(
            "[py-review] 检测到人工解锁标记 .rail-unlock，"
            "跳过测试防篡改检查（完成后请及时 rm .rail-unlock）。"
        )
        return 0

    if os.environ.get("ALLOW_TEST_MODIFY") == "1":
        print("[py-review] ALLOW_TEST_MODIFY=1 已由人工授权，跳过测试防篡改检查。")
        return 0

    tests_dir = project_dir / "tests"
    if not tests_dir.is_dir() or not (project_dir / ".git").exists():
        return 0

    diffs: list[str] = []
    for extra_args in ([], ["--cached"]):
        proc = subprocess.run(
            ["git", "diff", "--unified=0", *extra_args, "--", "tests"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            diffs.append(proc.stdout)

    violations: list[str] = []
    current_file = "<unknown>"
    for line in "\n".join(diffs).splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if line.startswith(("---", "+++")):
            continue
        if _DELETED_ASSERT_RE.match(line):
            violations.append(f"[{current_file}] 检测到删除既有断言: {line}")
        elif _ADDED_SKIP_RE.match(line):
            violations.append(f"[{current_file}] 检测到新增跳过/xfail 标记: {line}")

    if violations:
        print("[py-review] 禁止未授权删改既有测试断言或跳过测试：", file=sys.stderr)
        for item in violations:
            print(f"  - {item}", file=sys.stderr)
        return 1

    return 0


def run_check(project_dir: Path, resources_dir: Path) -> int:
    """Run deterministic Python checks: ruff, ruff format, mypy, pytest, and test guard."""
    ruff_cmd = _resolve_tool_cmd(project_dir, "ruff")
    if ruff_cmd is None:
        print("[py-review] 未找到 ruff，请安装 ruff 或通过 uv sync 准备环境。", file=sys.stderr)
        return 1

    config_args = _ruff_config_args(project_dir, resources_dir)

    rc = _run_cmd([*ruff_cmd, "check", *config_args, "."], project_dir)
    if rc != 0:
        return rc

    rc = _run_cmd([*ruff_cmd, "format", "--check", *config_args, "."], project_dir)
    if rc != 0:
        return rc

    if _has_mypy_config(project_dir):
        mypy_cmd = _resolve_tool_cmd(project_dir, "mypy")
        if mypy_cmd is None:
            print("[py-review] 检测到 mypy 配置但未找到 mypy。", file=sys.stderr)
            return 1
        cmd = [*mypy_cmd] if _mypy_has_explicit_files(project_dir) else [*mypy_cmd, "."]
        rc = _run_cmd(cmd, project_dir)
        if rc != 0:
            return rc

    if (project_dir / "tests").is_dir():
        pytest_cmd = _resolve_tool_cmd(project_dir, "pytest")
        if pytest_cmd is None:
            print("[py-review] 检测到 tests/ 目录但未找到 pytest。", file=sys.stderr)
            return 1
        rc = _run_cmd(pytest_cmd, project_dir)
        if rc != 0:
            return rc

    return _check_test_tampering(project_dir)
