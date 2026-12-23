#!/usr/bin/env python3
"""Generate one Win10 theme folder per Windows accent color for direct selection in Cinnamon Themes.

Both light and dark bases are generated. Folder names default to English for
internationalization (ASCII-safe), and can be switched to localized names via --lang:
  Win10-01-Gold ... Win10-35-Taupe              (light, --lang en)
  Win10-Dark-01-Gold ... Win10-Dark-35-Taupe    (dark,  --lang en)
  Win10-01-金黄 ... Win10-35-棕灰              (light, --lang zh)

Cinnamon's theme chooser displays the folder name directly (it does not read
index.theme's localized Name[xx] keys), so --lang en|zh|auto renames the folders
and keeps gsettings pointing at the active color theme. index.theme still carries
Name[zh_CN] for tools that honor freedesktop locale keys.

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
from win10_colors import WINDOWS_COLORS, color_label, detect_lang, theme_folder
from recolor_thumbnail import recolor_theme_thumbnails
from merge_gtk4_dark import merge as merge_gtk4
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


def theme_name_for(idx, lang="en", dark=False):
    return theme_folder(idx, dark=dark, lang=lang)


def is_generated(entry):
    """Match Win10-NN-* and Win10-Dark-NN-* color folders."""
    if not entry.startswith(THEME_NAME + "-"):
        return False
    tail = entry[len(THEME_NAME + "-"):]
    if tail.startswith("Dark-"):
        tail = tail[len("Dark-"):]
    return len(tail) > 3 and tail[:2].isdigit() and tail[2] == "-"


def color_index_of(entry):
    """Return (idx, dark) for a generated folder name, or None."""
    if not is_generated(entry):
        return None
    tail = entry[len(THEME_NAME + "-"):]
    dark = tail.startswith("Dark-")
    if dark:
        tail = tail[len("Dark-"):]
    idx = int(tail[:2])
    return (idx, dark) if 1 <= idx <= len(WINDOWS_COLORS) else None


def clean_generated(base, keep=()):
    """Move old generated folders into a hidden backup dir (no bulk deletion)."""
    keep = set(keep)
    old = [e for e in os.listdir(base) if is_generated(e) and e not in keep
           and os.path.isdir(os.path.join(base, e))]
    if not old:
        return 0
    backup = os.path.join(base, ".win10-color-backup-%d" % int(time.time()))
    os.makedirs(backup, exist_ok=True)
    for entry in old:
        os.rename(os.path.join(base, entry), os.path.join(backup, entry))
    return len(old)


def migrate_existing(base, lang):
    """Rename existing generated folders to the target language in place (no deletes)."""
    mapping = {}
    for entry in sorted(os.listdir(base)):
        info = color_index_of(entry)
        if info is None:
            continue
        expected = theme_folder(info[0], dark=info[1], lang=lang)
        if entry == expected:
            continue
        src = os.path.join(base, entry)
        dst = os.path.join(base, expected)
        if not os.path.isdir(src):
            continue
        if os.path.exists(dst):
            # Target already exists; keep both for the caller to reconcile.
            continue
        os.rename(src, dst)
        mapping[entry] = expected
    return mapping


def sync_gsettings(mapping):
    """Re-point active gsettings theme keys using an old->new folder name mapping."""
    if not mapping:
        return
    import subprocess
    keys = [
        ("org.cinnamon.theme", "name"),
        ("org.cinnamon.desktop.interface", "gtk-theme"),
        ("org.gnome.desktop.interface", "gtk-theme"),
        ("org.cinnamon.desktop.wm.preferences", "theme"),
    ]
    for schema, key in keys:
        try:
            cur = subprocess.check_output(
                ["gsettings", "get", schema, key], text=True).strip().strip("'")
        except (OSError, subprocess.CalledProcessError):
            continue
        if cur in mapping and cur != mapping[cur]:
            subprocess.run(["gsettings", "set", schema, key, mapping[cur]],
                           check=False, stdout=subprocess.DEVNULL)
            print("gsettings 更新: %s %s = %s" % (schema, key, mapping[cur]))


def link_missing(src, dst):
    """Hardlink files/dirs from src into dst without touching existing files.

    Symlinks are recreated as symlinks instead of being hardlinked with
    follow_symlinks=True: turning a symlink into a regular file makes dpkg-deb
    emit hardlinks whose target is a symlink, which dpkg cannot unpack.
    """
    os.makedirs(dst, exist_ok=True)
    for entry in os.scandir(src):
        s, d = entry.path, os.path.join(dst, entry.name)
        if entry.is_dir(follow_symlinks=False):
            link_missing(s, d)
        elif entry.is_symlink():
            if not os.path.lexists(d):
                os.symlink(os.readlink(s), d)
        elif not os.path.lexists(d):
            try:
                os.link(s, d, follow_symlinks=False)
            except OSError:
                shutil.copy2(s, d)


def write_file(path, data):
    """Atomically replace path with data (breaks hardlink without unlink)."""
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def write_index_theme(path, name, zh_name):
    text = (
        "[Desktop Entry]\n"
        "Type=X-GNOME-Metatheme\n"
        "Name=%s\n"
        "Name[zh_CN]=%s\n"
        "Comment=Win10 square theme with Windows accent titlebar\n"
        "Encoding=UTF-8\n\n"
        "[X-GNOME-Metatheme]\n"
        "GtkTheme=%s\n"
        "MetacityTheme=%s\n"
        "IconTheme=Win11-dark\n"
        "CursorTheme=DMZ-White\n"
        "ButtonLayout=menu:minimize,maximize,close\n"
    ) % (name, zh_name, name, name)
    write_file(path, text.encode("utf-8"))


def generate(base, only=None, light=True, dark=True, lang="en"):
    for template, _prefix, _targets in COLOR_SETS:
        if not os.path.isdir(os.path.join(base, template)):
            raise RuntimeError("请先安装基础主题: ./install.sh -n %s" % THEME_NAME)

    created = []
    for idx, (hexval, cn, _en) in enumerate(WINDOWS_COLORS, 1):
        if only and idx not in only:
            continue
        set_tweaks_color(hexval)
        cache = {}
        with tempfile.TemporaryDirectory() as tmp:
            # GTK 4.14+ / libadwaita only loads gtk.css and switches light/dark
            # via @media (prefers-color-scheme: ...); compile both variants for
            # every accent color so both light and dark GTK4 apps are themed.
            gtk4_light = gtk4_dark = None
            for scss_rel in ("gtk/4.0/gtk-Light-compact.scss",
                             "gtk/4.0/gtk-Dark-compact.scss"):
                tmp_css = os.path.join(tmp, "%02d-%s.css"
                                       % (idx, os.path.basename(scss_rel)))
                compile_scss(os.path.join(SRC_DIR, scss_rel), tmp_css)
                with open(tmp_css, "rb") as f:
                    if "Light" in scss_rel:
                        gtk4_light = f.read()
                    else:
                        gtk4_dark = f.read()

            for template, prefix, targets in COLOR_SETS:
                is_dark = prefix.endswith("Dark-")
                if (is_dark and not dark) or (not is_dark and not light):
                    continue
                name = theme_name_for(idx, lang=lang, dark=is_dark)
                zh_name = theme_folder(idx, dark=is_dark, lang="zh")
                target = os.path.join(base, name)
                tpl = os.path.join(base, template)
                if os.path.isdir(target):
                    link_missing(tpl, target)
                else:
                    shutil.copytree(tpl, target, copy_function=os.link, symlinks=True)

                for scss_rel, css_rel in targets:
                    if scss_rel not in cache:
                        tmp_css = os.path.join(tmp, "%02d-%s.css" % (idx, os.path.basename(scss_rel)))
                        compile_scss(os.path.join(SRC_DIR, scss_rel), tmp_css)
                        with open(tmp_css, "rb") as f:
                            cache[scss_rel] = f.read()
                    data = cache[scss_rel]
                    if css_rel == "gtk-4.0/gtk.css":
                        if scss_rel == "gtk/4.0/gtk-Light-compact.scss":
                            data = merge_gtk4(gtk4_light, gtk4_dark, "light") or data
                        elif scss_rel == "gtk/4.0/gtk-Dark-compact.scss":
                            data = merge_gtk4(gtk4_dark, gtk4_light, "dark") or data
                    write_file(os.path.join(target, css_rel), data)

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

                write_index_theme(os.path.join(target, "index.theme"), name, zh_name)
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
    p.add_argument("--lang", choices=("en", "zh", "auto"), default="en",
                   help="主题文件夹显示语言：en=英文(默认)、zh=中文、auto=按当前系统语言")
    p.add_argument("--dest", help="主题安装目录（默认按 XDG_DATA_HOME/用户目录/root 判断）")
    p.add_argument("--no-gsettings", action="store_true",
                   help="不改动当前用户的 gsettings 主题设置（ISO/打包场景推荐）")
    args = p.parse_args()

    lang = detect_lang() if args.lang == "auto" else args.lang
    base = args.dest or dest_dir()
    if args.clean:
        print("已归档 %d 个旧颜色主题" % clean_generated(base))
    only = set(args.only) if args.only else None
    try:
        if only is None:
            mapping = migrate_existing(base, lang)
            if mapping:
                print("已重命名 %d 个主题文件夹为 %s 名称" % (len(mapping), lang))
            if not args.no_gsettings:
                sync_gsettings(mapping)
        created = generate(base, only, light=not args.dark_only, dark=not args.light_only,
                           lang=lang)
        print("共生成 %d 个颜色主题于 %s (lang=%s)" % (len(created), base, lang))
    finally:
        # Restore the default accent in the temporary tweaks file so the repo stays clean.
        set_tweaks_color("#0078D7")


if __name__ == "__main__":
    main()
