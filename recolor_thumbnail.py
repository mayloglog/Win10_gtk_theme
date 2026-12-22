#!/usr/bin/env python3
"""Recolor hard-coded accent blue in theme thumbnails (pure stdlib, no external tools)."""

import os
import struct
import zlib


def _read_png(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG: %s" % path)
    pos, idat = 8, bytearray()
    w = h = bd = ct = il = None
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        typ, chunk = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if typ == b"IHDR":
            w, h, bd, ct, _cm, _fm, il = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat += chunk
        elif typ == b"IEND":
            break
    if bd != 8 or ct not in (2, 6) or il != 0:
        raise ValueError("unsupported PNG format (bd=%s ct=%s il=%s)" % (bd, ct, il))
    bpp = 4 if ct == 6 else 3
    stride = w * bpp
    raw = zlib.decompress(bytes(idat))
    prev, rows, i = bytearray(stride), [], 0
    for _y in range(h):
        ft = raw[i]; i += 1
        s = bytearray(raw[i:i + stride]); i += stride
        for x in range(stride):
            a = s[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if ft == 1:
                s[x] = (s[x] + a) & 255
            elif ft == 2:
                s[x] = (s[x] + b) & 255
            elif ft == 3:
                s[x] = (s[x] + ((a + b) // 2)) & 255
            elif ft == 4:
                p0 = a + b - c
                pa, pb, pc = abs(p0 - a), abs(p0 - b), abs(p0 - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                s[x] = (s[x] + pr) & 255
            elif ft != 0:
                raise ValueError("unsupported PNG filter %d" % ft)
        rows.append(s)
        prev = s
    return w, h, bpp, rows


def _chunk(typ, data):
    return (struct.pack(">I", len(data)) + typ + data
            + struct.pack(">I", zlib.crc32(typ + data) & 0xffffffff))


def _write_png(path, w, h, bpp, rows):
    ct = 6 if bpp == 4 else 2
    ihdr = struct.pack(">IIBBBBB", w, h, 8, ct, 0, 0, 0)
    raw = bytearray()
    for row in rows:
        raw.append(0)
        raw += row
    out = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(out)


def recolor_thumbnail(src, dst, accent_hex, src_blue="#00A0D7"):
    """Replace src_blue (and anti-aliased blends) with accent_hex, preserving alpha."""
    sr, sg, sb = (int(src_blue[i:i + 2], 16) for i in (1, 3, 5))
    ar, ag, ab = (int(accent_hex[i:i + 2], 16) for i in (1, 3, 5))
    span = max(sb - sr, 1)
    w, h, bpp, rows = _read_png(src)
    for y in range(h):
        row = rows[y]
        for x in range(w):
            o = x * bpp
            r, g, b = row[o], row[o + 1], row[o + 2]
            if b <= r + 20 or b <= g + 8:
                continue
            t = (b - r) / span
            if t <= 0.02:
                continue
            t = min(1.0, t)
            base = (r + (g - t * sg) + (b - t * sb)) / 3.0
            row[o] = max(0, min(255, int(round(base + t * ar))))
            row[o + 1] = max(0, min(255, int(round(base + t * ag))))
            row[o + 2] = max(0, min(255, int(round(base + t * ab))))
    _write_png(dst, w, h, bpp, rows)


def recolor_theme_thumbnails(theme_dir, accent_hex, dark=False, src_dir=None):
    """Recolor the GTK3 and Cinnamon preview thumbnails in an installed theme folder.

    Uses the pristine source thumbnails as input so repeated runs never compound.
    accent_hex=None restores the original blue.
    """
    if src_dir is None:
        src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
    jobs = [
        ("gtk/thumbnail%s.png" % ("-Dark" if dark else ""), "gtk-3.0/thumbnail.png", "#00A0D7"),
        ("cinnamon/thumbnail%s.png" % ("-Dark" if dark else "-Light"), "cinnamon/thumbnail.png", "#0078D4"),
    ]
    for src_rel, dst_rel, src_blue in jobs:
        src = os.path.join(src_dir, src_rel)
        dst = os.path.join(theme_dir, dst_rel)
        if not (os.path.isfile(src) and os.path.isdir(os.path.dirname(dst))):
            continue
        accent = accent_hex if accent_hex else src_blue
        tmp = dst + ".tmp"
        try:
            recolor_thumbnail(src, tmp, accent, src_blue)
            os.replace(tmp, dst)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)


def main():
    import argparse
    p = argparse.ArgumentParser(description="替换主题缩略图中的蓝色强调色")
    p.add_argument("src", help="源 PNG")
    p.add_argument("dst", help="输出 PNG")
    p.add_argument("color", help="目标颜色 #RRGGBB，或 default 恢复 #00A0D7")
    p.add_argument("--src-blue", default="#00A0D7", help="源蓝色(默认 #00A0D7)")
    a = p.parse_args()
    accent = a.src_blue if a.color == "default" else a.color
    recolor_thumbnail(a.src, a.dst, accent, a.src_blue)
    print("已生成 %s (%s)" % (a.dst, accent))


if __name__ == "__main__":
    main()
