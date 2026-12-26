"""Exercise real toolchains. Introduce defects only in disposable copies."""

import shutil
import subprocess

from scripts import rail_cli

from conftest import ROOT


def copy_demo(tmp_path, language):
    source = ROOT / "examples" / f"{language}-smoke-demo"
    path = tmp_path / language
    shutil.copytree(
        source, path, ignore=shutil.ignore_patterns("build", "node_modules", ".agents", ".git")
    )
    if language == "ts":
        modules = source / "node_modules"
        assert modules.is_dir(), "Run npm ci --prefix examples/ts-smoke-demo before pytest"
        (path / "node_modules").symlink_to(modules, target_is_directory=True)
    return path


def gate(path, *, failure=None):
    run = subprocess.run(
        ["bash", str(ROOT / "bin/rail"), "--cwd", str(path), "check"],
        capture_output=True,
        text=True,
    )
    log = run.stdout + run.stderr
    if failure is None:
        assert run.returncode == 0, log
        assert "必查项已通过" in log
    else:
        assert run.returncode != 0 and failure in log, log
    return log


def test_cpp_boundary_failure_and_recovery(tmp_path):
    path = copy_demo(tmp_path, "cpp")
    header = path / "src/task_queue.hpp"
    original = header.read_text()
    assert "[cpp][test] OK" in gate(path)
    # Some generators compare mtimes at second granularity. Never reuse a test
    # binary across clean, deliberately broken, and restored source snapshots.
    (path / "build").rename(tmp_path / "baseline-build")
    header.write_text(original.replace(">= capacity_", "> capacity_"))
    gate(path, failure="zero capacity")
    (path / "build").rename(tmp_path / "defect-build")
    header.write_text(original)
    gate(path)


def test_ts_type_and_runtime_failures(tmp_path):
    path = copy_demo(tmp_path, "ts")
    source = path / "src/task.ts"
    original = source.read_text()
    assert "typecheck" in gate(path)
    source.write_text(original.replace("return 'blocked'", "return 'unknown'"))
    gate(path, failure="TS2322")
    source.write_text(original.replace("return 'blocked'", "return 'todo'"))
    gate(path, failure="requires an explicit reset")
    source.write_text(original)
    gate(path)


def test_mixed_review(repo):
    for marker in ("package.json", "tsconfig.json", "pyproject.toml"):
        (repo / marker).touch()
    (repo / "work.ts").write_text("export const count = 0\n")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True)
    (repo / "api.py").write_text("limit = 4\n")
    subprocess.run(["git", "add", "api.py"], cwd=repo, check=True)
    (repo / "work.ts").write_text("export const count = 1\n")
    packs = rail_cli.resolve_target_packs(repo, rail_cli.discover_language_packs())
    for staged in [True, False]:
        scope = rail_cli.collect_changes(repo, staged=staged)
        report = rail_cli.build_review_bundle(repo, packs, scope)
        assert "### py" in report and "limit = 4" in report
        assert ("### ts" in report) == (not staged)
        assert ("count = 1" in report) == (not staged)


def test_python_gate_and_staged_bundle(repo):
    (repo / "pyproject.toml").write_text("[tool.ruff]\nline-length=100\n")
    (repo / "tests").mkdir()
    (repo / "tests/test_example.py").write_text("def test_value():\n    assert 6 * 7 == 42\n")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    run = subprocess.run(
        ["bash", str(ROOT / "bin/rail"), "--cwd", str(repo), "review", "--staged"],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "1 passed" in run.stdout and "### py" in run.stdout
    assert "Semantic review pending" in run.stdout
