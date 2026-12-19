"""Unit and E2E tests for skills/prune/scripts/prompt_audit.py and ablation_eval.py."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).resolve().parent.parent
AUDIT_PATH = PROJECT_DIR / "skills" / "prune" / "scripts" / "prompt_audit.py"
ABLATION_PATH = PROJECT_DIR / "skills" / "prune" / "scripts" / "ablation_eval.py"


def _load_script(name: str, path: Path):  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_prompt_audit_detects_bloat_redundancy_broken_refs_and_hotspots(tmp_path: Path) -> None:
    """[静态体检] prompt_audit.py 准确检出超行、与 ruff/clang-tidy 重复、死路径与 Blocked 热点"""
    mod = _load_script("prompt_audit", AUDIT_PATH)

    (tmp_path / "pyproject.toml").write_text("[tool.ruff]\nline-length = 100\n", encoding="utf-8")
    (tmp_path / ".clang-tidy").write_text("Checks: '*'\n", encoding="utf-8")
    (tmp_path / "kanban").mkdir()
    (tmp_path / "kanban" / "BOARD.md").write_text(
        "# Board\n\n## Blocked\n- **`CARD-09`** [熔断]: 反复失败\n\n## Done\n",
        encoding="utf-8",
    )

    bloated_lines = [
        "# Bloated AGENTS",
        "- 请务必注意代码格式、缩进与 import 排序规范，每次提交前仔细核对每一行缩进。",
        "- C++ 代码里必须使用 nullptr 并且记得使用 override 标记虚函数，不要忘记初始化成员变量。",
        "- 核心脚本位于 `scripts/does_not_exist.py`，改之前先读一下。",
        "## 安全红线（[SAFETY-LOCK]）",
        "- 严禁删库或删改既有测试断言，这条非常长的安全红线不应触发未打标签提示。",
    ] + [f"line {i}" for i in range(30)]
    (tmp_path / "AGENTS.md").write_text("\n".join(bloated_lines) + "\n", encoding="utf-8")

    report = mod.audit_repository(tmp_path)
    codes = {f["code"] for f in report["findings"]}
    assert "BLOAT_ROOT" in codes
    assert "REDUNDANT_WITH_TOOL" in codes
    assert "BROKEN_REF" in codes
    assert "UNTAGGED_RULE" in codes
    assert "BLOCKED_HOTSPOT" in codes

    md = mod.format_markdown(report)
    assert "Prompt 静态体检报告" in md


def test_ablation_eval_runs_in_isolated_worktree_and_protects_safety_lock(tmp_path: Path) -> None:
    """[消融评测] ablation_eval.py 在隔离 worktree 正确产出 CUT/KEEP 判定并清理临时目录"""
    mod = _load_script("ablation_eval", ABLATION_PATH)

    with pytest.raises(ValueError, match="SAFETY-LOCK"):
        mod.remove_candidate_text("[SAFETY-LOCK] keep\n", "[SAFETY-LOCK] keep")

    repo = tmp_path / "sample_repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=repo,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Tester"],
        cwd=repo,
        check=True,
        capture_output=True,
    )
    (repo / "AGENTS.md").write_text(
        "# Rules\n- CRITICAL_RULE_KEEP\n- OBSELETE_CRUTCH_CUT\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "AGENTS.md"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

    tasks_file = tmp_path / "tasks.json"
    tasks_file.write_text(
        json.dumps(
            [
                {
                    "id": "t1",
                    "prompt": "check",
                    "verify_cmd": "grep -q CRITICAL_RULE_KEEP AGENTS.md",
                }
            ]
        ),
        encoding="utf-8",
    )

    # Removing obsolete crutch keeps 100% pass rate -> verdict CUT
    res_cut = mod.run_ablation(
        repo,
        tasks_file=tasks_file,
        prompt_file="AGENTS.md",
        remove_substring="- OBSELETE_CRUTCH_CUT\n",
        runner_cmd="true",
    )
    assert res_cut["verdict"] == "CUT"
    assert res_cut["baseline"]["pass_rate"] == 1.0
    assert res_cut["candidate"]["pass_rate"] == 1.0

    # Removing critical rule drops pass rate to 0% -> verdict KEEP
    res_keep = mod.run_ablation(
        repo,
        tasks_file=tasks_file,
        prompt_file="AGENTS.md",
        remove_substring="- CRITICAL_RULE_KEEP\n",
        runner_cmd="true",
    )
    assert res_keep["verdict"] == "KEEP"
    assert res_keep["candidate"]["pass_rate"] == 0.0

    # Main working tree must remain untouched and no leftover worktrees
    assert "OBSELETE_CRUTCH_CUT" in (repo / "AGENTS.md").read_text(encoding="utf-8")
    wt_list = subprocess.run(
        ["git", "worktree", "list"], cwd=repo, capture_output=True, text=True, check=True
    )
    assert len(wt_list.stdout.strip().splitlines()) == 1


def test_prompt_audit_detects_biome_and_tsc_tools(tmp_path: Path) -> None:
    """[TS 体检] prompt_audit.py 自动识别 biome.json 与 tsconfig.json 并检出重复提示词"""
    mod = _load_script("prompt_audit", AUDIT_PATH)

    (tmp_path / "biome.json").write_text('{"linter":{"enabled":true}}\n', encoding="utf-8")
    (tmp_path / "tsconfig.json").write_text(
        '{"compilerOptions":{"strict":true}}\n',
        encoding="utf-8",
    )
    (tmp_path / "AGENTS.md").write_text(
        "# TS Repo\n- 请保持代码格式化统一并使用单引号和严格类型。\n",
        encoding="utf-8",
    )

    report = mod.audit_repository(tmp_path)
    assert "biome" in report["configured_tools"]
    assert "tsc" in report["configured_tools"]
    codes = {f["code"] for f in report["findings"]}
    assert "REDUNDANT_WITH_TOOL" in codes
