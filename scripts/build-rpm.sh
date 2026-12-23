#!/usr/bin/env bash
# 为 RPM 系（Fedora / RHEL / openSUSE 等）生成 Win10 主题安装包，输出到 dist/。
# 缺少 sassc / zstd / rpmbuild 时按系统包管理器自动安装。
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

生成 RPM 安装包，输出到 dist/，缺少构建依赖时自动拉取。

OPTIONS:
  -v, --version VER    包版本号 (默认 1.0.1)
  -r, --release REL    包发行号 (默认 1)
  -o, --out DIR        输出目录 (默认 <仓库>/dist)
      --no-deps        不自动安装缺失的构建依赖
  -h, --help           显示帮助

环境变量: VERSION, RELEASE, OUT_DIR

示例:
  ./scripts/build-rpm.sh
  ./scripts/build-rpm.sh -v 1.0.1
  sudo ./scripts/build-rpm.sh

安装:
  sudo rpm -i dist/${PKG}-${VERSION}-${RELEASE}.noarch.rpm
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

pkg_for_tool() {
  local tool="$1" pm
  pm="$(detect_pm)"
  case "$tool:$pm" in
    sassc:*)             echo sassc ;;
    zstd:*)              echo zstd ;;
    rpmbuild:pacman)     echo rpm-tools ;;
    rpmbuild:apt-get)    echo rpm ;;
    rpmbuild:dnf|rpmbuild:yum|rpmbuild:zypper) echo rpm-build ;;
    *) echo "" ;;
  esac
}

ensure_tool() {
  local tool="$1" pkg
  command -v "$tool" >/dev/null 2>&1 && return 0
  [[ "$AUTO_DEPS" -eq 1 ]] || {
    echo "错误: 缺少 $tool，且已指定 --no-deps" >&2; return 1;
  }
  pkg="$(pkg_for_tool "$tool")"
  [[ -n "$pkg" ]] || {
    echo "错误: 无法确定 $tool 对应的系统包名，请手动安装" >&2; return 1;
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
ensure_tool rpmbuild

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

TOP="$WORK/rpmbuild"
SPEC="$WORK/$PKG.spec"
BUNDLE="$WORK/themes.tar.zst"
mkdir -p "$TOP"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}
# 76 套主题共 4 万余个文件；若逐个写入 RPM 文件索引头，仅头部就有 6 MB。
# 改为单个高压缩归档 + %post 解压，头部降到 ~7 KB，包体积缩小约 88%。
tar -C "$STAGE/usr/share" -cf - themes | zstd -f -q -19 -T1 -o "$BUNDLE"
cat > "$SPEC" << EOF
Name:           $PKG
Version:        $VERSION
Release:        $RELEASE
Summary:        Win10-style GTK3/GTK4/Cinnamon theme with Windows accent colors
License:        GPL-3.0-only
URL:            https://github.com/mayloglog/Win10_gtk_theme
BuildArch:      noarch
AutoReqProv:    no
Requires:       zstd
%global __os_install_post %{nil}

%description
Square Win10 titlebars with selectable Windows accent color. Includes 6 base
variants and 70 light/dark color themes (35 Windows colors each), usable with
Cinnamon, GTK3/GTK4 and Muffin. Themes are shipped as a compressed archive and
unpacked into /usr/share/themes on install.

%prep

%build

%install
mkdir -p %{buildroot}/usr/share/$PKG
cp -a "$BUNDLE" %{buildroot}/usr/share/$PKG/themes.tar.zst

%post
for d in /usr/share/themes/Win10*; do
  [ -e "\$d" ] && rm -rf -- "\$d"
done
zstd -dc /usr/share/$PKG/themes.tar.zst | tar -C /usr/share -xf -

%postun
if [ "\$1" -eq 0 ]; then
  for d in /usr/share/themes/Win10*; do
    [ -e "\$d" ] && rm -rf -- "\$d"
  done
  rm -rf -- /usr/share/$PKG
fi

%files
/usr/share/$PKG/themes.tar.zst

%changelog
EOF
rpmbuild -bb --define "_topdir $TOP" --define "_binary_payload w19.zstdio" \
    --target noarch "$SPEC" >"$WORK/rpmbuild.log" 2>&1 || {
  cat "$WORK/rpmbuild.log" >&2; exit 1;
}
OUT="$OUT_DIR/${PKG}-${VERSION}-${RELEASE}.noarch.rpm"
cp "$TOP/RPMS/noarch/${PKG}-${VERSION}-${RELEASE}.noarch.rpm" "$OUT"
echo "完成 RPM: $OUT ($(du -h "$OUT" | cut -f1))"
