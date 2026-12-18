#!/usr/bin/env bash
set -euo pipefail

PLUGIN_NAME="ai-engineering-rail"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_DIR="${HOME}/.gemini/config/plugins/${PLUGIN_NAME}"

if [[ "${1:-}" == "--uninstall" ]]; then
  if [[ -L "$TARGET_DIR" ]]; then
    rm "$TARGET_DIR"
    echo "[uninstall] 已移除软链: ${TARGET_DIR}"
  elif [[ -e "$TARGET_DIR" ]]; then
    echo "[uninstall] 目标不是软链，为安全起见未删除: ${TARGET_DIR}" >&2
    exit 1
  else
    echo "[uninstall] 未发现已安装的插件: ${TARGET_DIR}"
  fi
  exit 0
fi

mkdir -p "$(dirname "$TARGET_DIR")"
if [[ -L "$TARGET_DIR" ]]; then
  CURRENT="$(readlink "$TARGET_DIR")"
  if [[ "$CURRENT" == "$REPO_DIR" ]]; then
    echo "[install] 插件已安装并指向当前仓库: ${TARGET_DIR} -> ${REPO_DIR}"
    exit 0
  fi
  ln -sfn "$REPO_DIR" "$TARGET_DIR"
  echo "[install] 已更新软链: ${TARGET_DIR} -> ${REPO_DIR}"
elif [[ -e "$TARGET_DIR" ]]; then
  echo "[install] 目标路径已存在且非软链，请先手动备份或移走: ${TARGET_DIR}" >&2
  exit 1
else
  ln -s "$REPO_DIR" "$TARGET_DIR"
  echo "[install] 已安装全局插件: ${TARGET_DIR} -> ${REPO_DIR}"
fi
echo "提示：在 Antigravity 插件管理页启用 ai-engineering-rail 即可生效。"
