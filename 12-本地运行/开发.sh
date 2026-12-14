#!/usr/bin/env bash
# 在桌面工程中执行多屏连的自检、前端构建和启动。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/02-前端多端/desktop"
case "${1:-check}" in
  setup) npm ci ;;
  check) python3 scripts/check_repo.py ;;
  web) npm run build ;;
  open) exec open "$ROOT/屏幕连接助手.app" ;;
  *) echo "用法：bash 12-本地运行/开发.sh [setup|check|web|open]" >&2; exit 2 ;;
esac
