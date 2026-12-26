import json
import subprocess
import sys

import pytest
from scripts.route_check import validate

from conftest import ROOT


def card(name, scope="src", route="single", dep="none"):
    return f"- **`{name}` Title** `[route: {route} | scope: {scope} | depends: {dep}]`\n"


def test_dispatch_ignores_legacy_config(repo, monkeypatch):
    monkeypatch.setenv("HOME", str(repo))
    (repo / "kanban").mkdir()
    (repo / "kanban/BOARD.md").write_text("## Todo\n" + card("A"))
    old = repo / ".config/ai-engineering-rail/routing.yml"
    old.parent.mkdir(parents=True)
    for contents in [None, "invalid: ["]:
        if contents:
            old.write_text(contents)
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/route_check.py"),
                "--project-dir",
                str(repo),
                "--cards",
                "A",
                "--json",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        assert json.loads(proc.stdout) == {
            "ok": True,
            "mode": "dispatch",
            "checked_cards": ["A"],
            "error": "",
        }


def test_scan_and_dispatch():
    board = (
        "## Todo\n<!--\n"
        + card("EXAMPLE")
        + "-->\n"
        + card("B", dep="A")
        + "## Blocked\n"
        + card("C")
    )
    assert validate(board) == ["B"]
    for name in ["C", "EXAMPLE", "B", "D"]:
        with pytest.raises(ValueError):
            validate(board, [name])
    assert validate(board + "## Done\n- **`A` Finished**", ["B"]) == ["B"]
    with pytest.raises(ValueError, match="duplicate"):
        validate(board + card("B"), ["B"])


@pytest.mark.parametrize(
    "paths",
    [["src", "./src/sub"], ["a", "a"], [".", "src"], ["a", "b", "c", "d"], ["only"], ["a", "../b"]],
)
def test_reject_unsafe_batches(paths):
    ids = list("ABCD")[: len(paths)]
    with pytest.raises(ValueError):
        validate("## Todo\n" + "".join(card(i, s, "parallel") for i, s in zip(ids, paths)), ids)


def test_parallel_and_invalid_metadata():
    board = "## In Progress\n" + card("A", "lib", "parallel") + card("B", "lib2", "parallel")
    assert validate(board, ["A", "B"]) == ["A", "B"]
    for line in (card("A", route="typo"), card("A", ""), card("A", "/absolute")):
        with pytest.raises(ValueError):
            validate("## Todo\n" + line, ["A"])


def test_aliases_cannot_hide_overlap(repo):
    (repo / "code").mkdir()
    (repo / "alias").symlink_to(repo / "code")
    board = "## Todo\n" + card("A", "alias", "parallel") + card("B", "code/sub", "parallel")
    with pytest.raises(ValueError, match="conflict"):
        validate(board, ["A", "B"], root=repo)
    (repo / "outside").symlink_to(repo.parent)
    with pytest.raises(ValueError, match="escapes"):
        validate("## Todo\n" + card("A", "outside"), ["A"], root=repo)
