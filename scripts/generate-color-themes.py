#!/usr/bin/env python3
"""Generate one Win10 theme folder per Windows accent color for direct selection in Cinnamon Themes.

Both light and dark bases are generated:
  Win10-01-金黄 ... Win10-35-棕灰          (light)
  Win10-Dark-01-金黄 ... Win10-Dark-35-棕灰 (dark)

Generation is idempotent: existing folders are updated in place via atomic rename
(os.replace) so shared hardlinks to the base template are never broken by bulk deletes.
"""

import argparse
import importlib.util
import os
import shutil
import sys
import tempfile
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)
_spec = importlib.util.spec_from_file_location(
    "apply_titlebar_color", os.path.join(SCRIPT_DIR, "apply-titlebar-color.py"))
atc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(atc)
THEME_NAME = atc.THEME_NAME
_brightness = atc._brightness
compile_scss = atc.compile_scss
dest_dir = atc.dest_dir
set_tweaks_color = atc.set_tweaks_color
update_gtkrc = atc.update_gtkrc
from win10_colors import WINDOWS_COLORS
from recolor_thumbnail import recolor_theme_thumbnails
SRC_DIR = os.path.join(REPO_DIR, "src")

# (template folder, generated folder prefix, [(scss source, installed css target), ...])
COLOR_SETS = [
    (THEME_NAME + "-Light-compact", THEME_NAME + "-", [
        ("gtk/3.0/gtk-Light-compact.scss", "gtk-3.0/gtk.css"),
        ("gtk/3.0/gtk-Dark-compact.scss", "gtk-3.0/gtk-dark.css"),
        ("gtk/4.0/gtk-Light-compact.scss", "gtk-4.0/gtk.css"),
        ("gtk/4.0/gtk-Dark-compact.scss", "gtk-4.0/gtk-dark.css"),
        ("cinnamon/cinnamon-Light-compact.scss", "cinnamon/cinnamon.css"),
    ]),
    (THEME_NAME + "-Dark-compact", THEME_NAME + "-Dark-", [
        ("gtk/3.0/gtk-Dark-compact.scss", "gtk-3.0/gtk.css"),
        ("gtk/3.0/gtk-Dark-compact.scss", "gtk-3.0/gtk-dark.css"),
        ("gtk/4.0/gtk-Dark-compact.scss", "gtk-4.0/gtk.css"),
        ("gtk/4.0/gtk-Dark-compact.scss", "gtk-4.0/gtk-dark.css"),
        ("cinnamon/cinnamon-Dark-compact.scss", "cinnamon/cinnamon.css"),
    ]),
]


def theme_name_for(idx, cn, dark=False):
    prefix = THEME_NAME + ("-Dark-" if dark else "-")
    return "%s%02d-%s" % (prefix, idx, cn)


def is_generated(entry):
    """Match Win10-NN-* and Win10-Dark-NN-* color folders."""
    if not entry.startswith(THEME_NAME + "-"):
        return False
    tail = entry[len(THEME_NAME + "-"):]
    if tail.startswith("Dark-"):
        tail = tail[len("Dark-"):]
    return len(tail) > 3 and tail[:2].isdigit() and tail[2] == "-"


def clean_generated(base):
    """Move old generated folders into a hidden backup dir (no bulk deletion)."""
    old = [e for e in os.listdir(base) if is_generated(e)
           and os.path.isdir(os.path.join(base, e))]
    if not old:
        return 0
    backup = os.path.join(base, ".win10-color-backup-%d" % int(time.time()))
    os.makedirs(backup, exist_ok=True)
    for entry in old:
        os.rename(os.path.join(base, entry), os.path.join(backup, entry))
    return len(old)


def link_missing(src, dst):
    """Hardlink files/dirs from src into dst without touching existing files."""
    os.makedirs(dst, exist_ok=True)
    for entry in os.scandir(src):
        s, d = entry.path, os.path.join(dst, entry.name)
        if entry.is_dir(follow_symlinks=False):
            link_missing(s, d)
        elif not os.path.exists(d):
            try:
                os.link(s, d)
            except OSError:
                shutil.copy2(s, d)


