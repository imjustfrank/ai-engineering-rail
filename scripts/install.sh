#!/usr/bin/env bash
set -euo pipefail

PLUGIN_NAME="ai-engineering-rail"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="antigravity"
UNINSTALL=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="${2:-}"
      shift 2
      ;;
    --uninstall)
      UNINSTALL=1
      shift
      ;;
    -h|--help)
      echo "Usage: bash scripts/install.sh [--target antigravity|claude-code|codex|all] [--uninstall]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

case "$TARGET" in
  antigravity|claude-code|codex|all) ;;
  *)
    echo "Unsupported --target: ${TARGET} (expected antigravity|claude-code|codex|all)" >&2
    exit 1
    ;;
esac

link_dir() {
  local src="$1"
  local dst="$2"
  mkdir -p "$(dirname "$dst")"
  if [[ -L "$dst" ]]; then
    ln -sfn "$src" "$dst"
  elif [[ -e "$dst" ]]; then
    echo "[error] 目标已存在且非软链，为安全起见未覆盖: ${dst}" >&2
    exit 1
  else
    ln -s "$src" "$dst"
  fi
}

unlink_dir() {
  local dst="$1"
  if [[ -L "$dst" ]]; then
    rm "$dst"
  fi
}

install_antigravity() {
  local dst="${HOME}/.gemini/config/plugins/${PLUGIN_NAME}"
  if [[ "$UNINSTALL" -eq 1 ]]; then
    unlink_dir "$dst"
    echo "[antigravity] 已卸载插件软链: ${dst}"
  else
    link_dir "$REPO_DIR" "$dst"
    echo "[antigravity] 已安装全局插件: ${dst} -> ${REPO_DIR}"
  fi
}

install_claude_code() {
  local skills_root="${HOME}/.claude/skills"
  local settings_file="${HOME}/.claude/settings.json"
  local guard_cmd="python3 ${REPO_DIR}/scripts/pre_tool_guard.py"

  for skill_dir in "${REPO_DIR}"/skills/*; do
    [[ -d "$skill_dir" ]] || continue
    local name
    name="$(basename "$skill_dir")"
    local dst="${skills_root}/rail-${name}"
    if [[ "$UNINSTALL" -eq 1 ]]; then
      unlink_dir "$dst"
    else
      link_dir "$skill_dir" "$dst"
    fi
  done

  python3 - "$settings_file" "$guard_cmd" "$UNINSTALL" <<'PY'
import json
import shutil
import sys
from pathlib import Path

settings_path = Path(sys.argv[1])
guard_cmd = sys.argv[2]
uninstall = sys.argv[3] == "1"
marker = "pre_tool_guard.py"


def is_rail_hook(item: object) -> bool:
    if not isinstance(item, dict):
        return False
    hooks = item.get("hooks")
    if not isinstance(hooks, list):
        return False
    return any(isinstance(h, dict) and marker in str(h.get("command", "")) for h in hooks)


if uninstall:
    if not settings_path.exists():
        raise SystemExit(0)
    raw = settings_path.read_text(encoding="utf-8").strip()
    if not raw:
        raise SystemExit(0)
    data = json.loads(raw)
    hooks = data.get("hooks")
    if isinstance(hooks, dict) and isinstance(hooks.get("PreToolUse"), list):
        before = len(hooks["PreToolUse"])
        hooks["PreToolUse"] = [h for h in hooks["PreToolUse"] if not is_rail_hook(h)]
        if len(hooks["PreToolUse"]) != before:
            shutil.copy2(settings_path, settings_path.with_suffix(".json.bak"))
            settings_path.write_text(
                json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
else:
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if settings_path.exists():
        shutil.copy2(settings_path, settings_path.with_suffix(".json.bak"))
        raw = settings_path.read_text(encoding="utf-8").strip()
        if raw:
            data = json.loads(raw)
    hooks = data.setdefault("hooks", {})
    pre_list = hooks.setdefault("PreToolUse", [])
    pre_list[:] = [h for h in pre_list if not is_rail_hook(h)]
    pre_list.append(
        {
            "matcher": "Bash|Edit|MultiEdit|Write",
            "hooks": [{"type": "command", "command": guard_cmd}],
        }
    )
    settings_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
PY

  if [[ "$UNINSTALL" -eq 1 ]]; then
    echo "[claude-code] 已卸载 skills 软链与 PreToolUse 护栏钩子。"
  else
    echo "[claude-code] 已安装 skills 软链与 PreToolUse 护栏 -> ${settings_file}"
  fi
}

install_codex() {
  local skills_root="${HOME}/.codex/skills"
  local agents_file="${HOME}/.codex/AGENTS.md"
  local rules_src="${REPO_DIR}/rules/AGENTS.md"

  for skill_dir in "${REPO_DIR}"/skills/*; do
    [[ -d "$skill_dir" ]] || continue
    local name
    name="$(basename "$skill_dir")"
    local dst="${skills_root}/rail-${name}"
    if [[ "$UNINSTALL" -eq 1 ]]; then
      unlink_dir "$dst"
    else
      link_dir "$skill_dir" "$dst"
    fi
  done

  python3 - "$agents_file" "$rules_src" "$UNINSTALL" <<'PY'
import re
import sys
from pathlib import Path

agents_path = Path(sys.argv[1])
rules_src = Path(sys.argv[2])
uninstall = sys.argv[3] == "1"

START = "<!-- ai-engineering-rail:start -->"
END = "<!-- ai-engineering-rail:end -->"
block_re = re.compile(re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.DOTALL)

existing = agents_path.read_text(encoding="utf-8") if agents_path.exists() else ""
cleaned = block_re.sub("", existing).rstrip()

if uninstall:
    if agents_path.exists():
        agents_path.write_text((cleaned + "\n") if cleaned else "", encoding="utf-8")
else:
    agents_path.parent.mkdir(parents=True, exist_ok=True)
    snippet = rules_src.read_text(encoding="utf-8").strip()
    block = f"{START}\n{snippet}\n{END}\n"
    merged = f"{cleaned}\n\n{block}" if cleaned else block
    agents_path.write_text(merged, encoding="utf-8")
PY

  if [[ "$UNINSTALL" -eq 1 ]]; then
    echo "[codex] 已卸载 skills 软链并清理 ~/.codex/AGENTS.md 注入块。"
  else
    echo "[codex] 已安装 skills 软链并安全注入契约块 -> ${agents_file}"
  fi
}

if [[ "$TARGET" == "antigravity" || "$TARGET" == "all" ]]; then
  install_antigravity
fi
if [[ "$TARGET" == "claude-code" || "$TARGET" == "all" ]]; then
  install_claude_code
fi
if [[ "$TARGET" == "codex" || "$TARGET" == "all" ]]; then
  install_codex
fi
