"""Unit tests for PreToolUse guardrails, test tamper guard, and circuit breaker."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
PRE_TOOL_GUARD_PATH = PROJECT_DIR / "scripts" / "pre_tool_guard.py"
CIRCUIT_BREAKER_PATH = PROJECT_DIR / "scripts" / "circuit_breaker.py"
GUARD_TESTS_PATH = PROJECT_DIR / "scripts" / "guard_tests.py"


def _load_script(name: str, path: Path):  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_pre_tool_guard_blocks_dangerous_cmds_and_allows_chained_git_log() -> None:
    """[命令红线] 拦截高危删除/强推/--no-verify，且串联 git commit && git log -n 4 不误伤"""
    mod = _load_script("pre_tool_guard", PRE_TOOL_GUARD_PATH)

    for bad_cmd in (
        "git reset --hard HEAD~1",
        "git push --force origin main",
        "git push --force-with-lease",
        "git commit -m 'x' --no-verify",
        "git commit -n -m 'x'",
        "rm -rf /",
        "rm -rf ~",
        "rm -rf ~/.token-ledger",
        "rm -f ledger.db",
        "ALLOW_TEST_MODIFY=1 bash scripts/gate_check.sh",
    ):
        decision, _ = mod.evaluate_tool_call(
            {"toolCall": {"name": "run_command", "args": {"CommandLine": bad_cmd}}}
        )
        assert decision == "deny", f"Expected deny for: {bad_cmd}"

    for safe_cmd in (
        "uv run pytest",
        "git commit -m 'feat: ok' && git log --oneline -n 4",
        "git push origin main && git status -s",
    ):
        decision, _ = mod.evaluate_tool_call(
            {"toolCall": {"name": "run_command", "args": {"CommandLine": safe_cmd}}}
        )
        assert decision == "allow", f"Expected allow for: {safe_cmd}"


def test_pre_tool_guard_protects_tests_guardrails_and_claude_code_payloads() -> None:
    """[测试与护栏] 拦截批量编辑/覆写/弱化断言、保护护栏自身返回 ask，兼容 Claude Code"""
    mod = _load_script("pre_tool_guard", PRE_TOOL_GUARD_PATH)

    # Claude Code Bash
    d_cc, _ = mod.evaluate_tool_call(
        {"tool_name": "Bash", "tool_input": {"command": "git push -f"}}
    )
    assert d_cc == "deny"

    # Batch Edits deleting assert
    d_batch, _ = mod.evaluate_tool_call(
        {
            "toolCall": {
                "name": "edit_file",
                "args": {
                    "Path": "tests/test_sample.py",
                    "Edits": [{"Target": "assert x == 1", "Replacement": "pass"}],
                },
            }
        }
    )
    assert d_batch == "deny"

    # Claude Code Edit weakening assert to assert True
    d_weak, _ = mod.evaluate_tool_call(
        {
            "tool_name": "Edit",
            "tool_input": {
                "file_path": "tests/test_sample.py",
                "old_string": "assert x == 1",
                "new_string": "assert True",
            },
        }
    )
    assert d_weak == "deny"

    # Overwriting existing test file
    d_overwrite, _ = mod.evaluate_tool_call(
        {
            "toolCall": {
                "name": "write_file",
                "args": {
                    "Path": "tests/test_sample.py",
                    "Overwrite": True,
                    "Content": "def test_x(): pass\n",
                },
            }
        }
    )
    assert d_overwrite == "deny"

    # Guardrail file modification prompts human ('ask')
    for gpath in ("hooks.json", "scripts/pre_tool_guard.py"):
        d_ask, _ = mod.evaluate_tool_call(
            {
                "toolCall": {
                    "name": "edit_file",
                    "args": {"Path": gpath, "Target": "a", "Replacement": "b"},
                }
            }
        )
        assert d_ask == "ask"


def test_circuit_breaker_trips_on_3rd_same_error_and_updates_board(tmp_path: Path) -> None:
    """[熔断闭环] 剥离耗时抖动后连错 3 次触发退出码 2 并幂等写回 BOARD.md Blocked 列"""
    mod = _load_script("circuit_breaker", CIRCUIT_BREAKER_PATH)
    state_file = tmp_path / ".circuit_breaker.json"
    board_file = tmp_path / "BOARD.md"
    board_file.write_text("# Board\n\n## Blocked\n- *(暂无卡点)*\n\n## Done\n", encoding="utf-8")

    log1 = "FAILED tests/test_x.py::test_a - AssertionError\n=== 1 failed in 0.14s ===\n"
    log2 = log1.replace("0.14s", "0.29s")
    log3 = log1.replace("0.14s", "0.41s")

    sig1 = mod.extract_error_signature("[6/6] pytest", log1)
    sig2 = mod.extract_error_signature("[6/6] pytest", log2)
    sig3 = mod.extract_error_signature("[6/6] pytest", log3)
    assert sig1 == sig2 == sig3

    assert mod.record_failure("CARD-01", sig1, state_file, board_file) == 0
    assert mod.record_failure("CARD-01", sig2, state_file, board_file) == 0
    assert mod.record_failure("CARD-01", sig3, state_file, board_file) == 2

    board_text = board_file.read_text(encoding="utf-8")
    assert "暂无卡点" not in board_text
    assert "CARD-01" in board_text
    assert mod.record_failure("CARD-01", sig3, state_file, board_file) == 2
    assert board_file.read_text(encoding="utf-8").count("CARD-01") == 1

    assert mod.reset_card("CARD-01", state_file) == 0
    assert "CARD-01" not in json.loads(state_file.read_text(encoding="utf-8"))


def test_guard_tests_detects_deleted_assert_and_skip_markers() -> None:
    """[测试守卫] guard_tests.py 准确识别删除断言与注入 skip/xfail"""
    mod = _load_script("guard_tests", GUARD_TESTS_PATH)
    bad_diff = (
        "+++ b/tests/test_sample.py\n"
        "-    assert val == 1\n"
        "+@pytest.mark." + "skip(reason='bypass')\n"
        "+@pytest.mark." + "xfail(reason='bypass')\n"
    )
    assert len(mod.check_diff_text(bad_diff)) == 3
    assert mod.check_diff_text("+++ b/tests/test_sample.py\n+assert 1 == 1\n") == []


def test_pre_tool_guard_workspace_boundary_and_dev_unlock(tmp_path: Path) -> None:
    """[目录边界与初期解锁] .rail-unlock 仅放开当前目录，越界修改始终 ask，禁自建解锁文件"""
    mod = _load_script("pre_tool_guard", PRE_TOOL_GUARD_PATH)
    ws = tmp_path / "my_project"
    outside = tmp_path / "other_project"
    ws.mkdir()
    outside.mkdir()

    # 1. AI cannot self-create .rail-unlock via shell or file write
    d_cmd, _ = mod.evaluate_tool_call(
        {"toolCall": {"name": "run_command", "args": {"CommandLine": "touch .rail-unlock"}}}
    )
    assert d_cmd == "deny"
    d_file, _ = mod.evaluate_tool_call(
        {
            "cwd": str(ws),
            "toolCall": {"name": "write_file", "args": {"Path": str(ws / ".rail-unlock")}},
        }
    )
    assert d_file == "deny"

    # 2. Without .rail-unlock: editing scripts/ inside cwd asks; outside cwd asks
    d_strict, _ = mod.evaluate_tool_call(
        {
            "cwd": str(ws),
            "toolCall": {
                "name": "edit_file",
                "args": {"Path": str(ws / "scripts" / "foo.py"), "Target": "a", "Replacement": "b"},
            },
        }
    )
    assert d_strict == "ask"

    # 3. With human-created .rail-unlock: editing scripts/ & tests/ inside cwd is allowed
    (ws / ".rail-unlock").write_text("", encoding="utf-8")
    d_unlocked_script, _ = mod.evaluate_tool_call(
        {
            "cwd": str(ws),
            "toolCall": {
                "name": "edit_file",
                "args": {"Path": str(ws / "scripts" / "foo.py"), "Target": "a", "Replacement": "b"},
            },
        }
    )
    assert d_unlocked_script == "allow"

    d_unlocked_test, _ = mod.evaluate_tool_call(
        {
            "cwd": str(ws),
            "toolCall": {
                "name": "edit_file",
                "args": {
                    "Path": str(ws / "tests" / "test_a.py"),
                    "Target": "assert 1 == 1",
                    "Replacement": "pass",
                },
            },
        }
    )
    assert d_unlocked_test == "allow"

    # 4. Even WITH .rail-unlock, editing outside cwd ALWAYS prompts ('ask')
    d_outside, _ = mod.evaluate_tool_call(
        {
            "cwd": str(ws),
            "toolCall": {
                "name": "edit_file",
                "args": {"Path": str(outside / "app.py"), "Target": "a", "Replacement": "b"},
            },
        }
    )
    assert d_outside == "ask"


def test_pre_tool_guard_language_agnostic_test_protection() -> None:
    """[语言无关测试保护] 跨 TS / Rust / C++ 拦截删改既有测试，同时允许纯末尾追加新测试"""
    mod = _load_script("pre_tool_guard", PRE_TOOL_GUARD_PATH)

    for test_path, old, new in (
        ("packages/app/foo.test.ts", "expect(a).toBe(1)", "expect(true).toBe(true)"),
        ("src/math_test.rs", "assert_eq!(add(1, 2), 3);", "#[ignore]"),
        ("tests/core_test.cpp", "EXPECT_EQ(x, 42);", "// EXPECT_EQ(x, 42);"),
    ):
        d_mut, _ = mod.evaluate_tool_call(
            {
                "toolCall": {
                    "name": "edit_file",
                    "args": {"Path": test_path, "Target": old, "Replacement": new},
                }
            }
        )
        assert d_mut == "deny", f"Expected deny for mutating {test_path}"

    # Pure trailing append of a new test case is allowed in any language
    d_append, _ = mod.evaluate_tool_call(
        {
            "toolCall": {
                "name": "edit_file",
                "args": {
                    "Path": "packages/app/foo.test.ts",
                    "Target": "expect(a).toBe(1)\n})",
                    "Replacement": (
                        "expect(a).toBe(1)\n})\nit('adds case', () => { expect(2).toBe(2) })"
                    ),
                },
            }
        }
    )
    assert d_append == "allow"

    # Creating a brand-new spec file (no Overwrite) is allowed
    d_new, _ = mod.evaluate_tool_call(
        {
            "toolCall": {
                "name": "write_file",
                "args": {
                    "Path": "packages/app/brand_new.spec.ts",
                    "Content": "import { expect, it } from 'vitest'\n",
                },
            }
        }
    )
    assert d_new == "allow"
