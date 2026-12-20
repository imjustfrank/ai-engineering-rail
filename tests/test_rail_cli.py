"""End-to-end tests for global `rail` CLI and C++ / Python / TypeScript language packs."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAIL_CLI_PATH = PROJECT_DIR / "scripts" / "rail_cli.py"
BIN_RAIL = PROJECT_DIR / "bin" / "rail"


def _load_rail_cli():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location("rail_cli", RAIL_CLI_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["rail_cli"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_discover_three_language_packs_and_auto_detect(tmp_path: Path) -> None:
    """[语言包发现与识别] 自动发现 cpp / py / ts 三大自包含语言包并准确识别项目类型"""
    mod = _load_rail_cli()
    packs = mod.discover_language_packs()
    assert {"cpp", "py", "ts"}.issubset(packs.keys())

    cpp_dir = tmp_path / "cpp_proj"
    cpp_dir.mkdir()
    (cpp_dir / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.16)\n")
    assert [p.lang for p in mod.resolve_target_packs(cpp_dir, packs)] == ["cpp"]

    py_dir = tmp_path / "py_proj"
    py_dir.mkdir()
    (py_dir / "pyproject.toml").write_text("[project]\nname='demo'\n")
    assert [p.lang for p in mod.resolve_target_packs(py_dir, packs)] == ["py"]

    ts_dir = tmp_path / "ts_proj"
    ts_dir.mkdir()
    (ts_dir / "package.json").write_text('{"name":"demo"}\n')
    (ts_dir / "tsconfig.json").write_text('{"compilerOptions":{"strict":true}}\n')
    assert [p.lang for p in mod.resolve_target_packs(ts_dir, packs)] == ["ts"]


def test_rail_init_creates_thin_makefile_and_zero_git_pollution_ide_links(tmp_path: Path) -> None:
    """[零污染初始化] rail init 生成薄 Makefile，并将 IDE 规则软链写入 .git/info/exclude"""
    repo = tmp_path / "my_cpp_app"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    (repo / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.16)\n")

    proc = subprocess.run(
        [str(BIN_RAIL), "--cwd", str(repo), "init"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert (repo / "AGENTS.md").exists()
    assert (repo / "kanban" / "BOARD.md").exists()
    assert (repo / "Makefile").exists()
    assert "rail check" in (repo / "Makefile").read_text(encoding="utf-8")

    # Symlinks exist for IDE, registered in .git/info/exclude, invisible to git status
    assert (repo / ".clang-format").is_symlink()
    assert (repo / ".clang-tidy").is_symlink()
    exclude_text = (repo / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert ".clang-format" in exclude_text
    assert ".clang-tidy" in exclude_text

    status = subprocess.run(
        ["git", "status", "--short"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    assert ".clang-format" not in status.stdout
    assert ".clang-tidy" not in status.stdout


def test_rail_check_and_review_two_stage_funnel_on_cpp_project(tmp_path: Path) -> None:
    """[两段式省Token评审] 门禁失败时 rail review 0-Token 阻断；全绿时生成精简审查包"""
    repo = tmp_path / "cpp_demo"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "t@local.test"], cwd=repo, check=True, capture_output=True
    )
    subprocess.run(["git", "config", "user.name", "T"], cwd=repo, check=True, capture_output=True)

    (repo / "src" / "index.hpp").write_text("#pragma once\nint add(int a, int b);\n")
    (repo / "src" / "index.cpp").write_text(
        '#include "index.hpp"\n\nint add(int a, int b) {\n  return a + b;\n}\n'
    )
    (repo / "tests" / "smoke_test.cpp").write_text(
        '#include <cassert>\n\n#include "index.hpp"\n\n'
        "int main() {\n  assert(add(1, 2) == 3);\n  return 0;\n}\n"
    )
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

    # 1. Broken code -> rail review aborts in Stage 1 (0-Token, no bundle emitted)
    (repo / "src" / "index.cpp").write_text(
        '#include "index.hpp"\n\nint add(int a, int b) {\n  return "bad";\n}\n'
    )
    proc_fail = subprocess.run(
        [str(BIN_RAIL), "--cwd", str(repo), "review", "--lang", "cpp", "--ai", "bundle"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_fail.returncode != 0
    assert "Rail Review Bundle" not in proc_fail.stdout

    # 2. Clean diff -> rail check passes and rail review emits compact bundle with checklist + diff
    (repo / "src" / "index.cpp").write_text(
        '#include "index.hpp"\n\nint add(int a, int b) {\n  return a + b + 0;\n}\n'
    )
    proc_ok = subprocess.run(
        [str(BIN_RAIL), "--cwd", str(repo), "review", "--lang", "cpp", "--ai", "bundle"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_ok.returncode == 0, proc_ok.stderr
    assert "Rail Review Bundle" in proc_ok.stdout
    assert "Language Checklist (cpp)" in proc_ok.stdout
    assert "return a + b + 0" in proc_ok.stdout


def _load_module_from_path(name: str, path: Path):  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_rail_init_excludes_rail_unlock_even_without_ide_links(tmp_path: Path) -> None:
    """[单钥匙防误提交] rail init 即使无 IDE 规则软链也会将 .rail-unlock 写入 .git/info/exclude"""
    repo = tmp_path / "py_override_app"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    (repo / "pyproject.toml").write_text("[project]\nname = 'demo'\n", encoding="utf-8")
    # Real project override prevents creating any symlinked IDE rule file for py pack.
    (repo / "ruff.toml").write_text("line-length = 100\n", encoding="utf-8")

    proc = subprocess.run(
        [str(BIN_RAIL), "--cwd", str(repo), "init"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr

    exclude_text = (repo / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert ".rail-unlock" in exclude_text

    (repo / ".rail-unlock").write_text("approved\n", encoding="utf-8")
    status = subprocess.run(
        ["git", "status", "--short"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    assert ".rail-unlock" not in status.stdout


def test_rail_unlock_bypasses_all_four_test_tamper_guards(tmp_path: Path) -> None:
    """[单钥匙放行] 无 .rail-unlock 时 4 处测试防篡改均拦截；放入后无需环境变量即可放行"""
    import os
    from unittest.mock import patch

    repo = tmp_path / "multi_guard_repo"
    (repo / "tests").mkdir(parents=True)
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "t@local.test"],
        cwd=repo,
        check=True,
        capture_output=True,
    )
    subprocess.run(["git", "config", "user.name", "T"], cwd=repo, check=True, capture_output=True)

    (repo / "tests" / "test_demo.py").write_text(
        "def test_ok():\n    assert 1 + 1 == 2\n",
        encoding="utf-8",
    )
    (repo / "tests" / "demo_test.cpp").write_text(
        "#include <cassert>\nint main() {\n  assert(1 + 1 == 2);\n  return 0;\n}\n",
        encoding="utf-8",
    )
    (repo / "tests" / "demo.test.ts").write_text(
        'test("ok", () => {\n  expect(1 + 1).toBe(2);\n});\n',
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

    # Delete assertions in Python, C++, and TypeScript test files.
    (repo / "tests" / "test_demo.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
    (repo / "tests" / "demo_test.cpp").write_text(
        "#include <cassert>\nint main() {\n  return 0;\n}\n",
        encoding="utf-8",
    )
    (repo / "tests" / "demo.test.ts").write_text('test("ok", () => {});\n', encoding="utf-8")

    guard_tests = _load_module_from_path(
        "test_guard_tests_mod",
        PROJECT_DIR / "scripts" / "guard_tests.py",
    )
    py_runner = _load_module_from_path(
        "test_py_runner_mod",
        PROJECT_DIR / "skills" / "py-review" / "scripts" / "py_runner.py",
    )
    cpp_runner = _load_module_from_path(
        "test_cpp_runner_mod",
        PROJECT_DIR / "skills" / "cpp-review" / "scripts" / "cpp_runner.py",
    )
    ts_runner = _load_module_from_path(
        "test_ts_runner_mod",
        PROJECT_DIR / "skills" / "ts-review" / "scripts" / "ts_runner.py",
    )

    clean_env = {k: v for k, v in os.environ.items() if k != "ALLOW_TEST_MODIFY"}
    with patch.dict(os.environ, clean_env, clear=True):
        assert guard_tests.check_project(repo) == 1
        assert py_runner._check_test_tampering(repo) == 1
        assert cpp_runner._run_guard_tests(repo) == 1
        assert ts_runner._run_guard_ts_tests(repo) == 1

        (repo / ".rail-unlock").write_text("", encoding="utf-8")

        assert guard_tests.check_project(repo) == 0
        assert py_runner._check_test_tampering(repo) == 0
        assert cpp_runner._run_guard_tests(repo) == 0
        assert ts_runner._run_guard_ts_tests(repo) == 0


def test_rail_init_excludes_runner_declared_entries(tmp_path: Path) -> None:
    """[扩展排除] rail init 自动汇总可插拔 runner 声明的 EXCLUDE_ENTRIES 写入 .git/info/exclude"""
    repo = tmp_path / "runner_exclude_app"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    (repo / "pyproject.toml").write_text("[project]\nname = 'demo'\n", encoding="utf-8")

    proc = subprocess.run(
        [str(BIN_RAIL), "--cwd", str(repo), "init"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr

    exclude_text = (repo / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert ".gemini-task/" in exclude_text

    task_dir = repo / ".gemini-task" / "20261220-112000"
    task_dir.mkdir(parents=True)
    (task_dir / "result.md").write_text("DONE\n", encoding="utf-8")
    status = subprocess.run(
        ["git", "status", "--short"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    assert ".gemini-task" not in status.stdout


def test_rail_review_pluggable_runner_and_auto_fallback(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    """[可插拔评审] --ai gemini-app 读回 result.md 并清理临时文件；--ai auto 探活失败回退 bundle"""
    from types import SimpleNamespace
    from unittest.mock import patch

    mod = _load_rail_cli()
    ga_mod = _load_module_from_path(
        "test_gemini_app_adapter",
        PROJECT_DIR / "scripts" / "runners" / "gemini_app.py",
    )

    repo = tmp_path / "py_review_demo"
    repo.mkdir()
    result_file = tmp_path / "result.md"
    result_file.write_text("PASS\nDONE\n", encoding="utf-8")
    captured_cmd: list[str] = []

    def fake_run(cmd: list[str], **_kwargs: object) -> SimpleNamespace:
        captured_cmd.extend(cmd)
        # Verify temp brief file exists during execution and contains anti-recursion guard
        brief_idx = cmd.index("--brief") + 1
        brief_text = Path(cmd[brief_idx]).read_text(encoding="utf-8")
        assert "禁止递归套娃" in brief_text
        assert "Rail Review Bundle" in brief_text
        return SimpleNamespace(returncode=0, stdout=f"{result_file}\n", stderr="")

    # 1. Explicit --ai gemini-app invokes adapter and prints result.md content
    with (
        patch.object(mod, "cmd_check", return_value=0),
        patch.object(mod, "_collect_git_diff", return_value="+x = 1\n"),
        patch.object(ga_mod, "probe", return_value=(True, "ok")),
        patch.object(ga_mod.shutil, "which", return_value="/usr/local/bin/gemini-app-run"),
        patch.object(ga_mod.subprocess, "run", side_effect=fake_run),
        patch.object(
            mod,
            "discover_external_runners",
            return_value={"gemini-app": SimpleNamespace(module=ga_mod, exclude_entries=())},
        ),
    ):
        rc = mod.cmd_review(repo, [], staged=False, ai_mode="gemini-app", model="Neon")
        assert rc == 0
        assert "--model" in captured_cmd and "Neon" in captured_cmd
        out = capsys.readouterr().out
        assert "PASS" in out

    # 2. --ai auto falls back cleanly to bundle when external runner probe fails & no claude/codex
    with (
        patch.object(mod, "cmd_check", return_value=0),
        patch.object(mod, "_collect_git_diff", return_value="+x = 2\n"),
        patch.object(ga_mod, "probe", return_value=(False, "目录未挂载")),
        patch.object(mod.shutil, "which", return_value=None),
        patch.object(
            mod,
            "discover_external_runners",
            return_value={"gemini-app": SimpleNamespace(module=ga_mod, exclude_entries=())},
        ),
    ):
        rc_auto = mod.cmd_review(repo, [], staged=False, ai_mode="auto")
        assert rc_auto == 0
        out_auto = capsys.readouterr().out
        assert "Rail Review Bundle" in out_auto


def test_rail_init_agents_template_mentions_kanban_plan(tmp_path: Path) -> None:
    """[方案落盘契约] rail init 生成的 AGENTS.md 索引 kanban/PLAN.md 且不预建空壳 PLAN.md"""
    repo = tmp_path / "plan_template_app"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    (repo / "pyproject.toml").write_text("[project]\nname = 'demo'\n", encoding="utf-8")

    proc = subprocess.run(
        [str(BIN_RAIL), "--cwd", str(repo), "init"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr

    agents_text = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert "kanban/PLAN.md" in agents_text
    assert "kanban/BOARD.md" in agents_text
    assert not (repo / "kanban" / "PLAN.md").exists()
