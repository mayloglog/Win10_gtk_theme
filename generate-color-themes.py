#!/usr/bin/env python3
"""Generate one Win10 theme folder per Windows accent color for direct selection in Cinnamon Themes."""

import argparse
import importlib.util
import os
import shutil
import sys
import tempfile

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO_DIR)
_spec = importlib.util.spec_from_file_location(
    "apply_titlebar_color", os.path.join(REPO_DIR, "apply-titlebar-color.py"))
atc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(atc)
THEME_NAME = atc.THEME_NAME
_brightness = atc._brightness
compile_scss = atc.compile_scss
dest_dir = atc.dest_dir
set_tweaks_color = atc.set_tweaks_color
update_gtkrc = atc.update_gtkrc
from win10_colors import WINDOWS_COLORS
SRC_DIR = os.path.join(REPO_DIR, "src")
BASE_VARIANT = THEME_NAME + "-Light-compact"
THEME_PREFIX = THEME_NAME + "-"

# (scss filename, installed css target)
BUILD_TARGETS = [
    ("gtk/3.0/gtk-Light-compact.scss", "gtk-3.0/gtk.css"),
    ("gtk/3.0/gtk-Dark-compact.scss", "gtk-3.0/gtk-dark.css"),
    ("gtk/4.0/gtk-Light-compact.scss", "gtk-4.0/gtk.css"),
    ("gtk/4.0/gtk-Dark-compact.scss", "gtk-4.0/gtk-dark.css"),
]


def theme_name_for(idx, cn):
    return "%s%02d-%s" % (THEME_PREFIX, idx, cn)


def clean_generated(base):
    removed = 0
    for entry in os.listdir(base):
        if not entry.startswith(THEME_PREFIX):
            continue
        tail = entry[len(THEME_PREFIX):]
        # Generated color folders start with two digits, e.g. Win10-01-金黄
        if len(tail) > 3 and tail[:2].isdigit() and tail[2] == "-":
            shutil.rmtree(os.path.join(base, entry))
            removed += 1
    return removed


def write_index_theme(path, name):
    with open(path, "w", encoding="utf-8") as f:
        f.write("[Desktop Entry]\n")
        f.write("Type=X-GNOME-Metatheme\n")
        f.write("Name=%s\n" % name)
        f.write("Comment=Win10 square theme with Windows accent titlebar\n")
        f.write("Encoding=UTF-8\n\n")
        f.write("[X-GNOME-Metatheme]\n")
        f.write("GtkTheme=%s\n" % name)
        f.write("MetacityTheme=%s\n" % name)
        f.write("IconTheme=Win11-dark\n")
        f.write("CursorTheme=DMZ-White\n")
        f.write("ButtonLayout=menu:minimize,maximize,close\n")


def generate(base, only=None):
    template = os.path.join(base, BASE_VARIANT)
    if not os.path.isdir(template):
        raise RuntimeError("请先安装基础主题: ./install.sh -n %s" % THEME_NAME)

    created = []
    for idx, (hexval, cn, _en) in enumerate(WINDOWS_COLORS, 1):
        if only and idx not in only:
            continue
        name = theme_name_for(idx, cn)
        target = os.path.join(base, name)
        if os.path.isdir(target):
            shutil.rmtree(target)

        # Hardlink all shared assets (tiny disk footprint, real directories)
        shutil.copytree(template, target, copy_function=os.link)

        # Compile color-specific CSS in a temp dir and replace (unlink first to break hardlinks)
        set_tweaks_color(hexval)
        with tempfile.TemporaryDirectory() as tmp:
            for scss_rel, css_rel in BUILD_TARGETS:
                src = os.path.join(SRC_DIR, scss_rel)
                tmp_css = os.path.join(tmp, os.path.basename(css_rel))
                compile_scss(src, tmp_css)
                dst = os.path.join(target, css_rel)
                if os.path.exists(dst):
                    os.unlink(dst)
                shutil.copyfile(tmp_css, dst)

        fg = "#212121" if _brightness(hexval) >= 156 else "#FFFFFF"
        gtkrc = os.path.join(target, "gtk-2.0", "gtkrc")
        if os.path.exists(gtkrc):
            os.unlink(gtkrc)
        shutil.copyfile(os.path.join(SRC_DIR, "gtk-2.0", "gtkrc"), gtkrc)
        update_gtkrc(gtkrc, hexval, fg)

        index = os.path.join(target, "index.theme")
        if os.path.exists(index):
            os.unlink(index)
        write_index_theme(index, name)

        created.append((name, hexval, cn))
        print("%2d  %-20s %s %s" % (idx, name, hexval, cn))

    return created


def main():
    p = argparse.ArgumentParser(description="生成 35 个 Windows 颜色主题文件夹")
    p.add_argument("--clean", action="store_true", help="先删除已生成的颜色主题")
    p.add_argument("--only", type=int, nargs="*", help="仅生成指定序号(1-35)")
    args = p.parse_args()

    base = dest_dir()
    if args.clean:
        print("已清理 %d 个旧颜色主题" % clean_generated(base))
    created = generate(base, set(args.only) if args.only else None)
    print("共生成 %d 个颜色主题于 %s" % (len(created), base))


if __name__ == "__main__":
    main()
