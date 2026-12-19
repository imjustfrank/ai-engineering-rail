"""End-to-end tests for multi-platform install.sh (Antigravity, Claude Code, Codex)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
INSTALL_SH = PROJECT_DIR / "scripts" / "install.sh"


def test_install_and_uninstall_all_three_platforms_in_isolated_home(tmp_path: Path) -> None:
    """[三端安装] 在隔离 HOME 中实跑 install.sh --target all 与 --uninstall 完整还原"""
    fake_home = tmp_path / "home"
    claude_dir = fake_home / ".claude"
    codex_dir = fake_home / ".codex"
    claude_dir.mkdir(parents=True)
    codex_dir.mkdir(parents=True)

    # Seed existing user configs to verify non-destructive merge & backup
    settings_path = claude_dir / "settings.json"
    settings_path.write_text(
        json.dumps({"model": "sonnet", "hooks": {"Stop": [{"hooks": []}]}}),
        encoding="utf-8",
    )
    codex_agents = codex_dir / "AGENTS.md"
    codex_agents.write_text("# My Existing Codex Rules\n\nKeep me intact.\n", encoding="utf-8")

    env = {**os.environ, "HOME": str(fake_home)}

    proc_in = subprocess.run(
        ["bash", str(INSTALL_SH), "--target", "all"],
        cwd=PROJECT_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_in.returncode == 0, proc_in.stderr

    # 1. Antigravity symlink
    ag_link = fake_home / ".gemini" / "config" / "plugins" / "ai-engineering-rail"
    assert ag_link.is_symlink()
    assert ag_link.resolve() == PROJECT_DIR.resolve()

    # 2. Claude Code skills + PreToolUse hook + .bak backup
    assert (claude_dir / "skills" / "rail-prune").is_symlink()
    assert (claude_dir / "skills" / "rail-cpp-review").is_symlink()
    assert settings_path.with_suffix(".json.bak").exists()
    settings_data = json.loads(settings_path.read_text(encoding="utf-8"))
    assert settings_data["model"] == "sonnet"
    assert "Stop" in settings_data["hooks"]
    assert len(settings_data["hooks"]["PreToolUse"]) == 1
    assert "pre_tool_guard.py" in settings_data["hooks"]["PreToolUse"][0]["hooks"][0]["command"]

    # 3. Codex skills + marker block in AGENTS.md preserving user text
    assert (codex_dir / "skills" / "rail-commit").is_symlink()
    assert (codex_dir / "skills" / "rail-ts-review").is_symlink()
    codex_text = codex_agents.read_text(encoding="utf-8")
    assert "Keep me intact." in codex_text
    assert "<!-- ai-engineering-rail:start -->" in codex_text
    assert "<!-- ai-engineering-rail:end -->" in codex_text

    # 4. User-level routing.yml initialized without clobbering existing edits
    routing_cfg = fake_home / ".config" / "ai-engineering-rail" / "routing.yml"
    assert routing_cfg.exists()
    assert "profiles:" in routing_cfg.read_text(encoding="utf-8")
    routing_cfg.write_text(
        routing_cfg.read_text(encoding="utf-8") + "\n# user custom comment\n",
        encoding="utf-8",
    )

    # Re-installing must be idempotent (no duplicate hooks or marker blocks)
    proc_again = subprocess.run(
        ["bash", str(INSTALL_SH), "--target", "all"],
        cwd=PROJECT_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_again.returncode == 0
    assert "# user custom comment" in routing_cfg.read_text(encoding="utf-8")
    settings_again = json.loads(settings_path.read_text(encoding="utf-8"))
    assert len(settings_again["hooks"]["PreToolUse"]) == 1
    assert codex_agents.read_text(encoding="utf-8").count("<!-- ai-engineering-rail:start -->") == 1

    # Uninstall must cleanly remove symlinks, hook entry, and marker block
    proc_out = subprocess.run(
        ["bash", str(INSTALL_SH), "--target", "all", "--uninstall"],
        cwd=PROJECT_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_out.returncode == 0, proc_out.stderr
    assert not ag_link.exists() and not ag_link.is_symlink()
    assert not (claude_dir / "skills" / "rail-prune").exists()
    assert not (codex_dir / "skills" / "rail-commit").exists()

    settings_after = json.loads(settings_path.read_text(encoding="utf-8"))
    assert settings_after["model"] == "sonnet"
    assert settings_after["hooks"]["PreToolUse"] == []

    codex_after = codex_agents.read_text(encoding="utf-8")
    assert "Keep me intact." in codex_after
    assert "<!-- ai-engineering-rail:start -->" not in codex_after


def test_install_defaults_to_all_and_supports_piped_curl_mode(tmp_path: Path) -> None:
    """[默认与远程安装] 无参数默认安装三端，且支持管道模式（模拟 curl | bash）自动克隆安装"""
    fake_home = tmp_path / "piped_home"
    fake_home.mkdir()
    env = {
        **os.environ,
        "HOME": str(fake_home),
        "RAIL_REPO_URL": f"file://{PROJECT_DIR}",
    }
    script_text = INSTALL_SH.read_text(encoding="utf-8")

    # Simulate `curl ... | bash` (stdin pipe, no --target -> defaults to all)
    proc = subprocess.run(
        ["bash"],
        input=script_text,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr

    cloned_home = fake_home / ".ai-engineering-rail"
    assert (cloned_home / "plugin.json").exists()
    assert (fake_home / ".gemini" / "config" / "plugins" / "ai-engineering-rail").is_symlink()
    assert (fake_home / ".claude" / "skills" / "rail-commit").is_symlink()
    assert (fake_home / ".codex" / "skills" / "rail-prune").is_symlink()

    # Simulate `curl ... | bash -s -- --uninstall`
    proc_un = subprocess.run(
        ["bash", "-s", "--", "--uninstall"],
        input=script_text,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_un.returncode == 0, proc_un.stderr
    assert not (fake_home / ".gemini" / "config" / "plugins" / "ai-engineering-rail").is_symlink()
    assert not (fake_home / ".claude" / "skills" / "rail-commit").is_symlink()
    assert not (fake_home / ".codex" / "skills" / "rail-prune").is_symlink()
