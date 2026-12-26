import subprocess

import pytest
from scripts import rail_cli as cli


def test_independent_packs(repo):
    packs = cli.discover_language_packs()
    assert set(packs) == {"cpp", "ts", "py"}
    for pack in packs.values():
        assert pack.checklist.is_file() and "name: rail-" not in pack.checklist.read_text()
        for file in pack.module.IDE_RULE_FILES:
            assert (pack.resources_dir / file).is_file()
    (repo / "tsconfig.json").write_text("{}")
    (repo / "package.json").write_text("{}")
    (repo / "pyproject.toml").touch()
    selected = cli.resolve_target_packs(repo, packs)
    assert [p.lang for p in selected] == ["py", "ts"]
    assert cli.resolve_target_packs(repo, packs, "python,py") == [packs["py"]]
    with pytest.raises(ValueError):
        cli.resolve_target_packs(repo, packs, "unknown")
    assert cli.cmd_init(repo, selected) == 0
    assert "rail $@" in (repo / "Makefile").read_text()
    assert "kanban/PLAN.md" in (repo / "AGENTS.md").read_text()
    assert not (repo / "kanban/PLAN.md").exists()
    assert (repo / "biome.json").is_symlink() and (repo / "ruff.toml").is_symlink()
    assert "biome.json" not in subprocess.check_output(
        ["git", "status", "--short"], cwd=repo, text=True
    )
    assert ".rail-unlock" in (repo / ".git/info/exclude").read_text()
    assert ".gemini-task" not in (repo / ".git/info/exclude").read_text()


def test_init_respects_user_files(repo):
    cpp = cli.discover_language_packs()["cpp"]
    (repo / "AGENTS.md").write_text("keep")
    (repo / ".clang-format").write_text("user")
    (repo / ".clang-tidy").symlink_to("my-config")
    for _ in range(2):
        assert cli.cmd_init(repo, [cpp]) == 0
        assert (repo / "AGENTS.md").read_text() == "keep"
        assert (repo / ".clang-format").read_text() == "user"
        assert (repo / ".clang-tidy").readlink().name == "my-config"


@pytest.mark.parametrize(
    ("lang", "file", "line"),
    [
        ("py", "test_job.py", "assert ok"),
        ("cpp", "job_test.cpp", "assert(ok);"),
        ("ts", "job.test.ts", "expect(ok).toBe(true)"),
    ],
)
def test_real_guard_catches_deletion_in_nested_repos(repo, lang, file, line):
    root = repo / "nested"
    (root / "tests").mkdir(parents=True)
    target = root / "tests" / file
    target.write_text(line + "\n")
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "original"], cwd=root, check=True)
    pack = cli.discover_language_packs()[lang]
    assert cli.guard_tests(root, [pack])
    original = target.read_text()
    target.unlink()
    assert not cli.guard_tests(root, [pack])
    subprocess.run(["git", "add", "-u"], cwd=root, check=True)
    target.write_text(original)
    assert not cli.guard_tests(root, [pack])
    (root / ".rail-unlock").touch()
    assert cli.guard_tests(root, [pack])


def test_typescript_missing_checks_block(repo, monkeypatch):
    ts = cli.discover_language_packs()["ts"]
    monkeypatch.setattr(ts.module, "_resolve_tool", lambda *args: None)
    assert cli.cmd_check(repo, [ts]) != 0


def test_nested_cpp_demo_is_not_a_root_target(repo):
    (repo / "pyproject.toml").touch()
    (repo / "examples/cpp/src").mkdir(parents=True)
    (repo / "examples/cpp/src/task.cpp").touch()
    packs = cli.discover_language_packs()
    assert [p.lang for p in cli.resolve_target_packs(repo, packs)] == ["py"]
    assert packs["cpp"].module.detect(repo / "examples/cpp")
