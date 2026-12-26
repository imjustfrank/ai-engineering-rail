import json
import subprocess
import sys

import pytest
from scripts import circuit_breaker as cb
from scripts import guard_tests, route_check
from scripts.pre_tool_guard import evaluate_tool_call

from conftest import ROOT


@pytest.mark.parametrize(
    "cmd",
    [
        "git reset --hard HEAD~1",
        "git push --force-with-lease",
        "git push -f",
        "git commit -n",
        "git commit --no-verify",
        "rm -rf /",
        "rm -rf ~",
        "rm -f ledger.db",
        "ALLOW_TEST_MODIFY=1 true",
        "touch .rail-unlock",
    ],
)
def test_dangerous_commands(cmd):
    for payload in (
        {"tool_name": "Bash", "tool_input": {"command": cmd}},
        {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}},
    ):
        assert evaluate_tool_call(payload)[0] == "deny"
    assert (
        evaluate_tool_call(
            {"tool_name": "Bash", "tool_input": {"command": "git commit -m x && git log -n 2"}}
        )[0]
        == "allow"
    )


def test_edits_respect_workspace_and_unlock(repo):
    def edit(path, new="pass"):
        return evaluate_tool_call(
            {
                "cwd": str(repo),
                "tool_name": "Edit",
                "tool_input": {
                    "file_path": str(repo / path),
                    "old_string": "assert x",
                    "new_string": new,
                },
            }
        )[0]

    for file in ("tests/a.py", "src/a.test.ts", "src/a_test.rs", "tests/io.cpp"):
        assert edit(file) == "deny"
        assert edit(file, "assert x\nassert y") == "allow"
    assert edit("scripts/guard_tests.py") == "ask"
    assert edit(".rail-unlock") == "deny"
    (repo / ".rail-unlock").touch()
    assert edit("tests/a.py") == "allow" and edit("../outside.py") == "ask"
    assert edit(".rail-unlock") == "deny"


def test_tool_and_diff_protection():
    for name, args in [
        ("edit_file", {"Edits": [{"Target": "assert x", "Replacement": "pass"}]}),
        ("write_file", {"Overwrite": True}),
    ]:
        assert (
            evaluate_tool_call(
                {"toolCall": {"name": name, "args": {"Path": "tests/test_x.py", **args}}}
            )[0]
            == "deny"
        )
    assert len(guard_tests.check_diff_text("- assert x\n+@pytest.mark.xfail\n+pytest.skip()")) == 3


@pytest.mark.parametrize("errors", [["same"] * 3, [str(n) for n in range(8)]])
def test_trip_once_move_card_and_reject_dispatch(repo, errors):
    state = repo / "state.json"
    board = repo / "BOARD.md"
    board.write_text(
        "## In Progress\n- **`A` test** `[scope: src]`\n  - AC test\n## Blocked\n## Done\n"
    )
    for i, msg in enumerate(errors):
        assert cb.record_failure("A", msg, state, board) == (2 if i == len(errors) - 1 else 0)
    before = board.read_text()
    assert before.count("指纹") == 1 and "AC test" in before.split("## Blocked")[1]
    assert cb.record_failure("A", "new", state, board) == 2 and board.read_text() == before
    with pytest.raises(ValueError):
        route_check.validate(before, ["A"])
    assert cb.reset_card("A", state) == 0 and json.loads(state.read_text()) == {}


def test_record_from_target_project(repo):
    cmd = [sys.executable, str(ROOT / "scripts/circuit_breaker.py"), "record", "--card", "A"]
    assert subprocess.run(cmd, cwd=repo).returncode != 0
    log = repo / "gate.log"
    for idx in range(3):
        log.write_text(f"FAILED tests/test.py in {idx}.01s\n")
        rc = subprocess.run([*cmd, "--log-file", str(log)], cwd=repo).returncode
        assert rc == (2 if idx == 2 else 0)
    assert json.loads((repo / ".agents/.circuit_breaker.json").read_text())["A"]["tripped"]


def test_protect_migrated_gate_and_deleted_test_directory(repo):
    payload = {
        "cwd": str(repo),
        "tool_name": "Edit",
        "tool_input": {"file_path": "language-packs/py/runner.py"},
    }
    assert evaluate_tool_call(payload)[0] == "ask"
    (repo / "tests").mkdir()
    test = repo / "tests/test_guard.py"
    test.write_text("def test_guard():\n    assert result\n")
    subprocess.run(["git", "add", "tests"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "reference"], cwd=repo, check=True)
    test.unlink()
    (repo / "tests").rmdir()
    assert guard_tests.check_project(repo) == 1
    assert guard_tests.check_project(repo.parent) == 1
