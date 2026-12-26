import json
import subprocess

import pytest
from skills.prune.scripts import ablation_eval as ab
from skills.prune.scripts.prompt_audit import audit_repository, format_markdown


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ([False] * 5, [False] * 5, "INVESTIGATE"),
        ([True, False], [False, True], "KEEP"),
        ([True], [True], "CUT"),
        ([True], [False], "KEEP"),
        ([True], [], "INVESTIGATE"),
    ],
)
def test_paired_verdict(before, after, expected):
    def arm(outcomes):
        details = [dict(task_id=str(i), run=1, passed=ok) for i, ok in enumerate(outcomes)]
        return ab.ArmResult(
            "arm", sum(outcomes), len(outcomes), sum(outcomes) / max(1, len(outcomes)), 0, details
        )

    assert ab.decide_verdict(arm(before), arm(after)) == expected


def test_protected_section():
    for selection in ["SAFETY-LOCK", "never delete", "rule 2"]:
        with pytest.raises(ValueError, match="SAFETY-LOCK"):
            ab.remove_candidate_text("# [SAFETY-LOCK]\nnever delete\n## nested\nrule 2", selection)


def test_replay_and_cleanup(repo):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    base = git("rev-parse", "HEAD")
    (repo / "AGENTS.md").write_text("required\nredundant\n")
    (repo / "verify.sh").write_text("grep -q required AGENTS.md")
    git("add", ".")
    git("commit", "-m", "acceptance")
    path = repo / "tasks.json"
    path.write_text(
        json.dumps(
            [
                dict(
                    id="t",
                    prompt="test",
                    verify_cmd="sh verify.sh",
                    base_commit=base,
                    done_commit="HEAD",
                    test_files=["verify.sh"],
                    runs=2,
                )
            ]
        )
    )
    for rule, expected in [("required", "KEEP"), ("redundant", "CUT")]:
        result = ab.run_ablation(
            repo, tasks_file=path, prompt_file="AGENTS.md", remove_substring=rule, runner_cmd="true"
        )
        assert result["verdict"] == expected and result["baseline"]["passed"] == 2
        assert "redundant" in (repo / "AGENTS.md").read_text()
        assert git("worktree", "list", "--porcelain").count("worktree ") == 1


def test_audit_records_evidence(repo):
    (repo / "biome.json").write_text("{}")
    (repo / "tsconfig.json").write_text("{}")
    (repo / "kanban").mkdir()
    (repo / "kanban/BOARD.md").write_text("## Blocked\n- **\x60BUG-1\x60** [熔断] error\n## Done\n")
    (repo / "AGENTS.md").write_text(
        "- 请保持代码格式化统一并使用单引号和严格类型。"
        + "规则" * 40
        + "\n- \x60scripts/missing.py\x60\n"
        + "sample\n" * 32
    )
    report = audit_repository(repo)
    assert {"biome", "tsc"} <= set(report["configured_tools"])
    assert {
        "BLOAT_ROOT",
        "REDUNDANT_WITH_TOOL",
        "BROKEN_REF",
        "UNTAGGED_RULE",
        "BLOCKED_HOTSPOT",
    } <= {f["code"] for f in report["findings"]}
    assert "体检" in format_markdown(report)
