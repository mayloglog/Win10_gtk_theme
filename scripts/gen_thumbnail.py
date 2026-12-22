#!/usr/bin/env python3
"""Generate Win10-style theme preview thumbnails (pure stdlib, no image tools).

The thumbnails depict the current Win10 theme: square corners, accent-colored
titlebar, square window buttons, and the new Cinnamon start menu (0.98 opacity
surface, accent selected item, circular power buttons with a red shutdown).
"""

import os
import struct
import zlib

# Minimal 5x7 bitmap font for the short labels used in the thumbnails
_FONT = {
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10011", "01101"],
    "t": ["00100", "00100", "11111", "00100", "00100", "00101", "00010"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "n": ["00000", "00000", "11110", "10001", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01111"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10000", "01110"],
    "h": ["10000", "10000", "11110", "10001", "10001", "10001", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    " ": ["00000"] * 7,
}


def _hex(color):
    if isinstance(color, str):
        color = color.lstrip("#")
        return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    if len(color) == 3:
        return tuple(color) + (255,)
    return tuple(color)


def _mix(a, b, weight_a=0.45):
    """Sass-style mix of two colors (weight_a = fraction of a)."""
    a, b = _hex(a), _hex(b)
    return tuple(int(round(a[i] * weight_a + b[i] * (1 - weight_a))) for i in range(3)) + (255,)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        c = _hex(bg)
        self.rows = [bytearray(bytes(c) * w) for _ in range(h)]

    def _set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = x * 4
            self.rows[y][o:o + 4] = bytes(c)

    def rect(self, x, y, w, h, color):
        c = _hex(color)
        for yy in range(max(0, y), min(self.h, y + h)):
            row = self.rows[yy]
            for xx in range(max(0, x), min(self.w, x + w)):
                o = xx * 4
                row[o:o + 4] = bytes(c)

    def border(self, x, y, w, h, color, thickness=1):
        self.rect(x, y, w, thickness, color)
        self.rect(x, y + h - thickness, w, thickness, color)
        self.rect(x, y, thickness, h, color)
        self.rect(x + w - thickness, y, thickness, h, color)

    def circle(self, cx, cy, r, color):
        c = _hex(color)
        r2 = r * r
        for yy in range(max(0, int(cy - r - 1)), min(self.h, int(cy + r + 2))):
            for xx in range(max(0, int(cx - r - 1)), min(self.w, int(cx + r + 2))):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if d <= r2:
                    self._set(xx, yy, c)
                elif d <= (r + 0.7) ** 2:
                    # simple edge antialias by blending with existing pixel
                    o = xx * 4
                    old = self.rows[yy][o:o + 4]
                    a = 1.0 - (d ** 0.5 - r) / 0.7
                    self.rows[yy][o:o + 4] = bytes(
                        int(round(old[i] * (1 - a) + c[i] * a)) for i in range(3)
                    ) + b"\xff"

    def line(self, x0, y0, x1, y1, color, thickness=1):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = int(round(x0 + (x1 - x0) * i / steps))
            y = int(round(y0 + (y1 - y0) * i / steps))
            self.rect(x, y, thickness, thickness, color)

    def text(self, x, y, label, color, scale=1):
        c = _hex(color)
        for ch in label:
            glyph = _FONT.get(ch, _FONT[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        self.rect(x + gx * scale, y + gy * scale, scale, scale, c)
            x += 6 * scale

    def png_bytes(self):
        def chunk(typ, data):
            return (struct.pack(">I", len(data)) + typ + data
                    + struct.pack(">I", zlib.crc32(typ + data) & 0xffffffff))
        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0)
        raw = bytearray()
        for row in self.rows:
            raw.append(0)
            raw += row
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))

    def save(self, path):
        with open(path, "wb") as f:
            f.write(self.png_bytes())


def draw_gtk(accent, dark=False):
    """121x36 GTK preview: square accent titlebar + square button + accent check/radio."""
    accent = _hex(accent)
    bg = (51, 51, 51) if dark else (242, 242, 242)
    surface = (60, 60, 60) if dark else (255, 255, 255)
    border = (90, 90, 90) if dark else (215, 215, 215)
    label = (225, 225, 225) if dark else (120, 120, 120)
    btn = Canvas(121, 36, bg)

    # Window card (square corners)
    btn.rect(2, 2, 117, 32, surface)
    btn.border(2, 2, 117, 32, border)

    # Accent titlebar (square)
    btn.rect(2, 2, 117, 11, accent)
    btn.rect(6, 6, 34, 3, (255, 255, 255, 210) if sum(accent[:3]) < 470 else (0, 0, 0, 90))
    for i, x in enumerate((97, 105, 113)):
        btn.rect(x, 4, 6, 7, (255, 255, 255, 200) if sum(accent[:3]) < 470 else (0, 0, 0, 45))
        if i == 2:
            btn.rect(x, 4, 6, 7, (192, 28, 40))

    # Square "Button"
    btn.rect(7, 17, 46, 14, surface)
    btn.border(7, 17, 46, 14, border)
    btn.text(16, 20, "Button", label)

    # Accent square check button with white checkmark
    btn.rect(64, 17, 14, 14, accent)
    btn.line(67, 24, 70, 27, (255, 255, 255), 2)
    btn.line(70, 27, 75, 20, (255, 255, 255), 2)

    # Accent radio button (round knob is inherently circular)
    btn.circle(99, 24, 7, accent)
    btn.circle(99, 24, 3, (255, 255, 255))
    return btn


def draw_cinnamon(accent, dark=False):
    """240x90 Cinnamon preview: Win10 start menu + accent titlebar window + calendar."""
    accent = _hex(accent)
    desktop = (32, 35, 42) if dark else (226, 233, 244)
    panel = (31, 31, 31) if dark else (247, 247, 247)
    card = (48, 48, 52) if dark else (255, 255, 255)
    text = (230, 230, 230) if dark else (90, 90, 90)
    muted = (140, 140, 145) if dark else (160, 160, 165)
    divider = (72, 72, 78) if dark else (225, 225, 225)
    # 0.98 opacity surface over desktop
    menu_bg = _mix(_mix(accent, (154, 154, 154), 0.45), desktop, 0.02) if dark else _mix((247, 247, 247), desktop, 0.02)
    selected = accent
    selected_text = (255, 255, 255) if sum(accent[:3]) < 470 else (33, 33, 33)

    c = Canvas(240, 90, desktop)

    # Bottom panel + accent start button (square)
    c.rect(0, 80, 240, 10, panel)
    c.rect(2, 81, 12, 8, accent)
    for i, x in enumerate((18, 26, 34)):
        c.rect(x, 83, 5, 4, muted)
    c.rect(18, 83, 5, 4, accent)
    c.rect(196, 83, 40, 4, muted)

    # Start menu (square, 0.98 opacity)
    c.rect(4, 6, 118, 72, menu_bg)
    c.border(4, 6, 118, 72, divider)
    # sidebar
    c.rect(4, 6, 22, 72, menu_bg)
    c.rect(26, 6, 1, 72, divider)
    for i, y in enumerate((14, 24, 34, 44)):
        c.rect(9, y, 12, 6, accent if i == 0 else muted)
    # circular power buttons: lock, logout, shutdown(red)
    c.circle(15, 58, 3, muted)
    c.circle(15, 66, 3, muted)
    c.circle(15, 74, 3, (192, 28, 40))

    # search entry
    c.rect(30, 10, 88, 9, card)
    c.border(30, 10, 88, 9, divider)
    c.text(34, 11, "Search", muted)

    # category / app rows, one selected in accent color
    for i, y in enumerate((23, 33, 43, 53, 63)):
        if i == 1:
            c.rect(30, y, 88, 9, selected)
            c.text(34, y + 2, "Menu", selected_text)
        else:
            c.rect(34, y + 3, 40, 3, muted)

    # Calendar popup on right (square, accent date circle)
    c.rect(154, 6, 82, 72, card)
    c.border(154, 6, 82, 72, divider)
    c.rect(158, 10, 50, 4, text)
    for row in range(4):
        for col in range(6):
            x = 160 + col * 12
            y = 24 + row * 11
            if row == 1 and col == 2:
                c.circle(x + 3, y + 3, 5, accent)
            else:
                c.rect(x, y + 1, 7, 4, muted)
    c.rect(158, 70, 60, 3, divider)
    return c


def generate_theme_thumbnails(theme_dir, accent_hex, dark=False):
    """Write GTK3 and Cinnamon thumbnails for an installed theme folder."""
    accent = accent_hex or "#0078D7"
    jobs = [
        ("gtk-3.0/thumbnail.png", draw_gtk(accent, dark).png_bytes()),
        ("cinnamon/thumbnail.png", draw_cinnamon(accent, dark).png_bytes()),
    ]
    for rel, data in jobs:
        dst = os.path.join(theme_dir, rel)
        if not os.path.isdir(os.path.dirname(dst)):
            continue
        tmp = dst + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, dst)