def write_file(path, data):
    """Atomically replace path with data (breaks hardlink without unlink)."""
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def write_index_theme(path, name, dark=False):
    text = (
        "[Desktop Entry]\n"
        "Type=X-GNOME-Metatheme\n"
        "Name=%s\n"
        "Comment=Win10 square theme with Windows accent titlebar%s\n"
        "Encoding=UTF-8\n\n"
        "[X-GNOME-Metatheme]\n"
        "GtkTheme=%s\n"
        "MetacityTheme=%s\n"
        "IconTheme=Win11-dark\n"
        "CursorTheme=DMZ-White\n"
        "ButtonLayout=menu:minimize,maximize,close\n"
    ) % (name, " (dark)" if dark else "", name, name)
    write_file(path, text.encode("utf-8"))


def generate(base, only=None, light=True, dark=True):
    for template, _prefix, _targets in COLOR_SETS:
        if not os.path.isdir(os.path.join(base, template)):
            raise RuntimeError("请先安装基础主题: ./scripts/install.sh -n %s" % THEME_NAME)

    created = []
    for idx, (hexval, cn, _en) in enumerate(WINDOWS_COLORS, 1):
        if only and idx not in only:
            continue
        set_tweaks_color(hexval)
        cache = {}
        with tempfile.TemporaryDirectory() as tmp:
            for template, prefix, targets in COLOR_SETS:
                is_dark = prefix.endswith("Dark-")
                if (is_dark and not dark) or (not is_dark and not light):
                    continue
                name = theme_name_for(idx, cn, dark=is_dark)
                target = os.path.join(base, name)
                tpl = os.path.join(base, template)
                if os.path.isdir(target):
                    link_missing(tpl, target)
                else:
                    shutil.copytree(tpl, target, copy_function=os.link)

                for scss_rel, css_rel in targets:
                    if scss_rel not in cache:
                        tmp_css = os.path.join(tmp, "%02d-%s.css" % (idx, os.path.basename(scss_rel)))
                        compile_scss(os.path.join(SRC_DIR, scss_rel), tmp_css)
                        with open(tmp_css, "rb") as f:
                            cache[scss_rel] = f.read()
                    write_file(os.path.join(target, css_rel), cache[scss_rel])

                fg = "#212121" if _brightness(hexval) >= 156 else "#FFFFFF"
                gtkrc = os.path.join(target, "gtk-2.0", "gtkrc")
                with open(os.path.join(SRC_DIR, "gtk-2.0", "gtkrc"), "rb") as f:
                    gtkrc_data = f.read()
                tmp_rc = os.path.join(tmp, "gtkrc-%d" % idx)
                with open(tmp_rc, "wb") as f:
                    f.write(gtkrc_data)
                update_gtkrc(tmp_rc, hexval, fg)
                with open(tmp_rc, "rb") as f:
                    write_file(gtkrc, f.read())

                write_index_theme(os.path.join(target, "index.theme"), name, dark=is_dark)
                recolor_theme_thumbnails(target, hexval, dark=is_dark, src_dir=SRC_DIR)

                created.append((name, hexval, cn))
                print("%2d  %-26s %s %s" % (idx, name, hexval, cn))

    return created


def main():
    p = argparse.ArgumentParser(description="生成亮色与暗色各 35 个 Windows 颜色主题文件夹")
    p.add_argument("--clean", action="store_true", help="先把旧颜色主题移到隐藏备份目录")
    p.add_argument("--only", type=int, nargs="*", help="仅生成指定序号(1-35)")
    p.add_argument("--light-only", action="store_true", help="仅生成亮色主题")
    p.add_argument("--dark-only", action="store_true", help="仅生成暗色主题")
    args = p.parse_args()

    base = dest_dir()
    if args.clean:
        print("已归档 %d 个旧颜色主题" % clean_generated(base))
    created = generate(base, set(args.only) if args.only else None,
                       light=not args.dark_only, dark=not args.light_only)
    print("共生成 %d 个颜色主题于 %s" % (len(created), base))


if __name__ == "__main__":
    main()
