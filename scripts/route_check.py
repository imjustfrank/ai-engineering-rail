"""0-Token language-agnostic routing validator for ai-engineering-rail.

Reads a minimal 2-level user YAML config (`~/.config/ai-engineering-rail/routing.yml`,
initialized from `config/routing.default.yml`) and a repository's `kanban/BOARD.md`
using Python 3 stdlib only (zero third-party deps), enforcing 5 routing guardrails
plus quota-exhaustion fallback resolution:
  - ROUTE-01: Overlapping or parent-child `scope` among parallel cards -> deny.
  - ROUTE-02: Unmet `depends` (not yet in `## Done`) -> deny.
  - ROUTE-03: Parallel batch size exceeds `max_parallel_subagents` -> deny.
  - ROUTE-04: Missing `scope`, disabled tier, or missing tier mapping -> deny.
  - ROUTE-05: Mid-card model switch before `escalate_after_failures` -> deny.
  - ROUTE-QUOTA: All models in a tier's fallback chain are exhausted -> stop & ask human.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DEFAULT_ROUTING_CONFIG_PATH = Path.home() / ".config" / "ai-engineering-rail" / "routing.yml"
REPO_DEFAULT_TEMPLATE_PATH = (
    Path(__file__).resolve().parent.parent / "config" / "routing.default.yml"
)
RUNNERS_DIR = Path(__file__).resolve().parent / "runners"

VALID_TIERS = frozenset({"high", "medium", "low"})
DISABLED_VALUES = frozenset({"disabled", "none", "off", "false"})
RUNNER_SLUG_RE = re.compile(r"^[a-z][a-z0-9_-]*$")

CARD_ID_RE = re.compile(r"\*\*`([A-Z][A-Z0-9_-]+)`")
META_BLOCK_RE = re.compile(r"`\[([^\]]+)\]`")


@dataclass(frozen=True)
class TargetSpec:
    runner: str
    model: str
    raw: str


@dataclass(frozen=True)
class RunnerAdapter:
    name: str
    path: Path
    exclude_entries: tuple[str, ...]
    module: Any


@dataclass(frozen=True)
class BoardCard:
    card_id: str
    section: str
    tier: str
    route: str
    scopes: tuple[str, ...]
    depends: tuple[str, ...]
    line: int


@dataclass(frozen=True)
class RouteViolation:
    code: str
    message: str
    cards: tuple[str, ...] = ()


def get_default_routing_yaml() -> str:
    """Return the canonical default routing.yml template text from config/routing.default.yml."""
    if REPO_DEFAULT_TEMPLATE_PATH.exists():
        return REPO_DEFAULT_TEMPLATE_PATH.read_text(encoding="utf-8")
    raise FileNotFoundError(f"缺少默认路由模板文件: {REPO_DEFAULT_TEMPLATE_PATH}")


def _strip_inline_comment(value: str) -> str:
    """Strip unquoted `# ...` comment from a YAML scalar string."""
    in_single = False
    in_double = False
    for idx, ch in enumerate(value):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or value[idx - 1].isspace():
                return value[:idx].rstrip()
    return value.rstrip()


def _parse_scalar(raw: str) -> str | int | bool:
    cleaned = _strip_inline_comment(raw).strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in {"'", '"'}:
        return cleaned[1:-1]
    lower = cleaned.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    if re.fullmatch(r"-?\d+", cleaned):
        return int(cleaned)
    return cleaned


def parse_simple_yaml(text: str) -> dict[str, Any]:
    """Parse a minimal 2-level indented key-value YAML document without third-party deps."""
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "\t" in raw_line[: len(raw_line) - len(raw_line.lstrip(" \t"))]:
            raise ValueError(f"routing.yml 第 {lineno} 行禁止使用 Tab 缩进，请改用空格")
        if ":" not in stripped:
            raise ValueError(f"routing.yml 第 {lineno} 行缺少键值分隔符 ':' -> {stripped}")

        indent = len(raw_line) - len(raw_line.lstrip(" "))
        key_raw, _, val_raw = stripped.partition(":")
        key = key_raw.strip()
        if not key:
            raise ValueError(f"routing.yml 第 {lineno} 行键名为空")

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        container = stack[-1][1]

        val_clean = _strip_inline_comment(val_raw).strip()
        if not val_clean:
            nested: dict[str, Any] = {}
            container[key] = nested
            stack.append((indent, nested))
        else:
            container[key] = _parse_scalar(val_raw)

    return root


def load_routing_config(config_path: Path | None = None) -> dict[str, Any]:
    """Load user routing.yml if present; otherwise fall back to config/routing.default.yml."""
    target = config_path or DEFAULT_ROUTING_CONFIG_PATH
    if target.exists():
        return parse_simple_yaml(target.read_text(encoding="utf-8"))
    return parse_simple_yaml(get_default_routing_yaml())


def parse_model_chain(raw_value: Any) -> list[str]:
    """Parse a comma-separated fallback model chain; return [] when disabled or empty."""
    if raw_value is None or raw_value is False:
        return []
    text = str(raw_value).strip()
    if not text or text.lower() in DISABLED_VALUES:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def discover_runners(runners_dir: Path = RUNNERS_DIR) -> dict[str, RunnerAdapter]:
    """Dynamically discover pluggable external runner adapters under `scripts/runners/*.py`."""
    adapters: dict[str, RunnerAdapter] = {}
    if not runners_dir.is_dir():
        return adapters
    for runner_file in sorted(runners_dir.glob("*.py")):
        if runner_file.name.startswith("_"):
            continue
        mod_name = f"rail_ext_runner_{runner_file.stem}"
        spec = importlib.util.spec_from_file_location(mod_name, runner_file)
        if spec is None or spec.loader is None:
            continue
        mod = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = mod
        spec.loader.exec_module(mod)
        fallback_name = runner_file.stem.replace("_", "-").lower()
        name = str(getattr(mod, "RUNNER_NAME", fallback_name)).strip().lower()
        if not name or not RUNNER_SLUG_RE.match(name):
            continue
        raw_excludes = getattr(mod, "EXCLUDE_ENTRIES", ())
        excludes = tuple(str(item) for item in raw_excludes if str(item).strip())
        adapters[name] = RunnerAdapter(
            name=name,
            path=runner_file,
            exclude_entries=excludes,
            module=mod,
        )
    return adapters


def parse_target_spec(
    raw: str,
    known_runners: frozenset[str] = frozenset(),
) -> TargetSpec:
    """Parse `<runner>:<model>` (or bare known runner) into a structured TargetSpec."""
    cleaned = raw.strip()
    if ":" in cleaned:
        prefix, _, rest = cleaned.partition(":")
        slug = prefix.strip().lower()
        if RUNNER_SLUG_RE.match(slug):
            return TargetSpec(runner=slug, model=rest.strip(), raw=cleaned)
    if cleaned.lower() in known_runners:
        return TargetSpec(runner=cleaned.lower(), model="", raw=cleaned)
    return TargetSpec(runner="native", model=cleaned, raw=cleaned)


def select_available_model(
    chain: list[str],
    exhausted_models: set[str] | None = None,
) -> tuple[str | None, list[str]]:
    """Pick the first non-exhausted model from chain and return (selected, skipped_exhausted)."""
    exhausted = {m.strip().lower() for m in (exhausted_models or set()) if m.strip()}
    skipped: list[str] = []
    for candidate in chain:
        if candidate.lower() in exhausted:
            skipped.append(candidate)
            continue
        return candidate, skipped
    return None, skipped


def select_available_target(
    chain: list[str],
    exhausted_models: set[str] | None = None,
    *,
    project_dir: Path | None = None,
    runners: dict[str, RunnerAdapter] | None = None,
    probe_cache: dict[str, tuple[bool, str]] | None = None,
) -> tuple[TargetSpec | None, list[str], list[dict[str, str]]]:
    """Pick the first available target in chain with optional 0-Token external runner preflight."""
    known_runners = frozenset(runners.keys()) if runners else frozenset()
    exhausted = {m.strip().lower() for m in (exhausted_models or set()) if m.strip()}
    cache = probe_cache if probe_cache is not None else {}
    skipped: list[str] = []
    fallbacks: list[dict[str, str]] = []

    for candidate in chain:
        spec = parse_target_spec(candidate, known_runners=known_runners)
        if spec.raw.lower() in exhausted or (spec.runner != "native" and spec.runner in exhausted):
            skipped.append(candidate)
            continue

        if project_dir is not None and spec.runner != "native":
            if spec.runner not in cache:
                adapter = runners.get(spec.runner) if runners else None
                if adapter is None:
                    cache[spec.runner] = (
                        False,
                        f"未找到外部执行器适配器 scripts/runners/{spec.runner}.py",
                    )
                else:
                    probe_fn = getattr(adapter.module, "probe", None)
                    if callable(probe_fn):
                        probe_res = probe_fn(project_dir)
                        cache[spec.runner] = (bool(probe_res[0]), str(probe_res[1]))
                    else:
                        cache[spec.runner] = (True, "ok")
            ok, reason = cache[spec.runner]
            if not ok:
                fallbacks.append({"target": candidate, "runner": spec.runner, "reason": reason})
                skipped.append(candidate)
                continue

        return spec, skipped, fallbacks

    return None, skipped, fallbacks


def _normalize_scope(raw: str) -> str:
    cleaned = raw.strip().replace("\\", "/").strip("/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned


def _scopes_overlap(a: str, b: str) -> bool:
    na = _normalize_scope(a)
    nb = _normalize_scope(b)
    if not na or not nb:
        return False
    return na == nb or na.startswith(f"{nb}/") or nb.startswith(f"{na}/")


def parse_board_cards(board_text: str) -> tuple[list[BoardCard], set[str]]:
    """Parse tagged cards and Done card IDs from kanban/BOARD.md."""
    section = ""
    cards: list[BoardCard] = []
    done_ids: set[str] = set()

    for lineno, line in enumerate(board_text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("## "):
            section = stripped[3:].strip()
            continue

        id_match = CARD_ID_RE.search(stripped)
        if not id_match:
            continue
        card_id = id_match.group(1)
        if section.lower() == "done":
            done_ids.add(card_id)
            continue

        meta_match = META_BLOCK_RE.search(stripped)
        if not meta_match:
            continue

        fields: dict[str, str] = {}
        for part in meta_match.group(1).split("|"):
            if ":" not in part:
                continue
            k, _, v = part.partition(":")
            fields[k.strip().lower()] = v.strip()

        raw_scopes = fields.get("scope", "")
        scopes = tuple(
            _normalize_scope(s)
            for s in raw_scopes.split(",")
            if s.strip() and s.strip().lower() != "none"
        )
        raw_deps = fields.get("depends", "")
        depends = tuple(
            d.strip() for d in raw_deps.split(",") if d.strip() and d.strip().lower() != "none"
        )

        cards.append(
            BoardCard(
                card_id=card_id,
                section=section,
                tier=fields.get("tier", "").lower(),
                route=fields.get("route", "single").lower(),
                scopes=scopes,
                depends=depends,
                line=lineno,
            )
        )

    return cards, done_ids


def check_mid_card_switch(
    config: dict[str, Any],
    *,
    current_tier: str,
    next_tier: str,
    consecutive_failures: int,
) -> list[RouteViolation]:
    """Validate ROUTE-05: forbid mid-card model switching unless escalation threshold is met."""
    if not current_tier or not next_tier or current_tier == next_tier:
        return []
    allow_switch = bool(config.get("allow_mid_card_model_switch", False))
    low_threshold = int(config.get("low_escalate_after_failures", 1))
    threshold = int(config.get("escalate_after_failures", 2))
    if allow_switch:
        return []
    if current_tier == "low" and next_tier == "medium" and consecutive_failures >= low_threshold:
        return []
    if current_tier == "medium" and next_tier == "high" and consecutive_failures >= threshold:
        return []
    return [
        RouteViolation(
            code="ROUTE-05",
            message=(
                f"禁止单卡中途切换模型 ({current_tier} -> {next_tier}) 以免打断 Prompt Cache；"
                f"仅允许 low 失败 >= {low_threshold} 次 Fail-Fast 升档为 medium，"
                f"或 medium 同错连败 >= {threshold} 次自动升档为 high"
                f"（当前连续失败 {consecutive_failures} 次）。"
            ),
        )
    ]


def validate_routing(
    board_text: str,
    config: dict[str, Any],
    *,
    profile: str = "antigravity",
    selected_cards: list[str] | None = None,
    exhausted_models: set[str] | None = None,
    project_dir: Path | None = None,
    runners: dict[str, RunnerAdapter] | None = None,
) -> dict[str, Any]:
    """Validate routing contracts (ROUTE-01..04 & ROUTE-QUOTA) and resolve model fallback chains."""
    all_cards, done_ids = parse_board_cards(board_text)
    card_map = {c.card_id: c for c in all_cards}
    violations: list[RouteViolation] = []

    if selected_cards:
        targets: list[BoardCard] = []
        for cid in selected_cards:
            if cid not in card_map:
                violations.append(
                    RouteViolation(
                        code="ROUTE-04",
                        message=f"卡片 `{cid}` 未在看板 Todo/In Progress 中声明标准路由契约标签。",
                        cards=(cid,),
                    )
                )
            else:
                targets.append(card_map[cid])
    else:
        targets = [c for c in all_cards if c.section.lower() in {"todo", "in progress"}]

    profiles = config.get("profiles")
    profile_map = profiles.get(profile) if isinstance(profiles, dict) else None
    max_parallel = int(config.get("max_parallel_subagents", 3))
    active_runners = discover_runners() if runners is None else runners
    probe_cache: dict[str, tuple[bool, str]] = {}

    resolved_models: dict[str, str] = {}
    resolved_targets: dict[str, dict[str, str]] = {}
    resolved_chains: dict[str, list[str]] = {}
    runner_fallbacks: dict[str, list[dict[str, str]]] = {}
    parallel_candidates: list[BoardCard] = []

    for card in targets:
        # ROUTE-04: scope & tier mapping (including disabled check)
        if not card.scopes:
            violations.append(
                RouteViolation(
                    code="ROUTE-04",
                    message=f"卡片 `{card.card_id}` 缺少非空 `scope` 文件域声明。",
                    cards=(card.card_id,),
                )
            )
        if card.tier not in VALID_TIERS:
            violations.append(
                RouteViolation(
                    code="ROUTE-04",
                    message=(
                        f"卡片 `{card.card_id}` 的档位 `{card.tier or '<empty>'}` 不合法，"
                        "必须为 high / medium / low 之一。"
                    ),
                    cards=(card.card_id,),
                )
            )
        elif not isinstance(profile_map, dict):
            violations.append(
                RouteViolation(
                    code="ROUTE-04",
                    message=f"routing.yml 中未找到工具配置 profiles.{profile}。",
                    cards=(card.card_id,),
                )
            )
        else:
            raw_tier_val = profile_map.get(card.tier)
            chain = parse_model_chain(raw_tier_val)
            if not chain:
                violations.append(
                    RouteViolation(
                        code="ROUTE-04",
                        message=(
                            f"工具 `{profile}` 未启用或已禁用 `{card.tier}` 档位"
                            f"（配置值：{raw_tier_val!r}），请切换工具或调整档位。"
                        ),
                        cards=(card.card_id,),
                    )
                )
            else:
                resolved_chains[card.card_id] = chain
                chosen_spec, skipped, card_fallbacks = select_available_target(
                    chain,
                    exhausted_models,
                    project_dir=project_dir,
                    runners=active_runners,
                    probe_cache=probe_cache,
                )
                if card_fallbacks:
                    runner_fallbacks[card.card_id] = card_fallbacks
                if chosen_spec is None:
                    violations.append(
                        RouteViolation(
                            code="ROUTE-QUOTA",
                            message=(
                                f"卡片 `{card.card_id}` 的 `{card.tier}` 档位备选链"
                                f"（{', '.join(skipped)}）已全部无额度或不可用，"
                                "请切换模型或检查环境。"
                            ),
                            cards=(card.card_id,),
                        )
                    )
                else:
                    resolved_models[card.card_id] = chosen_spec.raw
                    resolved_targets[card.card_id] = asdict(chosen_spec)

        # ROUTE-02: dependencies must be in Done
        unmet = [dep for dep in card.depends if dep not in done_ids]
        if unmet and (selected_cards is not None or card.section.lower() == "in progress"):
            violations.append(
                RouteViolation(
                    code="ROUTE-02",
                    message=(
                        f"卡片 `{card.card_id}` 前置依赖尚未完成（未在 Done 列）: "
                        f"{', '.join(unmet)}"
                    ),
                    cards=(card.card_id,),
                )
            )

        if card.route == "parallel" and not unmet:
            parallel_candidates.append(card)

    # ROUTE-03: concurrency limit
    if len(parallel_candidates) > max_parallel:
        ids = tuple(c.card_id for c in parallel_candidates)
        violations.append(
            RouteViolation(
                code="ROUTE-03",
                message=(
                    f"并行派发卡片数 ({len(parallel_candidates)}) 超过 "
                    f"max_parallel_subagents={max_parallel} 上限，请分批限流。"
                ),
                cards=ids,
            )
        )

    # ROUTE-01: scope overlap or parent-child containment among parallel cards
    for idx, left in enumerate(parallel_candidates):
        for right in parallel_candidates[idx + 1 :]:
            overlaps = [
                (ls, rs) for ls in left.scopes for rs in right.scopes if _scopes_overlap(ls, rs)
            ]
            if overlaps:
                pair_desc = ", ".join(f"{ls} <-> {rs}" for ls, rs in overlaps)
                violations.append(
                    RouteViolation(
                        code="ROUTE-01",
                        message=(
                            f"并行卡片 `{left.card_id}` 与 `{right.card_id}` 的 scope 存在重叠/包含"
                            f"（{pair_desc}），已拦截并行派发，请降级为 single 串行执行。"
                        ),
                        cards=(left.card_id, right.card_id),
                    )
                )

    return {
        "ok": len(violations) == 0,
        "profile": profile,
        "checked_cards": [c.card_id for c in targets],
        "parallel_batch": [c.card_id for c in parallel_candidates],
        "resolved_models": resolved_models,
        "resolved_targets": resolved_targets,
        "resolved_chains": resolved_chains,
        "runner_fallbacks": runner_fallbacks,
        "violations": [asdict(v) for v in violations],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="0-Token routing guardrail checker")
    parser.add_argument("--board", default="kanban/BOARD.md", help="Path to kanban/BOARD.md")
    parser.add_argument("--config", default="", help="Path to routing.yml (default: user config)")
    parser.add_argument("--profile", default="antigravity", help="Active tool profile name")
    parser.add_argument("--cards", default="", help="Comma-separated card IDs to validate")
    parser.add_argument(
        "--exhausted",
        default="",
        help="Comma-separated model or runner names currently unavailable for fallback selection",
    )
    parser.add_argument(
        "--project-dir",
        default="",
        help="Project directory for 0-Token external runner preflight & auto-fallback",
    )
    parser.add_argument("--current-tier", default="", help="Current tier for ROUTE-05 check")
    parser.add_argument("--next-tier", default="", help="Target tier for ROUTE-05 check")
    parser.add_argument("--consecutive-failures", type=int, default=0, help="Failure count")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    args = parser.parse_args()

    cfg_path = Path(args.config).expanduser() if args.config else None
    try:
        config = load_routing_config(cfg_path)
    except (ValueError, FileNotFoundError) as exc:
        print(f"[route_check] 配置解析失败: {exc}", file=sys.stderr)
        return 1

    if args.current_tier and args.next_tier:
        sw_violations = check_mid_card_switch(
            config,
            current_tier=args.current_tier,
            next_tier=args.next_tier,
            consecutive_failures=args.consecutive_failures,
        )
        res = {"ok": len(sw_violations) == 0, "violations": [asdict(v) for v in sw_violations]}
        if args.as_json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        elif sw_violations:
            for v in sw_violations:
                print(f"[{v.code}] {v.message}", file=sys.stderr)
        else:
            print("[route_check] OK: 模型切换符合 ROUTE-05 规范。")
        return 0 if res["ok"] else 1

    board_path = Path(args.board)
    if not board_path.exists():
        print(f"[route_check] 看板文件不存在: {board_path}", file=sys.stderr)
        return 1

    selected = [c.strip() for c in args.cards.split(",") if c.strip()] or None
    exhausted = {m.strip() for m in args.exhausted.split(",") if m.strip()} or None
    project_dir = Path(args.project_dir).expanduser().resolve() if args.project_dir else None
    result = validate_routing(
        board_path.read_text(encoding="utf-8"),
        config,
        profile=args.profile,
        selected_cards=selected,
        exhausted_models=exhausted,
        project_dir=project_dir,
    )

    if args.as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif result["ok"]:
        print(
            f"[route_check] OK ({result['profile']}): "
            f"已校验 {len(result['checked_cards'])} 张卡，"
            f"可并行批次 {result['parallel_batch']}。"
        )
        for cid, fb_list in result["runner_fallbacks"].items():
            for fb in fb_list:
                print(
                    f"  - [fallback] {cid}: 跳过 {fb['target']} ({fb['reason']}) "
                    f"-> {result['resolved_models'].get(cid, '')}"
                )
    else:
        print("[route_check] 发现路由不合规拦截：", file=sys.stderr)
        for v in result["violations"]:
            print(f"  - [{v['code']}] {v['message']}", file=sys.stderr)

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
