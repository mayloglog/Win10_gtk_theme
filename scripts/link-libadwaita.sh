#!/usr/bin/env bash
# Link a Win10 theme's GTK4 stylesheet to ~/.config/gtk-4.0 so libadwaita
# applications (gnome-calculator, gnome-control-center, ...) use the theme.
# libadwaita applies its own Adwaita stylesheet at a higher priority than the
# gtk-theme provider; a user stylesheet in ~/.config/gtk-4.0 overrides it.
set -euo pipefail

CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/gtk-4.0"
UNINSTALL=0

usage() {
cat << EOF
Usage: $0 [THEME_NAME] [OPTION]

将指定主题的 gtk-4.0 样式链接到 $CONFIG_DIR，使 libadwaita 应用
（如 gnome-calculator）应用本主题。不传 THEME_NAME 时自动读取当前主题。

参数:
  THEME_NAME      主题目录名，例如 Win10-24-Blue-Grey（可选）
  -u, --uninstall 移除 ~/.config/gtk-4.0 下的链接
  -h, --help      显示帮助

示例:
  ./scripts/link-libadwaita.sh
  ./scripts/link-libadwaita.sh Win10-24-Blue-Grey
  ./scripts/link-libadwaita.sh -u
EOF
}

THEME=""
for arg in "$@"; do
  case "$arg" in
    -u|--uninstall) UNINSTALL=1 ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "错误: 未知参数 $arg" >&2; usage; exit 1 ;;
    *) [[ -z "$THEME" ]] || { echo "错误: 只能指定一个主题名" >&2; exit 1; }; THEME="$arg" ;;
  esac
done

if [[ "$UNINSTALL" -eq 1 ]]; then
  for item in assets gtk.css gtk-dark.css; do
    if [[ -L "$CONFIG_DIR/$item" ]]; then
      rm -f -- "$CONFIG_DIR/$item"
      echo "已移除链接: $CONFIG_DIR/$item"
    fi
  done
  echo "完成。请重启 libadwaita 应用以恢复默认样式。"
  exit 0
fi

if [[ -z "$THEME" ]]; then
  for schema in org.cinnamon.desktop.interface org.gnome.desktop.interface; do
    THEME="$(gsettings get "$schema" gtk-theme 2>/dev/null | tr -d "'" || true)"
    [[ -n "$THEME" ]] && break
  done
fi

if [[ -z "$THEME" ]]; then
  echo "错误: 无法确定当前主题，请显式传入主题名，例如: $0 Win10-24-Blue-Grey" >&2
  exit 1
fi

if [[ "$EUID" -eq 0 ]]; then
  CANDIDATES=("/usr/share/themes")
else
  CANDIDATES=()
  [[ -n "${XDG_DATA_HOME:-}" ]] && CANDIDATES+=("$XDG_DATA_HOME/themes")
  CANDIDATES+=("$HOME/.themes" "$HOME/.local/share/themes" "/usr/share/themes")
fi

SRC=""
for dir in "${CANDIDATES[@]}"; do
  if [[ -d "$dir/$THEME/gtk-4.0" ]]; then
    SRC="$dir/$THEME/gtk-4.0"
    break
  fi
done
if [[ -z "$SRC" ]]; then
  echo "错误: 在以下目录中找不到主题 $THEME 的 gtk-4.0:" >&2
  printf '  %s\n' "${CANDIDATES[@]}" >&2
  exit 1
fi

mkdir -p "$CONFIG_DIR"
for item in assets gtk.css gtk-dark.css; do
  if [[ -e "$CONFIG_DIR/$item" || -L "$CONFIG_DIR/$item" ]]; then
    if [[ -L "$CONFIG_DIR/$item" || -f "$CONFIG_DIR/$item" ]]; then
      rm -f -- "$CONFIG_DIR/$item"
    else
      echo "错误: $CONFIG_DIR/$item 是非链接目录，请先手动移走" >&2
      exit 1
    fi
  fi
  ln -s "$SRC/$item" "$CONFIG_DIR/$item"
  echo "链接: $CONFIG_DIR/$item -> $SRC/$item"
done

echo "完成。请重启 gnome-calculator 等 GTK4/libadwaita 应用；卸载链接请运行: $0 -u"
