#!/usr/bin/env python3
"""Compile the Win10 theme with a chosen Windows titlebar color and refresh installed themes."""

import argparse
import os
import shutil
import subprocess
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)
from win10_colors import DEFAULT_COLOR, WINDOWS_COLORS, normalize_hex, resolve_color
from recolor_thumbnail import recolor_theme_thumbnails
SRC_DIR = os.path.join(REPO_DIR, "src")
THEME_NAME = "Win10"
TWEAKS = os.path.join(SRC_DIR, "_sass", "_tweaks.scss")
TWEAKS_TEMP = os.path.join(SRC_DIR, "_sass", "_tweaks-temp.scss")
STATE_FILE = os.path.expanduser("~/.config/win10-theme/titlebar-color")

# (theme suffix, color suffix, size suffix) -> installed gtk.css / gtk-dark.css sources
VARIANTS = [
    ("", "", ""),
    ("-compact", "", "-compact"),
    ("-Light", "-Light", ""),
    ("-Light-compact", "-Light", "-compact"),
    ("-Dark", "-Dark", ""),
    ("-Dark-compact", "-Dark", "-compact"),
]

# (theme suffix, cinnamon scss basename)
CINNAMON_VARIANTS = [
    ("", "cinnamon"),
    ("-compact", "cinnamon-compact"),
    ("-Light", "cinnamon-Light"),
    ("-Light-compact", "cinnamon-Light-compact"),
    ("-Dark", "cinnamon-Dark"),
    ("-Dark-compact", "cinnamon-Dark-compact"),
]


def dest_dir():
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return os.path.join(xdg, "themes")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        return "/usr/share/themes"
    return os.path.expanduser("~/.themes")


def compile_scss(src, dst):
    sassc = shutil.which("sassc")
    if sassc:
        subprocess.run([sassc, "-M", "-t", "expanded", src, dst], check=True)
        return
    try:
        import sass
    except ImportError:
        raise RuntimeError("需要 sassc 或 Python libsass 才能编译主题 CSS")
    with open(dst, "w", encoding="utf-8") as f:
        f.write(sass.compile(filename=src, output_style="expanded", include_paths=[]))


def set_tweaks_color(hexval):
    """Write $titlebar-color into _tweaks-temp.scss (hexval=None restores original)."""
    with open(TWEAKS, encoding="utf-8") as f:
        lines = f.readlines()
    value = hexval if hexval else "null"
    found = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("$titlebar-color:"):
            lines[i] = "$titlebar-color: %s;\n" % value
            found = True
    if not found:
        lines.append("\n$titlebar-color: %s;\n" % value)
    with open(TWEAKS_TEMP, "w", encoding="utf-8") as f:
        f.writelines(lines)


def update_gtkrc(path, hexval, fg):
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    bg = hexval if hexval else "#F7F7F7"
    fg = fg if hexval else "#212121"
    out = []
    for line in lines:
        if "titlebar_fg_color:" in line and "gtk-color-scheme" in line:
            line = line.replace("titlebar_fg_color:#212121", "titlebar_fg_color:" + fg)
            line = line.replace("titlebar_bg_color:#F7F7F7", "titlebar_bg_color:" + bg)
        out.append(line)
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(out)


def gsettings(*args):
    try:
        return subprocess.check_output(["gsettings", *args], text=True).strip().strip("'")
    except (OSError, subprocess.CalledProcessError):
        return ""


