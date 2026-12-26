"""Circuit breaker to stop runaway AI retry loops before they burn token budgets.

Trips when:
1. The same error signature occurs MAX_CONSECUTIVE_SAME_ERROR times in a row (default: 3).
2. Total attempts for a card reach MAX_ATTEMPTS_PER_CARD (default: 8).

When tripped, records the tripped state in `.agents/.circuit_breaker.json` and
automatically appends an idempotent Blocked entry to `kanban/BOARD.md`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING or __package__:
    from .route_check import ACTIVE, CARD, visible_lines
else:
    from route_check import ACTIVE, CARD, visible_lines

MAX_CONSECUTIVE_SAME_ERROR = 3
MAX_ATTEMPTS_PER_CARD = 8

PROJECT_DIR = Path(".")
DEFAULT_STATE_FILE = PROJECT_DIR / ".agents" / ".circuit_breaker.json"
DEFAULT_BOARD_FILE = PROJECT_DIR / "kanban" / "BOARD.md"

VOLATILE_TIMING_RE = re.compile(r"\bin\s+\d+(?:\.\d+)?s\b|\(\d+(?:\.\d+)?m?s\)")
VOLATILE_TMP_PATH_RE = re.compile(r"(?:/private)?/var/folders/\S+|/tmp/pytest-\S+")
PYTEST_FAIL_LINE_RE = re.compile(r"^(?:FAILED|ERROR)\s+\S+")
PYTEST_ASSERT_LINE_RE = re.compile(r"^E\s+\S+")
NOISE_LINE_PREFIXES = (
    "HTML 报告已生成:",
    "- Generated html report:",
    "===",
    "---",
)


def _normalize_line(line: str) -> str:
    cleaned = VOLATILE_TIMING_RE.sub("", line)
    cleaned = VOLATILE_TMP_PATH_RE.sub("<tmp>", cleaned)
    return " ".join(cleaned.strip().split())


def extract_error_signature(step_label: str, raw_output: str) -> str:
    """Extract a deterministic error signature from gate command output."""
    lines = [ln.rstrip() for ln in raw_output.splitlines()]

    pytest_fails = [_normalize_line(ln) for ln in lines if PYTEST_FAIL_LINE_RE.match(ln.strip())]
    if pytest_fails:
        assert_lines = [
            _normalize_line(ln) for ln in lines if PYTEST_ASSERT_LINE_RE.match(ln.strip())
        ][:3]
        parts = pytest_fails[:5] + assert_lines
        return f"{step_label}: " + " | ".join(parts)

    meaningful: list[str] = []
    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith(NOISE_LINE_PREFIXES):
            continue
        norm = _normalize_line(stripped)
        if norm:
            meaningful.append(norm)

    if meaningful:
        return f"{step_label}: " + " | ".join(meaningful[:5])
    return f"{step_label}: <empty-error>"


def _fingerprint(error_text: str) -> str:
    normalized = _normalize_line(error_text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]


def _load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return dict(json.loads(path.read_text(encoding="utf-8")))


def _save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def append_blocked_to_board(
    board_file: Path,
    *,
    card_id: str,
    fp: str,
    reason: str,
    error_summary: str,
) -> bool:
    """Idempotently append a circuit-breaker Blocked entry into kanban/BOARD.md."""
    if not board_file.exists():
        return False

    source = board_file.read_text(encoding="utf-8")
    lines = source.splitlines()
    masked = visible_lines(source)
    section = ""
    moved = []
    for idx, line in enumerate(masked):
        if line.startswith("## "):
            section = line[3:].strip().lower()
        match = CARD.match(line.strip())
        if not match or match[1] != card_id:
            continue
        if section == "blocked":
            return False
        if section in ACTIVE:
            end = idx + 1
            while end < len(lines) and lines[end].startswith(("  ", "\t")):
                end += 1
            moved = lines[idx:end]
            del lines[idx:end]
            break
    header = next(
        (
            i
            for i, line in enumerate(visible_lines("\n".join(lines)))
            if line.strip().lower() == "## blocked"
        ),
        None,
    )
    if header is None:
        lines.extend(["", "## Blocked"])
        header = len(lines) - 1
    start = header + 1
    if start < len(lines) and "暂无卡点" in lines[start]:
        del lines[start]
    if not moved:
        moved = [f"- **`{card_id}`**"]
    summary = " ".join(error_summary.split())[:120]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%MZ")  # noqa: UP017
    moved.append(f"  - 熔断 {reason} | 指纹 `{fp}` | {ts} | {summary}")
    lines[start:start] = moved
    board_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


def record_failure(
    card_id: str,
    error_text: str,
    state_file: Path = DEFAULT_STATE_FILE,
    board_file: Path | None = DEFAULT_BOARD_FILE,
) -> int:
    """Record a failed attempt; trip and update BOARD.md if thresholds are reached."""
    if not error_text.strip() or not re.fullmatch(r"[A-Z][A-Z0-9_-]*", card_id):
        raise ValueError("expected card ID and non-empty error")
    state = _load_state(state_file)
    if state.get(card_id, {}).get("tripped"):
        print(f"[Blocked] {card_id}")
        return 2
    fp = _fingerprint(error_text)
    entry = state.get(
        card_id,
        {"attempts": 0, "last_fp": "", "consecutive": 0, "tripped": False},
    )
    entry["attempts"] += 1
    if entry["last_fp"] == fp:
        entry["consecutive"] += 1
    else:
        entry["last_fp"] = fp
        entry["consecutive"] = 1

    trip_reason: str | None = None
    if entry["consecutive"] >= MAX_CONSECUTIVE_SAME_ERROR:
        trip_reason = f"同错连续 {entry['consecutive']} 次"
    elif entry["attempts"] >= MAX_ATTEMPTS_PER_CARD:
        trip_reason = f"总重试达上限 {entry['attempts']}/{MAX_ATTEMPTS_PER_CARD}"

    if trip_reason is not None:
        entry["tripped"] = True
        state[card_id] = entry
        _save_state(state_file, state)
        wrote_board = False
        if board_file is not None:
            wrote_board = append_blocked_to_board(
                board_file,
                card_id=card_id,
                fp=fp,
                reason=trip_reason,
                error_summary=error_text,
            )
        board_note = (
            f"并已自动写入 {board_file} 的 Blocked 列。" if wrote_board else "请立即移入 Blocked。"
        )
        print(
            f"[CIRCUIT-BREAKER TRIPPED] 卡片 {card_id} 触发熔断（{trip_reason}，指纹 {fp}）！"
            f"{board_note}"
        )
        return 2

    entry["tripped"] = False
    state[card_id] = entry
    _save_state(state_file, state)
    print(
        f"[circuit_breaker] 卡片 {card_id} 记录失败: "
        f"连续同错={entry['consecutive']}/{MAX_CONSECUTIVE_SAME_ERROR}, "
        f"总次数={entry['attempts']}/{MAX_ATTEMPTS_PER_CARD}, 指纹={fp}"
    )
    return 0


def reset_card(card_id: str, state_file: Path = DEFAULT_STATE_FILE) -> int:
    state = _load_state(state_file)
    state.pop(card_id, None)
    _save_state(state_file, state)
    print(f"[circuit_breaker] 已重置卡片 {card_id} 计数。")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AI Agent retry loop circuit breaker")
    sub = parser.add_subparsers(dest="cmd", required=True)

    rec = sub.add_parser("record", help="Record a failed attempt for a card")
    rec.add_argument("--card", required=True)
    rec.add_argument("--error", default="")
    rec.add_argument("--step", default="gate")
    rec.add_argument("--log-file", type=Path, default=None)
    rec.add_argument("--state-file", type=Path, default=DEFAULT_STATE_FILE)
    rec.add_argument("--board-file", type=Path, default=DEFAULT_BOARD_FILE)
    rec.add_argument("--no-board", action="store_true")

    rst = sub.add_parser("reset", help="Reset counters for a card")
    rst.add_argument("--card", required=True)
    rst.add_argument("--state-file", type=Path, default=DEFAULT_STATE_FILE)

    args = parser.parse_args()
    if args.cmd == "record":
        if args.log_file is not None:
            if not args.log_file.is_file():
                parser.error("missing log file")
            raw = args.log_file.read_text(encoding="utf-8", errors="replace")
            if not raw.strip():
                parser.error("empty log")
            error_text = extract_error_signature(args.step, raw)
        else:
            error_text = str(args.error)
        if not error_text.strip() or not re.fullmatch(r"[A-Z][A-Z0-9_-]*", args.card):
            parser.error("expected card ID and --error or --log-file")
        board_target = None if args.no_board else args.board_file
        return record_failure(args.card, error_text, args.state_file, board_target)
    return reset_card(args.card, args.state_file)


if __name__ == "__main__":
    raise SystemExit(main())
