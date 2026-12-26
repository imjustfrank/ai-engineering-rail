"""Isolated git-worktree A/B ablation evaluator for project Prompt rules.

Runs a mini benchmark task set twice in clean, disposable git worktrees:
- Baseline: original prompt file intact.
- Candidate: specified non-[SAFETY-LOCK] lines removed from the prompt file.

Never modifies the main working tree; always cleans up temporary worktrees.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    prompt: str
    verify_cmd: str
    base_commit: str = "HEAD"
    done_commit: str = ""
    test_files: tuple[str, ...] = ()
    runs: int = 1


@dataclass(frozen=True)
class ArmResult:
    arm: str
    passed: int
    total: int
    pass_rate: float
    duration_sec: float
    details: list[dict[str, Any]]


def load_tasks(tasks_file: Path) -> list[TaskSpec]:
    """Load ablation benchmark tasks from JSON file."""
    raw = json.loads(tasks_file.read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else raw.get("tasks", [])
    tasks: list[TaskSpec] = []
    for item in items:
        raw_test_files = item.get("test_files") or []
        if isinstance(raw_test_files, str):
            test_files = tuple(f.strip() for f in raw_test_files.split(",") if f.strip())
        else:
            test_files = tuple(str(f).strip() for f in raw_test_files if str(f).strip())
        runs = int(item.get("runs", 1))
        if runs < 1:
            raise ValueError(f"任务 {item['id']!r} 的 runs 必须 >= 1")
        tasks.append(
            TaskSpec(
                task_id=str(item["id"]),
                prompt=str(item["prompt"]),
                verify_cmd=str(item["verify_cmd"]),
                base_commit=str(item.get("base_commit") or "HEAD").strip() or "HEAD",
                done_commit=str(item.get("done_commit") or "").strip(),
                test_files=test_files,
                runs=runs,
            )
        )
    if not tasks:
        raise ValueError(f"任务集为空: {tasks_file}")
    return tasks


def remove_candidate_text(content: str, remove_substring: str) -> str:
    """Remove a candidate rule substring unless it carries [SAFETY-LOCK]."""
    if "[SAFETY-LOCK]" in remove_substring:
        raise ValueError("禁止消融包含 [SAFETY-LOCK] 的安全红线规则")
    if not remove_substring.strip() or remove_substring not in content:
        raise ValueError(f"在目标规则文件中未找到待消融片段: {remove_substring!r}")
    start = content.index(remove_substring)
    end = start + len(remove_substring)
    section_level = 0
    offset = 0
    for line in content.splitlines(keepends=True):
        header = re.match(r"^(#+) ", line)
        if header and len(header[1]) <= section_level:
            section_level = 0
        locked = "[SAFETY-LOCK]" in line
        if locked and header:
            section_level = len(header[1])
        if (locked or section_level) and offset < end and offset + len(line) > start:
            raise ValueError("Protected [SAFETY-LOCK] section")
        offset += len(line)
    return content.replace(remove_substring, "", 1)


def decide_verdict(baseline: ArmResult, candidate: ArmResult) -> str:
    """Return KEEP / CUT / INVESTIGATE based on objective pass-rate comparison."""

    def results(arm: ArmResult) -> dict[tuple[str, int], bool]:
        return {(row["task_id"], row["run"]): row["passed"] for row in arm.details}

    prior, current = results(baseline), results(candidate)
    if (
        not prior
        or prior.keys() != current.keys()
        or len(prior) != baseline.total
        or len(current) != candidate.total
    ):
        return "INVESTIGATE"
    if any(
        row.get("test_checkout_rc") or row.get("runner_rc")
        for row in baseline.details + candidate.details
    ):
        return "INVESTIGATE"
    if any(ok and not current[key] for key, ok in prior.items()):
        return "KEEP"
    if not any(prior.values()) or not all(current.values()):
        return "INVESTIGATE"
    return "CUT"


def _run_arm_in_worktree(
    repo_dir: Path,
    arm: str,
    tasks: list[TaskSpec],
    runner_cmd: str,
    *,
    prompt_rel: str | None = None,
    remove_substring: str | None = None,
) -> ArmResult:
    prompt_content: str | None = None
    if prompt_rel:
        current_prompt = (repo_dir / prompt_rel).read_text(encoding="utf-8")
        if remove_substring:
            prompt_content = remove_candidate_text(current_prompt, remove_substring)
        else:
            prompt_content = current_prompt

    t0 = time.monotonic()
    passed = 0
    details: list[dict[str, Any]] = []

    for task in tasks:
        for run_idx in range(1, task.runs + 1):
            with tempfile.TemporaryDirectory(prefix=f"rail-ablation-{arm}-") as tmp_dir:
                wt_path = Path(tmp_dir) / "wt"
                add_proc = subprocess.run(
                    ["git", "worktree", "add", "--detach", str(wt_path), task.base_commit],
                    cwd=repo_dir,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if add_proc.returncode != 0:
                    raise RuntimeError(
                        f"创建隔离 worktree 失败 ({task.base_commit}): {add_proc.stderr.strip()}"
                    )

                try:
                    if prompt_rel and prompt_content is not None:
                        target_file = wt_path / prompt_rel
                        if not target_file.resolve().is_relative_to(wt_path.resolve()):
                            raise ValueError("Prompt symlink escapes worktree")
                        target_file.parent.mkdir(parents=True, exist_ok=True)
                        target_file.write_text(prompt_content, encoding="utf-8")

                    cmd = runner_cmd.format(
                        prompt=shlex.quote(task.prompt),
                        task_id=shlex.quote(task.task_id),
                        workdir=shlex.quote(str(wt_path)),
                    )
                    run_proc = subprocess.run(
                        cmd,
                        shell=True,
                        cwd=wt_path,
                        capture_output=True,
                        text=True,
                        check=False,
                    )

                    test_checkout_rc = 0
                    if task.done_commit and task.test_files:
                        co_proc = subprocess.run(
                            ["git", "checkout", task.done_commit, "--", *task.test_files],
                            cwd=wt_path,
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        test_checkout_rc = co_proc.returncode

                    verify_proc = subprocess.run(
                        task.verify_cmd,
                        shell=True,
                        cwd=wt_path,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    ok = (
                        run_proc.returncode == 0
                        and test_checkout_rc == 0
                        and verify_proc.returncode == 0
                    )
                    if ok:
                        passed += 1
                    details.append(
                        {
                            "task_id": task.task_id,
                            "run": run_idx,
                            "base_commit": task.base_commit,
                            "passed": ok,
                            "runner_rc": run_proc.returncode,
                            "test_checkout_rc": test_checkout_rc,
                            "verify_rc": verify_proc.returncode,
                        }
                    )
                finally:
                    subprocess.run(
                        ["git", "worktree", "remove", "--force", str(wt_path)],
                        cwd=repo_dir,
                        capture_output=True,
                        text=True,
                        check=False,
                    )

    elapsed = round(time.monotonic() - t0, 3)
    total = len(details)
    return ArmResult(
        arm=arm,
        passed=passed,
        total=total,
        pass_rate=round(passed / total, 4) if total else 0.0,
        duration_sec=elapsed,
        details=details,
    )


def run_ablation(
    repo_dir: Path,
    *,
    tasks_file: Path,
    prompt_file: str,
    remove_substring: str,
    runner_cmd: str,
) -> dict[str, Any]:
    """Execute Baseline vs Candidate ablation in isolated git worktrees."""
    repo_dir = repo_dir.resolve()
    if Path(prompt_file).is_absolute() or ".." in Path(prompt_file).parts:
        raise ValueError("Prompt must be inside the worktree")

    def pin(ref: str) -> str:
        return subprocess.check_output(
            ["git", "rev-parse", "--verify", "--end-of-options", ref + "^{commit}"],
            cwd=repo_dir,
            text=True,
        ).strip()

    # Resolve HEAD before entering the detached base worktree.
    tasks = [
        replace(
            t,
            base_commit=pin(t.base_commit),
            done_commit=pin(t.done_commit) if t.done_commit else "",
        )
        for t in load_tasks(tasks_file)
    ]
    baseline = _run_arm_in_worktree(
        repo_dir,
        "baseline",
        tasks,
        runner_cmd,
        prompt_rel=prompt_file,
    )
    candidate = _run_arm_in_worktree(
        repo_dir,
        "candidate",
        tasks,
        runner_cmd,
        prompt_rel=prompt_file,
        remove_substring=remove_substring,
    )
    verdict = decide_verdict(baseline, candidate)
    return {
        "repo": str(repo_dir),
        "prompt_file": prompt_file,
        "removed_bytes": len(remove_substring.encode("utf-8")),
        "verdict": verdict,
        "baseline": asdict(baseline),
        "candidate": asdict(candidate),
    }


def format_markdown(result: dict[str, Any]) -> str:
    """Format ablation comparison as concise Markdown report."""
    b = result["baseline"]
    c = result["candidate"]
    lines = [
        f"# Prompt 消融评测报告 (`{result['prompt_file']}`)",
        "",
        f"- **结论建议**：`{result['verdict']}`（删减 `{result['removed_bytes']}` bytes）",
        f"- **Baseline（保留原规则）**：{b['passed']}/{b['total']} "
        f"({b['pass_rate'] * 100:.1f}%) · {b['duration_sec']}s",
        f"- **Candidate（删减后）**：{c['passed']}/{c['total']} "
        f"({c['pass_rate'] * 100:.1f}%) · {c['duration_sec']}s",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Isolated git-worktree Prompt ablation runner")
    parser.add_argument("--repo", type=Path, default=Path("."), help="Target Git repository")
    parser.add_argument("--tasks", type=Path, required=True, help="Path to tasks JSON file")
    parser.add_argument("--prompt-file", required=True, help="Relative path to prompt file")
    parser.add_argument("--remove-text", required=True, help="Exact rule text to ablate")
    parser.add_argument(
        "--runner-cmd",
        required=True,
        help="Agent CLI command template, e.g. 'claude -p {prompt}' or 'codex exec {prompt}'",
    )
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    result = run_ablation(
        args.repo,
        tasks_file=args.tasks,
        prompt_file=args.prompt_file,
        remove_substring=args.remove_text,
        runner_cmd=args.runner_cmd,
    )
    if args.as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(format_markdown(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
