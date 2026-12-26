"""Guard existing tests against unauthorized assertion removal or skip injection.

Blocks AI agents from making failing tests pass by deleting assertions or adding
pytest skip/xfail markers without explicit human approval (ALLOW_TEST_MODIFY=1).
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

DELETED_ASSERT_RE = re.compile(r"^-\s*assert\b")
ADDED_SKIP_RE = re.compile(r"^\+.*(?:pytest\.mark\.skip|pytest\.skip|pytest\.mark\.xfail)")


def check_diff_text(diff_text: str) -> list[str]:
    """Return list of guardrail violations found in a unified git diff."""
    violations: list[str] = []
    current_file = "<unknown>"
    for line in diff_text.splitlines():
        if line.startswith(("+++ b/", "--- a/")):
            current_file = line[6:]
            continue
        if line.startswith(("---", "+++")):
            continue
        if DELETED_ASSERT_RE.match(line):
            violations.append(f"[{current_file}] 检测到删除既有断言: {line}")
        elif ADDED_SKIP_RE.match(line):
            violations.append(f"[{current_file}] 检测到新增跳过/xfail 标记: {line}")
    return violations


def run_git_diff(project_dir: Path) -> str:
    """Collect unstaged and staged diffs under tests/."""
    tests_dir = project_dir / "tests"
    diffs: list[str] = []
    for extra_args in ([], ["--cached"]):
        proc = subprocess.run(
            [
                "git",
                "diff",
                "--no-renames",
                "--no-ext-diff",
                "--unified=0",
                *extra_args,
                "--",
                str(tests_dir),
            ],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=True,
        )
        if proc.stdout:
            diffs.append(proc.stdout)
    return "\n".join(diffs)


def check_project(project_dir: Path) -> int:
    """Check git diff under tests/ in project_dir unless unlocked by human."""
    if (project_dir / ".rail-unlock").exists():
        print(
            "[guard_tests] 检测到人工解锁标记 .rail-unlock，"
            "跳过测试防篡改检查（完成后请及时 rm .rail-unlock）。"
        )
        return 0

    if os.environ.get("ALLOW_TEST_MODIFY") == "1":
        print("[guard_tests] ALLOW_TEST_MODIFY=1 已由人工授权，跳过篡改拦截。")
        return 0

    try:
        diff_text = run_git_diff(project_dir)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"[guard_tests] git diff failed: {exc}", file=sys.stderr)
        return 1
    violations = check_diff_text(diff_text)
    if violations:
        print("[GUARD-BLOCKED] 禁止未授权删改既有测试断言或跳过测试：", file=sys.stderr)
        for item in violations:
            print(f"  - {item}", file=sys.stderr)
        print(
            "如确需调整旧测试预期，请先征得人工同意并由人工显式授权。",
            file=sys.stderr,
        )
        return 1

    print("[guard_tests] OK: 未发现未授权的测试断言篡改。")
    return 0


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        sample_diff = (
            "+++ b/tests/test_sample.py\n"
            "-    assert value == 42\n"
            "+@pytest.mark.skip(reason='bypass')\n"
        )
        found = check_diff_text(sample_diff)
        if len(found) == 2:
            print("[guard_tests] self-test OK: 成功捕获 2 处测试篡改模拟行为。")
            return 0
        print(f"[guard_tests] self-test FAILED: {found}", file=sys.stderr)
        return 1

    project_dir = Path(__file__).resolve().parent.parent
    return check_project(project_dir)


if __name__ == "__main__":
    raise SystemExit(main())
