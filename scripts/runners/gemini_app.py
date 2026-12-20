"""Pluggable external runner adapter for local macOS Gemini.app (GeminiDock).

Implements the standard `scripts/runners/` adapter contract so the routing and
CLI micro-kernels stay completely free of vendor hardcoding:
  - RUNNER_NAME     : canonical runner slug used in `routing.yml` (`gemini-app:<Model>`)
  - EXCLUDE_ENTRIES : workspace artifacts to register in `.git/info/exclude`
  - probe()         : 0-Token availability & mount preflight for auto-fallback
  - run_review()    : read-only review execution for `rail review --ai gemini-app`
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RUNNER_NAME = "gemini-app"
EXCLUDE_ENTRIES: tuple[str, ...] = (".gemini-task/",)
PROBE_TIMEOUT_SECONDS = 5


def probe(project_dir: Path | None = None) -> tuple[bool, str]:
    """0-Token preflight: verify `gemini-app-run` exists and `project_dir` is mounted."""
    cli = shutil.which("gemini-app-run")
    if not cli:
        return False, "未找到 gemini-app-run 可执行文件"

    if project_dir is None:
        return True, "ok"

    try:
        proc = subprocess.run(
            [cli, "resolve-mount", "--dir", str(project_dir), "--json"],
            capture_output=True,
            text=True,
            timeout=PROBE_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"gemini-app-run 探活失败: {exc}"

    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f"退出码 {proc.returncode}"
        return False, f"gemini-app-run resolve-mount 失败: {detail}"

    try:
        data = json.loads(proc.stdout.strip())
    except json.JSONDecodeError:
        return False, "gemini-app-run resolve-mount 返回了非 JSON 输出"

    mount_dir = str(data.get("mount_dir") or "").strip()
    folder_mode = str(data.get("folder_mode") or "").strip().lower()
    if not mount_dir or folder_mode == "unconnected":
        msg = str(data.get("message") or f"目录 {project_dir} 未关联到 Gemini.app")
        return False, msg

    return True, "ok"


def _build_review_brief(bundle: str) -> str:
    return (
        "# 只读代码评审任务（由 ai-engineering-rail 派发）\n\n"
        "## 严格约束\n"
        "- 本次为**纯只读代码评审**：严禁修改、创建或删除项目中的任何源码/测试文件。\n"
        "- **禁止递归套娃**：严禁再次调用 `rail`、`rail-run`、`gemini-app-run` 或外部派活工具。\n"
        "- 仅基于下方 `git diff` 与风险清单输出 P0/P1/P2 结论（附精确 `file:line`），"
        "无实质问题输出 `PASS`。\n"
        "- 将完整评审结论写入本任务目录的 `result.md`，全部完成后最后一行单独写 `DONE`。\n\n"
        + bundle
    )


def run_review(
    project_dir: Path,
    bundle: str,
    *,
    model: str = "",
    timeout_min: int = 10,
) -> int:
    """Execute a read-only `rail review` bundle via local `gemini-app-run`."""
    ok, reason = probe(project_dir)
    if not ok:
        print(f"[rail review:{RUNNER_NAME}] 环境未就绪: {reason}", file=sys.stderr)
        return 1

    cli = shutil.which("gemini-app-run") or "gemini-app-run"
    tmp_brief: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            prefix="rail-review-",
            suffix=".md",
            delete=False,
        ) as handle:
            handle.write(_build_review_brief(bundle))
            tmp_brief = Path(handle.name)

        cmd = [
            cli,
            "--dir",
            str(project_dir),
            "--brief",
            str(tmp_brief),
            "--timeout",
            str(timeout_min),
        ]
        if model.strip():
            cmd.extend(["--model", model.strip()])

        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            if proc.stderr.strip():
                print(proc.stderr.strip(), file=sys.stderr)
            elif proc.stdout.strip():
                print(proc.stdout.strip(), file=sys.stderr)
            return proc.returncode

        lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
        if lines:
            result_path = Path(lines[-1])
            if result_path.is_file():
                print(result_path.read_text(encoding="utf-8").strip())
                return 0
        if proc.stdout.strip():
            print(proc.stdout.strip())
        return 0
    finally:
        if tmp_brief is not None and tmp_brief.exists():
            tmp_brief.unlink()
