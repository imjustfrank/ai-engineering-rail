import subprocess
import sys

from scripts import rail_cli as cli

from conftest import ROOT


def test_no_external_runner(repo, monkeypatch):
    sentinel = repo / "unexpected"
    for exe in ("claude", "codex", "gemini-app-run"):
        fake = repo.parent / exe
        fake.write_text(f'#!/bin/sh\ntouch "{sentinel}"\n')
        fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(repo.parent) + ":/usr/bin:/bin")
    for flag in ("--ai", "--model"):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/rail_cli.py"), "review", flag, "auto"],
            cwd=repo,
            text=True,
            capture_output=True,
        )
        assert result.returncode != 0 and "v0.8" in result.stderr
    monkeypatch.setattr(cli, "cmd_check", lambda *args: 0)
    (repo / "source.py").write_text("x=1")
    subprocess.run(["git", "add", "source.py"], cwd=repo, check=True)
    assert cli.cmd_review(repo, [], staged=False) == 0
    assert not sentinel.exists()


def test_language_scope_matches_actual_diff(repo):
    packs = list(cli.discover_language_packs().values())
    for paths, expected in [
        (("a.py",), ["py"]),
        (("a.ts", "b.py"), ["py", "ts"]),
        (("Makefile",), ["cpp", "py", "ts"]),
    ]:
        scope = cli.ReviewScope(paths, (), "change", False)
        bundle = cli.build_review_bundle(repo, packs, scope)
        assert [p.lang for p in packs if f"### {p.lang}\n" in bundle] == expected
        assert "Semantic review pending" in bundle and "name: rail-" not in bundle


def test_partial_and_nested_changes(repo):
    root = repo / "app"
    root.mkdir()
    a = root / "a.py"
    a.write_text("staged\n")
    (repo / "outside.py").write_text("secret")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    a.write_text("working\n")
    (root / "new.env").write_text("must-never-be-embedded")
    all_changes = cli.collect_changes(root, staged=False)
    assert all_changes.paths == ("a.py",) and all_changes.untracked == ("new.env",)
    assert "+working" in all_changes.diff and "+staged" in all_changes.diff
    assert "secret" not in all_changes.diff and "must-never" not in all_changes.diff
    index = cli.collect_changes(root, staged=True)
    assert not index.untracked and "+working" not in index.diff


def test_failure_and_truncation(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(cli, "cmd_check", lambda *args: 7)
    assert cli.cmd_review(repo, [], staged=False) == 7
    monkeypatch.setattr(cli, "cmd_check", lambda *args: 0)
    assert cli.cmd_review(tmp_path, [], staged=False) == 1
    (repo / "huge").write_text("x" * 25000)
    subprocess.run(["git", "add", "huge"], cwd=repo, check=True)
    assert cli.cmd_review(repo, [], staged=False) == 2
    out = capsys.readouterr().out
    assert "INCOMPLETE" in out and "truncated" in out
