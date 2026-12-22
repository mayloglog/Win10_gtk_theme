#!/usr/bin/env bash
# 设置 Win10 主题标题栏颜色
# 用法: ./set-titlebar-color.sh [序号1-35|#RRGGBB|颜色名|default]
#       ./set-titlebar-color.sh --list
#       ./set-titlebar-color.sh --gui
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"

if [[ "${1:-}" == "--gui" ]]; then
  exec /usr/bin/python3 "$DIR/choose-titlebar-color.py"
fi

exec python3 "$DIR/apply-titlebar-color.py" "$@"