def apply_color(hexval, refresh=True, install=True):
    hexval = normalize_hex(hexval) if hexval else None
    set_tweaks_color(hexval)

    # Compile all GTK3 / GTK4 / Cinnamon variants into the repository (so ./install.sh stays in sync)
    gtk3 = {}
    gtk4 = {}
    cinnamon = {}
    for suffix, color, size in VARIANTS:
        for gtkver, bucket in (("3.0", gtk3), ("4.0", gtk4)):
            name = "gtk%s%s.scss" % (color, size)
            src = os.path.join(SRC_DIR, "gtk", gtkver, name)
            dst = os.path.join(SRC_DIR, "gtk", gtkver, "gtk%s%s.css" % (color, size))
            if os.path.isfile(src):
                compile_scss(src, dst)
                bucket[(suffix, color, size)] = dst

    for suffix, basename in CINNAMON_VARIANTS:
        src = os.path.join(SRC_DIR, "cinnamon", basename + ".scss")
        dst = os.path.join(SRC_DIR, "cinnamon", basename + ".css")
        if os.path.isfile(src):
            compile_scss(src, dst)
            cinnamon[suffix] = dst

    # Keep GTK2 source gtkrc files in sync for future installs
    fg = "#212121" if not hexval else ("#212121" if _brightness(hexval) >= 156 else "#FFFFFF")
    for fn in os.listdir(os.path.join(SRC_DIR, "gtk-2.0")):
        if fn.startswith("gtkrc"):
            update_gtkrc(os.path.join(SRC_DIR, "gtk-2.0", fn), hexval, fg)

    # Update installed themes
    base = dest_dir()
    installed = []
    if install:
        for suffix, color, size in VARIANTS:
            theme_dir = os.path.join(base, THEME_NAME + suffix)
            if not os.path.isdir(theme_dir):
                continue
            installed.append(os.path.basename(theme_dir))
            for gtkver, bucket in (("3.0", gtk3), ("4.0", gtk4)):
                normal = bucket.get((suffix, color, size))
                dark = bucket.get(("-Dark", "-Dark", size))
                if normal:
                    shutil.copyfile(normal, os.path.join(theme_dir, "gtk-" + gtkver, "gtk.css"))
                if dark:
                    shutil.copyfile(dark, os.path.join(theme_dir, "gtk-" + gtkver, "gtk-dark.css"))
            cin_css = cinnamon.get(suffix)
            if cin_css:
                shutil.copyfile(cin_css, os.path.join(theme_dir, "cinnamon", "cinnamon.css"))
            update_gtkrc(os.path.join(theme_dir, "gtk-2.0", "gtkrc"), hexval, fg)
            recolor_theme_thumbnails(theme_dir, hexval, dark=(color == "-Dark"), src_dir=SRC_DIR)

    # Save current choice
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        f.write((hexval or "none") + "\n")

    # Force GTK apps and Cinnamon/Muffin to reload CSS and @define-color wm_*
    if refresh and installed:
        current = gsettings("get", "org.cinnamon.desktop.interface", "gtk-theme")
        if current.startswith(THEME_NAME):
            for schema in ("org.cinnamon.desktop.interface", "org.gnome.desktop.interface"):
                gsettings("set", schema, "gtk-theme", "'Adwaita'")
            time.sleep(0.3)
            for schema in ("org.cinnamon.desktop.interface", "org.gnome.desktop.interface"):
                gsettings("set", schema, "gtk-theme", "'%s'" % current)
        cin_theme = gsettings("get", "org.cinnamon.theme", "name")
        if cin_theme.startswith(THEME_NAME):
            gsettings("set", "org.cinnamon.theme", "name", "'Adwaita'")
            time.sleep(0.3)
            gsettings("set", "org.cinnamon.theme", "name", "'%s'" % cin_theme)
        wm_theme = gsettings("get", "org.cinnamon.desktop.wm.preferences", "theme")
        if wm_theme.startswith(THEME_NAME):
            time.sleep(0.15)
            gsettings("set", "org.cinnamon.desktop.wm.preferences", "theme", "'Adwaita'")
            time.sleep(0.3)
            gsettings("set", "org.cinnamon.desktop.wm.preferences", "theme", "'%s'" % wm_theme)
        time.sleep(0.2)

    return installed


def _brightness(hx):
    r, g, b = (int(hx[i:i + 2], 16) for i in (1, 3, 5))
    return (r * 299 + g * 587 + b * 114) / 1000


def main():
    p = argparse.ArgumentParser(description="设置 Win10 主题标题栏颜色")
    p.add_argument("color", nargs="?", default=None,
                   help="Windows 颜色序号(1-35)、_hex、中文名、英文关键字，或 default 恢复原色")
    p.add_argument("--list", action="store_true", help="列出 35 种 Windows 颜色")
    p.add_argument("--no-refresh", action="store_true", help="不重载当前桌面主题")
    p.add_argument("--no-install", action="store_true", help="只编译仓库内 CSS，不更新 ~/.themes")
    args = p.parse_args()

    if args.list:
        for i, (hx, cn, en) in enumerate(WINDOWS_COLORS, 1):
            print("%2d  %s  %-8s  %s" % (i, hx, cn, en))
        return

    try:
        hexval = resolve_color(args.color if args.color is not None else DEFAULT_COLOR)
    except ValueError as e:
        p.error(str(e))

    installed = apply_color(hexval, refresh=not args.no_refresh, install=not args.no_install)
    label = hexval or "原版默认标题栏"
    print("标题栏颜色: %s" % label)
    if installed:
        print("已更新主题: %s" % ", ".join(installed))


if __name__ == "__main__":
    main()
