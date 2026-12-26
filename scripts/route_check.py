"""Validate board structure or a specific dispatch batch. No model selection."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path, PurePosixPath

CARD = re.compile(r"^-\s+\*\*\x60([A-Z][A-Z0-9_-]*)\x60")
META = re.compile(r"\x60\[([^\]]+)\]\x60")
ACTIVE = {"todo", "in progress"}
MAX_PARALLEL = 3


@dataclass(frozen=True)
class Card:
    name: str
    section: str
    route: str
    scopes: tuple[PurePosixPath, ...]
    depends: tuple[str, ...]


def visible_lines(text: str) -> list[str]:
    """Mask template comments without changing line indices."""
    return re.sub(
        r"<!--.*?(?:-->|\Z)", lambda m: "\n" * m[0].count("\n"), text, flags=re.S
    ).splitlines()


def parse_board(text: str) -> dict[str, Card]:
    section = ""
    cards: dict[str, Card] = {}
    for line in visible_lines(text):
        line = line.strip()
        if line.startswith("## "):
            section = line[3:].strip().lower()
        match = CARD.match(line)
        if not match or section not in ACTIVE | {"done", "blocked"}:
            continue
        name = match[1]
        if name in cards:
            raise ValueError(f"{name}: duplicate ID ({cards[name].section}, {section})")
        fields: dict[str, str] = {}
        meta = META.search(line)
        if meta:
            for part in meta[1].split("|"):
                key, _, value = part.partition(":")
                fields[key.strip()] = value.strip()
        route = fields.get("route", "single")
        scopes = tuple(
            PurePosixPath(s.strip().replace("\\", "/"))
            for s in fields.get("scope", "").split(",")
            if s.strip() and s.strip() != "none"
        )
        deps = tuple(
            s.strip()
            for s in fields.get("depends", "").split(",")
            if s.strip() and s.strip() != "none"
        )
        if section in ACTIVE:
            if route not in {"single", "research+single", "parallel"}:
                raise ValueError(f"{name}: invalid route")
            if not scopes or any(
                s.is_absolute() or ".." in s.parts or ":" in str(s) for s in scopes
            ):
                raise ValueError(f"{name}: invalid scope")
            if fields.get("tier", "medium") not in {"low", "medium", "high"}:
                raise ValueError(f"{name}: invalid tier")
        cards[name] = Card(name, section, route, scopes, deps)
    return cards


def validate(
    text: str, selected: list[str] | None = None, *, root: Path | None = None
) -> list[str]:
    cards = parse_board(text)
    if selected is None:
        # A structural scan permits future Todo dependencies; dispatch must name its batch.
        return [c.name for c in cards.values() if c.section in ACTIVE]
    if not selected or len(set(selected)) != len(selected):
        raise ValueError("empty or duplicate selection")
    batch = []
    for name in selected:
        if name not in cards or cards[name].section not in ACTIVE:
            raise ValueError(f"{name}: not in Todo or In Progress")
        card = cards[name]
        for dep in card.depends:
            if dep not in cards or cards[dep].section != "done":
                raise ValueError(f"{name}: unmet dependency {dep}")
        batch.append(card)
    if len(batch) > MAX_PARALLEL:
        raise ValueError("parallel limit exceeded")
    if any((c.route == "parallel") != (len(batch) > 1) for c in batch):
        raise ValueError("parallel requires two or more parallel cards")
    running = [c for c in cards.values() if c.section == "in progress" and c not in batch]
    if running and (
        len(batch + running) > MAX_PARALLEL or any(c.route != "parallel" for c in batch + running)
    ):
        raise ValueError("another card is running")

    def paths(c: Card) -> set[PurePosixPath]:
        paths = set(c.scopes)
        if root is not None:
            for item in c.scopes:
                resolved = (root / item).resolve()
                if not resolved.is_relative_to(root.resolve()):
                    raise ValueError(f"{c.name}: scope escapes project")
                paths.add(PurePosixPath(resolved.relative_to(root.resolve())))
        return paths

    checked = {c.name: paths(c) for c in batch + running}
    for left, right in combinations(batch + running, 2):
        if any(
            a == b or a in b.parents or b in a.parents
            for a in checked[left.name]
            for b in checked[right.name]
        ):
            raise ValueError(f"scope conflict: {left.name}, {right.name}")
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    parser.add_argument("--board", type=Path, default=Path("kanban/BOARD.md"))
    parser.add_argument(
        "--cards", help="Comma-separated dispatch batch. Omit for structural scan only."
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    selected = None if args.cards is None else [s.strip() for s in args.cards.split(",")]
    try:
        checked = validate(
            (args.project_dir / args.board).read_text(encoding="utf-8"),
            selected,
            root=args.project_dir,
        )
        error = ""
    except (OSError, ValueError) as exc:
        checked = []
        error = str(exc)
    mode = "scan" if selected is None else "dispatch"
    if args.json:
        print(
            json.dumps(
                dict(ok=not error, mode=mode, checked_cards=checked, error=error),
                ensure_ascii=False,
            )
        )
    elif error:
        print(error, file=sys.stderr)
    else:
        print(f"{mode} OK: {', '.join(checked)}")
    return int(bool(error))


if __name__ == "__main__":
    raise SystemExit(main())
