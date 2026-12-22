#!/usr/bin/env bash
# 将全部 Win10 主题（6 个基础变体 + 亮/暗各 35 种 Windows 强调色）编译为 .deb 包
# 其他系统安装后主题位于 /usr/share/themes，可直接在系统主题设置中选择。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PKG="win10-gtk-theme"
VERSION="${1:-1.0}"
ARCH="all"
OUT_DIR="${OUT:-$REPO_DIR}"

usage() {
cat << EOF
Usage: $0 [VERSION]

将 Win10 主题打包为 Debian/Ubuntu 可安装的 .deb 文件（安装到 /usr/share/themes）。

参数:
  VERSION        包版本号，默认 1.0
环境变量:
  OUT            输出目录，默认仓库根目录

依赖: dpkg-deb、python3 + libsass（或 sassc）
示例:
  ./scripts/build-deb.sh 1.0
  OUT=~/Downloads ./scripts/build-deb.sh 1.0
  sudo dpkg -i win10-gtk-theme_1.0_all.deb
EOF
}

[[ "${1:-}" == "-h" || "${1:-}" == "--help" ]] && { usage; exit 0; }

command -v dpkg-deb >/dev/null || { echo "错误: 缺少 dpkg-deb，请先安装 dpkg"; exit 1; }
if ! command -v sassc >/dev/null && ! python3 -c "import sass" 2>/dev/null; then
  echo "错误: 缺少 sassc 或 Python libsass，无法编译主题 CSS"
  echo "      Ubuntu/Debian: sudo apt install sassc python3-sass"
  exit 1
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
STAGE="$WORK/pkg"
THEMES="$STAGE/usr/share/themes"
mkdir -p "$STAGE/DEBIAN" "$THEMES"

echo "== 安装 6 个基础主题到打包目录..."
WIN10_SKIP_COLORS=1 XDG_DATA_HOME="$STAGE/usr/share" bash "$REPO_DIR/install.sh" -n Win10 -d "$THEMES" >/dev/null

echo "== 生成 70 个亮/暗强调色主题..."
XDG_DATA_HOME="$STAGE/usr/share" python3 "$SCRIPT_DIR/generate-color-themes.py" >/dev/null
# 恢复编译用的临时 tweaks 强调色，避免污染仓库
python3 - "$SCRIPT_DIR" <<'PY'
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("atc", os.path.join(sys.argv[1], "apply-titlebar-color.py"))
atc = importlib.util.module_from_spec(spec); spec.loader.exec_module(atc)
atc.set_tweaks_color("#0078D7")
PY

COUNT="$(find "$THEMES" -maxdepth 1 -mindepth 1 -type d | wc -l)"
INSTALLED_KB="$(du -sk "$STAGE/usr" | cut -f1)"

cat > "$STAGE/DEBIAN/control" << EOF
Package: $PKG
Version: $VERSION
Section: themes
Priority: optional
Architecture: $ARCH
Installed-Size: $INSTALLED_KB
Maintainer: Win10-gtk-theme <may@localhost>
Description: Win10-style GTK3/GTK4/Cinnamon theme with 35 Windows accent colors
 Square Win10 titlebars with selectable Windows accent color, based on
 Win11-gtk-theme. Includes 6 base variants and 70 light/dark color themes
 (35 Windows colors each), usable with Cinnamon, GTK3/GTK4 and Muffin.
 HomePage: https://github.com/mayloglog/Win11-gtk-theme
EOF

cp "$REPO_DIR/COPYING" "$STAGE/DEBIAN/copyright"

mkdir -p "$OUT_DIR"
DEB="$OUT_DIR/${PKG}_${VERSION}_${ARCH}.deb"
echo "== 打包 $COUNT 套主题 -> $DEB"
dpkg-deb --build --root-owner-group -Z xz -z 9 "$STAGE" "$DEB" >/dev/null
echo "完成: $DEB ($(du -h "$DEB" | cut -f1))"
echo "安装: sudo dpkg -i $DEB"
