#!/usr/bin/env python3
"""GTK3 Windows accent color picker for the Win10 titlebar theme."""

import os
import shutil
import subprocess
import sys
import threading

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)
from win10_colors import DEFAULT_COLOR, WINDOWS_COLORS, contrast_text, normalize_hex

STATE_FILE = os.path.expanduser("~/.config/win10-theme/titlebar-color")
APPLY_SCRIPT = os.path.join(SCRIPT_DIR, "apply-titlebar-color.py")


def sass_python():
    """Pick a Python interpreter that can compile the theme (libsass or sassc)."""
    if shutil.which("sassc"):
        return sys.executable
    candidates = [sys.executable, shutil.which("python3"), "/usr/bin/python3"]
    for py in candidates:
        if not py:
            continue
        try:
            if subprocess.run([py, "-c", "import sass"], capture_output=True).returncode == 0:
                return py
        except OSError:
            pass
    return sys.executable


def read_current():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            val = f.read().strip()
        return None if val == "none" else normalize_hex(val)
    except OSError:
        return DEFAULT_COLOR


class ColorPicker(Gtk.Window):
    def __init__(self):
        super().__init__(title="Win10 标题栏颜色")
        self.set_default_size(440, 430)
        self.set_resizable(False)
        self.set_border_width(20)
        self.current = read_current()
        self.swatches = {}

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(box)

        title = Gtk.Label()
        title.set_markup("<span size='x-large' weight='bold'>Windows 颜色</span>")
        title.set_xalign(0)
        box.pack_start(title, False, False, 0)

        sub = Gtk.Label(label="点击色块即可更换标题栏颜色（也可使用下方自定义颜色）")
        sub.set_xalign(0)
        sub.get_style_context().add_class("dim-label")
        box.pack_start(sub, False, False, 0)

        grid = Gtk.Grid(row_spacing=4, column_spacing=4)
        grid.set_row_homogeneous(True)
        grid.set_column_homogeneous(True)
        box.pack_start(grid, False, False, 4)

        for idx, (hexval, cn, en) in enumerate(WINDOWS_COLORS):
            row, col = divmod(idx, 7)
            btn = Gtk.Button()
            btn.set_size_request(52, 40)
            btn.set_relief(Gtk.ReliefStyle.NONE)
            btn.set_tooltip_text("%s (%s) - %s" % (cn, en, hexval))
            btn.connect("clicked", self.on_swatch, hexval)
            label = Gtk.Label()
            fg = Gdk.RGBA()
            fg.parse(contrast_text(hexval))
            label.override_color(Gtk.StateFlags.NORMAL, fg)
            btn.add(label)
            rgba = Gdk.RGBA()
            rgba.parse(hexval)
            btn.override_background_color(Gtk.StateFlags.NORMAL, rgba)
            btn.override_background_color(Gtk.StateFlags.PRELIGHT, rgba)
            btn.override_background_color(Gtk.StateFlags.ACTIVE, rgba)
            grid.attach(btn, col, row, 1, 1)
            self.swatches[hexval] = (btn, label)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        box.pack_start(actions, False, False, 4)

        custom = Gtk.ColorButton()
        custom.set_title("自定义标题栏颜色")
        if self.current:
            rgba = Gdk.RGBA()
            rgba.parse(self.current)
            custom.set_rgba(rgba)
        custom.connect("color-set", self.on_custom)
        actions.pack_start(custom, False, False, 0)
        actions.pack_start(Gtk.Label(label="自定义颜色"), False, False, 0)

        reset = Gtk.Button(label="恢复原色")
        reset.connect("clicked", self.on_reset)
        actions.pack_end(reset, False, False, 0)

        self.status = Gtk.Label(label="")
        self.status.set_xalign(0)
        box.pack_start(self.status, False, False, 0)

        self.update_highlight()

    def update_highlight(self):
        for hexval, (_btn, label) in self.swatches.items():
            label.set_text("✓" if hexval == self.current else "")
        if self.current:
            self.status.set_text("当前标题栏颜色: %s" % self.current)
        else:
            self.status.set_text("当前标题栏颜色: 原版默认（无染色）")

    def apply_async(self, hexval):
        self.status.set_text("正在应用颜色，请稍候…")
        while Gtk.events_pending():
            Gtk.main_iteration()

        def worker():
            cmd = [sass_python(), APPLY_SCRIPT, hexval or "default"]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True)
                err = None if proc.returncode == 0 else (
                    proc.stderr.strip() or proc.stdout.strip() or "退出码 %d" % proc.returncode)
                GLib.idle_add(self.on_applied, hexval, err)
            except Exception as exc:  # noqa: BLE001
                GLib.idle_add(self.on_applied, hexval, str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def on_applied(self, hexval, err):
        if err:
            self.status.set_text("应用失败: %s" % err)
        else:
            self.current = hexval
            self.update_highlight()
        return False

    def on_swatch(self, _btn, hexval):
        self.apply_async(hexval)

    def on_custom(self, btn):
        rgba = btn.get_rgba()
        hexval = "#%02X%02X%02X" % (
            int(rgba.red * 255), int(rgba.green * 255), int(rgba.blue * 255))
        self.apply_async(hexval)

    def on_reset(self, _btn):
        self.apply_async(None)


def main():
    Gtk.init([])
    win = ColorPicker()
    win.show_all()
    win.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
