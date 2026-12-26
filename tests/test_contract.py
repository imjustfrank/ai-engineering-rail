from scripts.validate_plugin import validate_plugin

from conftest import ROOT


def test_five_entrypoints_and_real_hook():
    assert validate_plugin(ROOT) == []
    assert {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")} == {
        "init",
        "run",
        "review",
        "commit",
        "prune",
    }
    rules = (ROOT / "rules/AGENTS.md").read_text()
    assert len(rules.splitlines()) <= 40 and "[SAFETY-LOCK]" in rules and "kanban/PLAN.md" in rules


def test_m5_handoff_is_navigable():
    import json
    import re

    path = ROOT / "docs/M5-evaluation.md"
    doc = path.read_text()
    for entry in ("README.md", "skills/prune/SKILL.md"):
        assert "docs/M5-evaluation.md" in (ROOT / entry).read_text()
    tasks, observation = map(json.loads, re.findall(r"```json\n(.*?)\n```", doc, re.S))
    assert tasks[0]["id"] == observation["task_id"]
    assert all((ROOT / file).exists() for file in tasks[0]["test_files"])
    for keyword in ("误触发率", "漏触发率", "首次通过率", "Token", "回滚", "零通过", "报告模板"):
        assert keyword in doc
