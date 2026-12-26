"""0-Token static auditor for project AGENTS.md / CLAUDE.md / skill prompt files.

Read-only analyzer that detects:
1. BLOAT_ROOT: root AGENTS.md / CLAUDE.md exceeding line (>30) or byte (>4096) budgets.
2. REDUNDANT_WITH_TOOL: natural-language style/type rules duplicated by configured linters
   (ruff, mypy, clang-format, clang-tidy, eslint, prettier).
3. BROKEN_REF: relative file paths mentioned in prompts that no longer exist on disk.
4. UNTAGGED_RULE: long non-safety rule bullets lacking a `[YYYY-MM ...]` provenance tag.
5. BLOCKED_HOTSPOTS: entries in `kanban/BOARD.md` under `## Blocked` to prioritize codifying.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

MAX_ROOT_LINES = 30
MAX_ROOT_BYTES = 4096
LONG_RULE_CHARS = 45

BACKTICK_PATH_RE = re.compile(
    r"`((?:src|tests|scripts|docs|kanban|skills|language-packs|rules|\.agents|\.github)/[A-Za-z0-9_./-]+)`"
)
MD_LINK_PATH_RE = re.compile(r"\[[^\]]+\]\((\./[^)#]+)\)")
ORIGIN_TAG_RE = re.compile(r"\[20\d{2}-\d{2}\b")
SAFETY_LOCK_RE = re.compile(r"\[SAFETY-LOCK\]")

TOOL_REDUNDANCY_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "ruff",
        re.compile(r"(?:缩进|行宽|import\s*排序|未使用变量|格式化|PEP\s*8|line[- ]?length)", re.I),
        "项目已配置 ruff，无需在 Prompt 中重复强调格式/缩进/import 排序",
    ),
    (
        "mypy",
        re.compile(r"(?:类型注解|type\s*hint|type\s*annotation|严格类型)", re.I),
        "项目已配置 mypy，类型约束应交由静态类型检查而非自然语言叮嘱",
    ),
    (
        "clang-format",
        re.compile(r"(?:大括号换行|缩进\s*\d+\s*空格|clang-format|代码格式|行宽)", re.I),
        "项目已配置 .clang-format，格式细节无需写进 Prompt",
    ),
    (
        "clang-tidy",
        re.compile(r"(?:使用\s*nullptr|使用\s*override|初始化成员变量|窄化转换)", re.I),
        "项目已配置 .clang-tidy，此类检查可交由静态分析 0-Token 拦截",
    ),
    (
        "eslint",
        re.compile(r"(?:分号|单引号|未使用变量|lint\s*规范)", re.I),
        "项目已配置 eslint/prettier，风格规范无需写进 Prompt",
    ),
    (
        "biome",
        re.compile(r"(?:分号|单引号|缩进|格式化|未使用变量|import\s*排序|biome)", re.I),
        "项目已配置 biome.json，格式与基础 lint 规范无需写进 Prompt",
    ),
    (
        "tsc",
        re.compile(r"(?:严格类型|禁止\s*any|显式返回类型|type\s*annotation)", re.I),
        "项目已配置 tsconfig.json，类型约束应交由 tsc --noEmit 而非自然语言叮嘱",
    ),
)


@dataclass(frozen=True)
class AuditFinding:
    code: str
    severity: str
    file: str
    line: int
    message: str


def detect_configured_tools(repo_dir: Path) -> set[str]:
    """Detect deterministic lint/format/type tools already configured in repo."""
    tools: set[str] = set()
    pyproject = repo_dir / "pyproject.toml"
    if pyproject.exists():
        text = pyproject.read_text(encoding="utf-8", errors="replace")
        if "[tool.ruff" in text:
            tools.add("ruff")
        if "[tool.mypy" in text:
            tools.add("mypy")
    if (repo_dir / "ruff.toml").exists() or (repo_dir / ".ruff.toml").exists():
        tools.add("ruff")
    if (repo_dir / ".clang-format").exists():
        tools.add("clang-format")
    if (repo_dir / ".clang-tidy").exists():
        tools.add("clang-tidy")
    for name in (".eslintrc", ".eslintrc.json", ".eslintrc.js", "eslint.config.js"):
        if (repo_dir / name).exists():
            tools.add("eslint")
    if (repo_dir / "biome.json").exists() or (repo_dir / "biome.jsonc").exists():
        tools.add("biome")
    if (repo_dir / "tsconfig.json").exists():
        tools.add("tsc")
    return tools


def discover_prompt_files(repo_dir: Path) -> list[Path]:
    """Find AGENTS.md, CLAUDE.md, and SKILL.md files (skipping venv/git/caches)."""
    skip_parts = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache"}
    found: list[Path] = []
    for pattern in ("AGENTS.md", "CLAUDE.md", "SKILL.md"):
        for path in sorted(repo_dir.rglob(pattern)):
            if any(part in skip_parts for part in path.parts):
                continue
            found.append(path)
    return sorted(set(found))


def extract_blocked_hotspots(repo_dir: Path) -> list[str]:
    """Read active Blocked entries from kanban/BOARD.md if present."""
    board = repo_dir / "kanban" / "BOARD.md"
    if not board.exists():
        return []
    lines = board.read_text(encoding="utf-8", errors="replace").splitlines()
    in_blocked = False
    entries: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped == "## Blocked":
            in_blocked = True
            continue
        if in_blocked and stripped.startswith("## "):
            break
        if in_blocked and stripped.startswith("-") and "暂无卡点" not in stripped:
            entries.append(stripped)
    return entries


def audit_repository(repo_dir: Path) -> dict[str, Any]:
    """Run all 0-Token prompt audit checks on target repository."""
    repo_dir = repo_dir.resolve()
    configured_tools = detect_configured_tools(repo_dir)
    prompt_files = discover_prompt_files(repo_dir)
    findings: list[AuditFinding] = []
    file_stats: list[dict[str, Any]] = []

    for pf in prompt_files:
        rel = str(pf.relative_to(repo_dir))
        raw_bytes = pf.read_bytes()
        text = raw_bytes.decode("utf-8", errors="replace")
        lines = text.splitlines()
        file_stats.append({"file": rel, "lines": len(lines), "bytes": len(raw_bytes)})

        is_root_rule = pf.parent == repo_dir and pf.name in {"AGENTS.md", "CLAUDE.md"}
        if is_root_rule:
            if len(lines) > MAX_ROOT_LINES:
                findings.append(
                    AuditFinding(
                        code="BLOAT_ROOT",
                        severity="WARN",
                        file=rel,
                        line=1,
                        message=f"根规则文件共 {len(lines)} 行，超过 {MAX_ROOT_LINES} 行精简建议",
                    )
                )
            if len(raw_bytes) > MAX_ROOT_BYTES:
                findings.append(
                    AuditFinding(
                        code="BLOAT_ROOT",
                        severity="WARN",
                        file=rel,
                        line=1,
                        message=f"根规则文件共 {len(raw_bytes)} 字节，超过 {MAX_ROOT_BYTES}B 建议",
                    )
                )

        in_safety_section = False
        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith("#"):
                in_safety_section = bool(SAFETY_LOCK_RE.search(stripped))
                continue

            for match in BACKTICK_PATH_RE.finditer(line):
                ref = match.group(1).rstrip("/")
                if "*" in ref or "<" in ref:
                    continue
                if not (repo_dir / ref).exists():
                    findings.append(
                        AuditFinding(
                            code="BROKEN_REF",
                            severity="ERROR",
                            file=rel,
                            line=idx,
                            message=f"引用的路径不存在（疑似文档漂移）: `{ref}`",
                        )
                    )

            for match in MD_LINK_PATH_RE.finditer(line):
                ref = match.group(1)
                if not (pf.parent / ref).resolve().exists():
                    findings.append(
                        AuditFinding(
                            code="BROKEN_REF",
                            severity="ERROR",
                            file=rel,
                            line=idx,
                            message=f"相对链接目标不存在: {ref}",
                        )
                    )

            if pf.name != "SKILL.md" and not in_safety_section:
                for tool_name, pat, hint in TOOL_REDUNDANCY_RULES:
                    if tool_name in configured_tools and pat.search(line):
                        findings.append(
                            AuditFinding(
                                code="REDUNDANT_WITH_TOOL",
                                severity="WARN",
                                file=rel,
                                line=idx,
                                message=f"{hint} -> {stripped[:60]}",
                            )
                        )

                if (
                    stripped.startswith("- ")
                    and len(stripped) >= LONG_RULE_CHARS
                    and not stripped.startswith("- *(")
                    and not ORIGIN_TAG_RE.search(stripped)
                    and not SAFETY_LOCK_RE.search(stripped)
                ):
                    findings.append(
                        AuditFinding(
                            code="UNTAGGED_RULE",
                            severity="INFO",
                            file=rel,
                            line=idx,
                            message=(
                                "较长非安全规则缺少 [YYYY-MM 来源] 标签，便于日后消融: "
                                f"{stripped[:50]}"
                            ),
                        )
                    )

    blocked = extract_blocked_hotspots(repo_dir)
    for item in blocked:
        findings.append(
            AuditFinding(
                code="BLOCKED_HOTSPOT",
                severity="INFO",
                file="kanban/BOARD.md",
                line=1,
                message=f"存在待沉淀的 Blocked 卡点，建议优先评估代码化下沉: {item[:80]}",
            )
        )

    return {
        "repo": str(repo_dir),
        "configured_tools": sorted(configured_tools),
        "prompt_files": file_stats,
        "findings": [asdict(f) for f in findings],
    }


def format_markdown(report: dict[str, Any]) -> str:
    """Render audit report as concise human-readable Markdown."""
    lines = [
        f"# Prompt 静态体检报告 (`{Path(report['repo']).name}`)",
        "",
        f"- **已检测确定性工具**：{', '.join(report['configured_tools']) or '无'}",
        f"- **扫描 Prompt 文件数**：{len(report['prompt_files'])}",
        f"- **发现问题数**：{len(report['findings'])}",
        "",
        "## 文件体积概览",
    ]
    for st in report["prompt_files"]:
        lines.append(f"- `{st['file']}`: {st['lines']} 行 / {st['bytes']} bytes")

    lines.append("")
    lines.append("## 体检发现")
    if not report["findings"]:
        lines.append("- 未发现冗余、漂移或超预算问题。")
    else:
        for item in report["findings"]:
            lines.append(
                f"- **[{item['severity']}] `{item['code']}`** "
                f"`{item['file']}:{item['line']}` — {item['message']}"
            )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="0-Token static Prompt auditor")
    parser.add_argument("repo", nargs="?", default=".", help="Target repository path")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    args = parser.parse_args()

    report = audit_repository(Path(args.repo))
    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(format_markdown(report), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
