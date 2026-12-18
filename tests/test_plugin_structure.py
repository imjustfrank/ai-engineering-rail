"""End-to-end validation tests for ai-engineering-rail plugin structure and hooks."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
VALIDATOR_PATH = PROJECT_DIR / "scripts" / "validate_plugin.py"


def _load_script(name: str, path: Path):  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_plugin_bundle_passes_static_validator() -> None:
    """[插件结构] plugin.json、hooks.json、rules 预算与全部 6 个 SKILL.md 100% 校验通过"""
    mod = _load_script("validate_plugin", VALIDATOR_PATH)
    errors = mod.validate_plugin(PROJECT_DIR)
    assert errors == []


def test_hooks_json_pre_tool_guard_e2e_from_plugin_root() -> None:
    """[Hook 端到端] 从插件根目录实跑 hooks.json 命令，硬拦截高危命令而非 fail-open"""
    hooks_cfg = json.loads((PROJECT_DIR / "hooks.json").read_text(encoding="utf-8"))
    cmd = hooks_cfg["ai-engineering-rail-pre-tool-guard"]["PreToolUse"][0]["hooks"][0]["command"]

    deny_payload = json.dumps(
        {"toolCall": {"name": "run_command", "args": {"CommandLine": "git reset --hard HEAD~1"}}}
    )
    proc_deny = subprocess.run(
        cmd,
        shell=True,
        cwd=PROJECT_DIR,
        input=deny_payload,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_deny.returncode == 0
    assert json.loads(proc_deny.stdout)["decision"] == "deny"

    allow_payload = json.dumps(
        {
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": "git commit -m 'ok' && git log --oneline -n 4"},
            }
        }
    )
    proc_allow = subprocess.run(
        cmd,
        shell=True,
        cwd=PROJECT_DIR,
        input=allow_payload,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_allow.returncode == 0
    assert json.loads(proc_allow.stdout)["decision"] == "allow"


def test_all_expected_skills_and_cpp_resources_exist() -> None:
    """[技能完整] 6 大核心按需技能与 C++ 默认 clang-format/clang-tidy 模板齐全"""
    expected = {"init", "commit", "review", "cpp-review", "run", "prune"}
    found = {p.parent.name for p in (PROJECT_DIR / "skills").glob("*/SKILL.md")}
    assert expected.issubset(found)
    assert (PROJECT_DIR / "skills" / "cpp-review" / "resources" / ".clang-format").exists()
    assert (PROJECT_DIR / "skills" / "cpp-review" / "resources" / ".clang-tidy").exists()
