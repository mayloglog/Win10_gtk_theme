#!/usr/bin/env bash
# 为 Arch 系生成 Win10 主题安装包，输出到 dist/。
# 缺少 sassc / zstd 时按系统包管理器自动安装。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PKG="win10-gtk-theme"
VERSION="${VERSION:-1.0.1}"
RELEASE="${RELEASE:-1}"
OUT_DIR="${OUT_DIR:-$REPO_DIR/dist}"
AUTO_DEPS=1

usage() {
cat << EOF
Usage: $0 [OPTIONS]

生成 Arch 安装包，输出到 dist/，缺少构建依赖时自动拉取。

OPTIONS:
  -v, --version VER    包版本号 (默认 1.0.1)
  -r, --release REL    包发行号 (默认 1)
  -o, --out DIR        输出目录 (默认 <仓库>/dist)
      --no-deps        不自动安装缺失的构建依赖
  -h, --help           显示帮助

环境变量: VERSION, RELEASE, OUT_DIR

示例:
  ./scripts/build-arch.sh
  ./scripts/build-arch.sh -v 1.0.1
  sudo ./scripts/build-arch.sh

安装:
  sudo pacman -U dist/${PKG}-${VERSION}-${RELEASE}-any.pkg.tar.zst
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -v|--version) VERSION="$2"; shift 2 ;;
    -r|--release) RELEASE="$2"; shift 2 ;;
    -o|--out)     OUT_DIR="$2"; shift 2 ;;
    --no-deps)    AUTO_DEPS=0; shift ;;
    -h|--help)    usage; exit 0 ;;
    *) echo "错误: 未知参数 $1" >&2; usage; exit 1 ;;
  esac
done

SUDO=()
[[ "$EUID" -eq 0 ]] || SUDO=(sudo)

detect_pm() {
  # 先按 /etc/os-release 判定发行版原生包管理器，避免误判（如 Debian 系装了 pacman）
  local id id_like pm=""
  id="$(sed -n 's/^ID=//p' /etc/os-release 2>/dev/null | tr -d '"')"
  id_like="$(sed -n 's/^ID_LIKE=//p' /etc/os-release 2>/dev/null | tr -d '"')"
  case " $id $id_like " in
    *" arch "*|*" manjaro "*|*" endeavouros "*|*" cachyos "*) pm=pacman ;;
    *" debian "*|*" ubuntu "*|*" linuxmint "*|*" mint "*)       pm=apt-get ;;
    *" fedora "*|*" rhel "*|*" centos "*|*" rocky "*|*" almalinux "*) pm=dnf ;;
    *" opensuse "*|*" suse "*) pm=zypper ;;
  esac
  if [[ -n "$pm" ]] && command -v "$pm" >/dev/null 2>&1; then echo "$pm"; return; fi
  for pm in apt-get dnf yum zypper pacman; do
    command -v "$pm" >/dev/null 2>&1 && { echo "$pm"; return; }
  done
  echo ""
}

install_pkg() {
  local pm pkg="$1"
  pm="$(detect_pm)"
  if [[ -z "$pm" ]]; then
    echo "错误: 无法识别系统包管理器，请手动安装依赖: $pkg" >&2
    return 1
  fi
  echo "== 自动安装构建依赖: $pkg (包管理器: $pm)"
  case "$pm" in
    pacman) "${SUDO[@]}" pacman -S --noconfirm --needed "$pkg" ;;
    apt-get)
      "${SUDO[@]}" apt-get update -qq
      "${SUDO[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y "$pkg"
      ;;
    dnf|yum) "${SUDO[@]}" "$pm" install -y "$pkg" ;;
    zypper)  "${SUDO[@]}" zypper --non-interactive install "$pkg" ;;
  esac
}

ensure_tool() {
  local tool="$1"
  local pkg="$tool"
  command -v "$tool" >/dev/null 2>&1 && return 0
  [[ "$AUTO_DEPS" -eq 1 ]] || {
    echo "错误: 缺少 $tool，且已指定 --no-deps" >&2; return 1;
  }
  install_pkg "$pkg"
  command -v "$tool" >/dev/null 2>&1 || {
    echo "错误: 安装 $pkg 后仍找不到 $tool" >&2; return 1;
  }
}

echo "== 检查并准备构建依赖..."
if ! command -v sassc >/dev/null 2>&1 && ! python3 -c "import sass" 2>/dev/null; then
  ensure_tool sassc
fi
ensure_tool zstd

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
STAGE="$WORK/pkg"
THEMES="$STAGE/usr/share/themes"
mkdir -p "$THEMES" "$OUT_DIR"

echo "== 安装 6 套基础主题到打包目录..."
WIN10_SKIP_COLORS=1 XDG_DATA_HOME="$STAGE/usr/share" \
  bash "$REPO_DIR/install.sh" -n Win10 -d "$THEMES" >/dev/null

echo "== 生成 70 套亮/暗强调色主题..."
XDG_DATA_HOME="$STAGE/usr/share" \
  python3 "$SCRIPT_DIR/generate-color-themes.py" >/dev/null
# 恢复编译用的临时 tweaks 强调色，避免污染仓库
python3 - "$SCRIPT_DIR" <<'PY'
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("atc", os.path.join(sys.argv[1], "apply-titlebar-color.py"))
atc = importlib.util.module_from_spec(spec); spec.loader.exec_module(atc)
atc.set_tweaks_color("#0078D7")
PY

COUNT="$(find "$THEMES" -maxdepth 1 -mindepth 1 -type d | wc -l)"
echo "== 共准备 $COUNT 套主题"

# 直接生成标准 .pkg.tar.zst（含 .PKGINFO / .BUILDINFO），无需 makepkg root 限制
cat > "$STAGE/.PKGINFO" << EOF
pkgname = $PKG
pkgbase = $PKG
pkgver = $VERSION-$RELEASE
pkgdesc = Win10-style GTK3/GTK4/Cinnamon theme with 35 Windows accent colors
arch = any
license = GPL-3.0-only
url = https://github.com/mayloglog/Win10_gtk_theme
packager = Win10-gtk-theme <may@localhost>
EOF
cat > "$STAGE/.BUILDINFO" << EOF
format = 2
pkgname = $PKG
pkgbase = $PKG
pkgver = $VERSION-$RELEASE
pkgarch = any
builddate = $(date +%s)
packager = Win10-gtk-theme <may@localhost>
EOF
OUT="$OUT_DIR/${PKG}-${VERSION}-${RELEASE}-any.pkg.tar.zst"
tar -C "$STAGE" -cf - .PKGINFO .BUILDINFO usr | zstd -f -q -19 -o "$OUT"
echo "完成 Arch: $OUT ($(du -h "$OUT" | cut -f1))"
