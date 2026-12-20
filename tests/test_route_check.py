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
