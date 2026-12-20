"""Unit tests for scripts/route_check.py (routing.default.yml + ROUTE-01..05 & ROUTE-QUOTA)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).resolve().parent.parent
ROUTE_CHECK_PATH = PROJECT_DIR / "scripts" / "route_check.py"


def _load_route_check():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location("route_check", ROUTE_CHECK_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["route_check"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_parse_simple_yaml_reads_default_template_and_rejects_bad_syntax() -> None:
    """[默认模板] 零依赖解析带中文注释的 config/routing.default.yml，格式异常给出精确行号"""
    mod = _load_route_check()
    assert mod.REPO_DEFAULT_TEMPLATE_PATH.exists()
    cfg = mod.parse_simple_yaml(mod.get_default_routing_yaml())

    assert cfg["version"] == 1
    assert cfg["max_parallel_subagents"] == 3
    assert cfg["allow_mid_card_model_switch"] is False
    assert cfg["escalate_after_failures"] == 2
    assert mod.parse_model_chain(cfg["profiles"]["antigravity"]["high"]) == [
        "Gemini Carbon (High)",
        "Gemini Neon (XHigh)",
        "pro",
    ]
    assert mod.parse_model_chain(cfg["profiles"]["claude-code"]["high"]) == []
    assert mod.parse_model_chain(cfg["profiles"]["claude-code"]["low"]) == ["claude-haiku-4"]

    with pytest.raises(ValueError, match="第 2 行"):
        mod.parse_simple_yaml("version: 1\ninvalid line without colon\n")


def test_route_check_enforces_route_01_to_04_and_disabled_tier() -> None:
    """[路由拦截] 拦截 ROUTE-01(scope重叠)/02(依赖未完)/03(超并发)/04(缺契约或 disabled)"""
    mod = _load_route_check()
    cfg = mod.parse_simple_yaml(mod.get_default_routing_yaml())
    cfg["max_parallel_subagents"] = 2

    # 1. Clean disjoint parallel batch passes with resolved primary model & fallback chain
    clean_board = (
        "## Todo\n"
        "- **`CARD-08` 主题** "
        "`[tier: medium | route: parallel | scope: plugins/theme.a | depends: CARD-07]`\n"
        "- **`CARD-09` 心情** "
        "`[tier: medium | route: parallel | scope: plugins/mood.b | depends: CARD-07]`\n"
        "## Done\n"
        "- **`CARD-07` 前置链路**：已完成\n"
    )
    ok_res = mod.validate_routing(
        clean_board, cfg, profile="antigravity", selected_cards=["CARD-08", "CARD-09"]
    )
    assert ok_res["ok"] is True
    assert ok_res["parallel_batch"] == ["CARD-08", "CARD-09"]
    assert ok_res["resolved_models"] == {
        "CARD-08": "Gemini Neon (Medium)",
        "CARD-09": "Gemini Neon (Medium)",
    }

    # 2. Disabled tier (claude-code high: disabled) is blocked with ROUTE-04
    high_board = (
        "## Todo\n"
        "- **`CARD-H` 架构重构** "
        "`[tier: high | route: single | scope: apps/host | depends: none]`\n"
        "## Done\n"
    )
    disabled_res = mod.validate_routing(
        high_board, cfg, profile="claude-code", selected_cards=["CARD-H"]
    )
    assert disabled_res["ok"] is False
    assert {v["code"] for v in disabled_res["violations"]} == {"ROUTE-04"}

    # 3. ROUTE-01: parent-child overlapping scope is blocked
    overlap_board = (
        "## Todo\n"
        "- **`CARD-A` 改前端** "
        "`[tier: medium | route: parallel | scope: apps/client | depends: none]`\n"
        "- **`CARD-B` 改外壳** "
        "`[tier: medium | route: parallel | scope: apps/client/src/shell | depends: none]`\n"
        "## Done\n"
    )
    r1 = mod.validate_routing(
        overlap_board, cfg, profile="antigravity", selected_cards=["CARD-A", "CARD-B"]
    )
    assert r1["ok"] is False
    assert {v["code"] for v in r1["violations"]} == {"ROUTE-01"}

    # 4. ROUTE-02: unmet dependency is blocked
    unmet_board = (
        "## Todo\n"
        "- **`CARD-10` 依赖未就绪** "
        "`[tier: medium | route: single | scope: plugins/chat | depends: CARD-09]`\n"
        "## Done\n"
    )
    r2 = mod.validate_routing(unmet_board, cfg, profile="antigravity", selected_cards=["CARD-10"])
    assert r2["ok"] is False
    assert "ROUTE-02" in {v["code"] for v in r2["violations"]}

    # 5. ROUTE-03: exceeding max_parallel_subagents (2) is blocked
    too_many_board = (
        "## Todo\n"
        "- **`C1` a** `[tier: medium | route: parallel | scope: plugins/a | depends: none]`\n"
        "- **`C2` b** `[tier: medium | route: parallel | scope: plugins/b | depends: none]`\n"
        "- **`C3` c** `[tier: medium | route: parallel | scope: plugins/c | depends: none]`\n"
        "## Done\n"
    )
    r3 = mod.validate_routing(
        too_many_board, cfg, profile="antigravity", selected_cards=["C1", "C2", "C3"]
    )
    assert r3["ok"] is False
    assert "ROUTE-03" in {v["code"] for v in r3["violations"]}

    # 6. ROUTE-04: missing scope or unknown tier is blocked
    bad_meta_board = (
        "## Todo\n"
        "- **`C4` 缺配置** `[tier: ultra | route: single | scope: | depends: none]`\n"
        "## Done\n"
    )
    r4 = mod.validate_routing(bad_meta_board, cfg, profile="antigravity", selected_cards=["C4"])
    assert r4["ok"] is False
    assert len([v for v in r4["violations"] if v["code"] == "ROUTE-04"]) == 2


def test_route_check_quota_fallback_chain_and_route_05_mid_card_switch() -> None:
    """[额度降级与保缓存] 主模型无额度自动顺延备选链，全链耗尽触发 ROUTE-QUOTA；拦截 ROUTE-05"""
    mod = _load_route_check()
    cfg = mod.parse_simple_yaml(mod.get_default_routing_yaml())
    board = (
        "## Todo\n"
        "- **`CARD-H` 架构攻坚** "
        "`[tier: high | route: single | scope: apps/host | depends: none]`\n"
        "## Done\n"
    )

    # Primary exhausted -> falls back to second model in chain
    fb_res = mod.validate_routing(
        board,
        cfg,
        profile="antigravity",
        selected_cards=["CARD-H"],
        exhausted_models={"Gemini Carbon (High)"},
    )
    assert fb_res["ok"] is True
    assert fb_res["resolved_models"]["CARD-H"] == "Gemini Neon (XHigh)"

    # All models in chain exhausted -> trips ROUTE-QUOTA
    quota_res = mod.validate_routing(
        board,
        cfg,
        profile="antigravity",
        selected_cards=["CARD-H"],
        exhausted_models={"Gemini Carbon (High)", "Gemini Neon (XHigh)", "pro"},
    )
    assert quota_res["ok"] is False
    assert {v["code"] for v in quota_res["violations"]} == {"ROUTE-QUOTA"}

    # ROUTE-05: forbid mid-card switch unless medium -> high with >= 2 consecutive failures
    blocked = mod.check_mid_card_switch(
        cfg, current_tier="medium", next_tier="high", consecutive_failures=1
    )
    assert len(blocked) == 1
    assert blocked[0].code == "ROUTE-05"

    allowed = mod.check_mid_card_switch(
        cfg, current_tier="medium", next_tier="high", consecutive_failures=2
    )
    assert allowed == []


def test_route_check_low_tier_fail_fast_escalation() -> None:
    """[轻量写入与 Fail-Fast] low 简单写入卡合法路由，且失败 1 次即允许升档 medium"""
    mod = _load_route_check()
    cfg = mod.parse_simple_yaml(mod.get_default_routing_yaml())

    # 1. Simple deterministic write card on tier: low resolves to low chain
    low_board = (
        "## Todo\n"
        "- **`CARD-DOC` 更新 README 使用说明** "
        "`[tier: low | route: single | scope: README.md | depends: none]`\n"
        "## Done\n"
    )
    res = mod.validate_routing(low_board, cfg, profile="antigravity", selected_cards=["CARD-DOC"])
    assert res["ok"] is True
    assert res["resolved_models"]["CARD-DOC"] == "Gemini Helium (Low)"

    # 2. ROUTE-05: low -> medium blocked at 0 failures, allowed at 1 failure (Fail-Fast)
    blocked_zero = mod.check_mid_card_switch(
        cfg, current_tier="low", next_tier="medium", consecutive_failures=0
    )
    assert len(blocked_zero) == 1
    assert blocked_zero[0].code == "ROUTE-05"

    allowed_fast = mod.check_mid_card_switch(
        cfg, current_tier="low", next_tier="medium", consecutive_failures=1
    )
    assert allowed_fast == []

    # 3. ROUTE-05: low -> high direct tier jump remains blocked
    blocked_jump = mod.check_mid_card_switch(
        cfg, current_tier="low", next_tier="high", consecutive_failures=1
    )
    assert len(blocked_jump) == 1
    assert blocked_jump[0].code == "ROUTE-05"


def test_parse_target_spec_and_pluggable_runner_priority(tmp_path: Path) -> None:
    """[可插拔外部执行器] 通用 <runner>:<model> 解析与 medium/low 优先外部执行器路由"""
    mod = _load_route_check()

    assert mod.parse_target_spec("Gemini Neon (Medium)") == mod.TargetSpec(
        runner="native", model="Gemini Neon (Medium)", raw="Gemini Neon (Medium)"
    )
    assert mod.parse_target_spec("ext-worker:Neon") == mod.TargetSpec(
        runner="ext-worker", model="Neon", raw="ext-worker:Neon"
    )
    assert mod.parse_target_spec("ext-worker", known_runners=frozenset({"ext-worker"})) == (
        mod.TargetSpec(runner="ext-worker", model="", raw="ext-worker")
    )

    runners_dir = tmp_path / "runners"
    runners_dir.mkdir()
    (runners_dir / "ext_worker.py").write_text(
        'RUNNER_NAME = "ext-worker"\n'
        'EXCLUDE_ENTRIES = (".ext-task/",)\n'
        'def probe(project_dir=None):\n    return True, "ok"\n',
        encoding="utf-8",
    )
    discovered = mod.discover_runners(runners_dir)
    assert "ext-worker" in discovered
    assert discovered["ext-worker"].exclude_entries == (".ext-task/",)

    cfg = mod.parse_simple_yaml(
        "version: 1\n"
        "profiles:\n"
        "  antigravity:\n"
        '    high: "Gemini Carbon (High), pro"\n'
        '    medium: "ext-worker:Neon, Gemini Neon (Medium), flash"\n'
        '    low: "ext-worker:Neon, Gemini Helium (Low)"\n'
    )
    board = (
        "## Todo\n"
        "- **`C-H` 架构** `[tier: high | route: single | scope: src/core | depends: none]`\n"
        "- **`C-M` 功能** `[tier: medium | route: single | scope: src/app | depends: none]`\n"
        "- **`C-L` 文档** `[tier: low | route: single | scope: README.md | depends: none]`\n"
        "## Done\n"
    )
    res = mod.validate_routing(
        board,
        cfg,
        profile="antigravity",
        selected_cards=["C-H", "C-M", "C-L"],
        project_dir=tmp_path,
        runners=discovered,
    )
    assert res["ok"] is True
    assert res["resolved_targets"]["C-H"] == {
        "runner": "native",
        "model": "Gemini Carbon (High)",
        "raw": "Gemini Carbon (High)",
    }
    assert res["resolved_targets"]["C-M"] == {
        "runner": "ext-worker",
        "model": "Neon",
        "raw": "ext-worker:Neon",
    }
    assert res["resolved_targets"]["C-L"] == {
        "runner": "ext-worker",
        "model": "Neon",
        "raw": "ext-worker:Neon",
    }
    assert res["runner_fallbacks"] == {}


def test_pluggable_runner_preflight_fallback_and_exhausted_skip(tmp_path: Path) -> None:
    """[探活降级] 外部执行器探活失败/缺失/跳过时顺延原生模型，全尽触发 ROUTE-QUOTA"""
    mod = _load_route_check()
    runners_dir = tmp_path / "runners"
    runners_dir.mkdir()
    (runners_dir / "ext_worker.py").write_text(
        'RUNNER_NAME = "ext-worker"\n'
        'def probe(project_dir=None):\n    return False, "目录未挂载"\n',
        encoding="utf-8",
    )
    discovered = mod.discover_runners(runners_dir)

    cfg = mod.parse_simple_yaml(
        "version: 1\n"
        "profiles:\n"
        "  antigravity:\n"
        '    medium: "ext-worker:Neon, Gemini Neon (Medium), flash"\n'
        '    low: "missing-runner:Fast, Gemini Helium (Low)"\n'
    )
    board = (
        "## Todo\n"
        "- **`C-M` 常规卡** `[tier: medium | route: single | scope: src/a | depends: none]`\n"
        "- **`C-L` 轻量卡** `[tier: low | route: single | scope: src/b | depends: none]`\n"
        "## Done\n"
    )

    # 1. Probe returns False -> auto-fallback to native model with recorded reason
    fb_res = mod.validate_routing(
        board,
        cfg,
        profile="antigravity",
        selected_cards=["C-M", "C-L"],
        project_dir=tmp_path,
        runners=discovered,
    )
    assert fb_res["ok"] is True
    assert fb_res["resolved_models"]["C-M"] == "Gemini Neon (Medium)"
    assert fb_res["resolved_targets"]["C-M"]["runner"] == "native"
    assert fb_res["runner_fallbacks"]["C-M"][0]["reason"] == "目录未挂载"
    assert fb_res["resolved_models"]["C-L"] == "Gemini Helium (Low)"
    assert "未找到外部执行器适配器" in fb_res["runner_fallbacks"]["C-L"][0]["reason"]

    # 2. --exhausted <runner> skips all candidates for that runner even without preflight
    skip_res = mod.validate_routing(
        board,
        cfg,
        profile="antigravity",
        selected_cards=["C-M"],
        exhausted_models={"ext-worker"},
        runners=discovered,
    )
    assert skip_res["ok"] is True
    assert skip_res["resolved_models"]["C-M"] == "Gemini Neon (Medium)"

    # 3. All candidates unavailable/exhausted -> ROUTE-QUOTA
    quota_res = mod.validate_routing(
        board,
        cfg,
        profile="antigravity",
        selected_cards=["C-M"],
        exhausted_models={"Gemini Neon (Medium)", "flash"},
        project_dir=tmp_path,
        runners=discovered,
    )
    assert quota_res["ok"] is False
    assert {v["code"] for v in quota_res["violations"]} == {"ROUTE-QUOTA"}