def generate_source_thumbnails(src_dir):
    """Regenerate every Win11-era source thumbnail in src/ with Win10 style."""
    accent = "#0078D7"
    for folder in ("gtk", "cinnamon"):
        d = os.path.join(src_dir, folder)
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if not (fn.startswith("thumbnail") and fn.endswith(".png")):
                continue
            dark = "-Dark" in fn
            img = draw_gtk(accent, dark) if folder == "gtk" else draw_cinnamon(accent, dark)
            img.save(os.path.join(d, fn))
    # metacity thumbnails are not used by our themes but keep them consistent
    d = os.path.join(src_dir, "metacity-1")
    if os.path.isdir(d):
        for fn in ("thumbnail.png", "thumbnail-Dark.png"):
            p = os.path.join(d, fn)
            if os.path.isfile(p):
                draw_gtk(accent, "-Dark" in fn).save(p)


def main():
    import argparse
    p = argparse.ArgumentParser(description="按当前 Win10 效果生成主题缩略图")
    p.add_argument("--src", action="store_true", help="重生成 src/ 下的源缩略图")
    p.add_argument("--theme", help="指定已安装主题目录")
    p.add_argument("--color", default="#0078D7", help="强调色 #RRGGBB")
    p.add_argument("--dark", action="store_true", help="暗色变体")
    a = p.parse_args()
    if a.src:
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        generate_source_thumbnails(os.path.join(repo, "src"))
        print("已重生成 src/ 源缩略图")
    if a.theme:
        generate_theme_thumbnails(a.theme, a.color, a.dark)
        print("已生成 %s 缩略图 (%s)" % (a.theme, a.color))


if __name__ == "__main__":
    main()
