import json
import os
import subprocess

from conftest import ROOT

INSTALL = ROOT / "scripts/install.sh"
SKILLS = {"rail-" + name for name in ("run", "commit", "review", "prune", "init")}


def install(home, *args):
    return subprocess.run(
        ["bash", str(INSTALL), *args],
        env={**os.environ, "HOME": str(home)},
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def test_fresh_upgrade_reinstall_and_uninstall(tmp_path):
    home = tmp_path / "home with space"
    settings = home / ".claude/settings.json"
    foreign = {"hooks": [{"command": "other/pre_tool_guard.py"}]}
    settings.parent.mkdir(parents=True)
    settings.write_text(json.dumps({"model": "custom", "hooks": {"PreToolUse": [foreign]}}))
    agents = home / ".codex/AGENTS.md"
    agents.parent.mkdir()
    agents.write_text("My own rules\n")
    cfg = home / ".config/ai-engineering-rail/routing.yml"
    cli = home / ".local/bin/rail"
    plugin = home / ".gemini/config/plugins/ai-engineering-rail"
    install(home)
    assert not cfg.exists() and cli.resolve() == ROOT / "bin/rail"
    assert plugin.resolve() == ROOT
    for client in (".claude", ".codex"):
        assert {f.name for f in (home / client / "skills").iterdir() if f.is_symlink()} == SKILLS
    old = home / ".codex/skills/rail-ts-review"
    old.symlink_to(ROOT / "skills/ts-review")
    external = home / ".claude/skills/rail-cpp-review"
    external.symlink_to(home / "elsewhere")
    cfg.parent.mkdir(parents=True)
    cfg.write_bytes(b"legacy: [\xff")
    assert "routing.yml" in install(home)
    install(home)
    assert not old.is_symlink() and external.is_symlink()
    assert agents.read_text().count("ai-engineering-rail:start") == 1
    assert len(json.loads(settings.read_text())["hooks"]["PreToolUse"]) == 2
    install(home, "--uninstall")
    assert cfg.read_bytes() == b"legacy: [\xff"
    assert external.is_symlink() and not plugin.is_symlink() and not cli.is_symlink()
    assert agents.read_text() == "My own rules\n"
    assert json.loads(settings.read_text()) == {
        "model": "custom",
        "hooks": {"PreToolUse": [foreign]},
    }
    assert not (home / ".codex/skills/rail-init").is_symlink()


def test_piped_installer_local_checkout(tmp_path):
    env = {**os.environ, "HOME": str(tmp_path), "RAIL_HOME": str(tmp_path / "local")}
    (tmp_path / "local").mkdir()
    for path in ("bin", "rules", "skills"):
        (tmp_path / "local" / path).symlink_to(ROOT / path)
    for args in [[], ["--uninstall"]]:
        subprocess.run(
            ["bash", "-s", "--", "--target", "codex", *args],
            input=INSTALL.read_text(),
            env=env,
            text=True,
            check=True,
        )
        assert (tmp_path / ".codex/skills/rail-review").is_symlink() == (not args)
        assert not (tmp_path / ".claude").exists()
