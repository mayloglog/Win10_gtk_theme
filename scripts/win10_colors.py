#!/usr/bin/env python3
"""Windows 10 accent color palette (7 x 5 grid, 35 colors)."""

# (hex, Chinese name, English keyword)
WINDOWS_COLORS = [
    ("#FFB900", "金黄", "gold"),
    ("#FF8C00", "亮橙", "orange"),
    ("#F7630C", "深橙", "dark-orange"),
    ("#DA3B01", "砖红", "brick"),
    ("#EF6950", "珊瑚", "coral"),
    ("#D13438", "深红", "crimson"),
    ("#FF4343", "亮红", "bright-red"),

    ("#E74856", "玫红", "rose"),
    ("#E81123", "正红", "red"),
    ("#EA005E", "洋红", "magenta"),
    ("#E3008C", "紫红", "fuchsia"),
    ("#BF0077", "深紫红", "deep-magenta"),
    ("#C239B3", "品紫", "orchid"),
    ("#9A0089", "深紫", "deep-purple"),

    ("#0078D7", "经典蓝", "blue"),
    ("#0063B1", "深蓝", "dark-blue"),
    ("#8E8CD8", "薰衣草", "lavender"),
    ("#8764B8", "淡紫", "purple"),
    ("#744DA9", "中紫", "deep-lavender"),
    ("#B146C2", "亮紫", "violet"),
    ("#881798", "靛紫", "indigo"),

    ("#7A7574", "暖灰", "warm-grey"),
    ("#5D5A58", "深暖灰", "dark-warm-grey"),
    ("#68768A", "蓝灰", "blue-grey"),
    ("#567C73", "青灰", "teal-grey"),
    ("#486860", "墨绿", "forest"),
    ("#498205", "草绿", "olive-green"),
    ("#107C10", "正绿", "green"),

    ("#767676", "中灰", "grey"),
    ("#4C4A48", "炭灰", "charcoal"),
    ("#69797E", "石板蓝灰", "slate"),
    ("#647C64", "苔绿", "moss"),
    ("#525E54", "深苔绿", "dark-moss"),
    ("#847545", "土黄", "ochre"),
    ("#7E735F", "棕灰", "taupe"),
]

DEFAULT_COLOR = "#0078D7"


def color_label(idx, lang="en"):
    """Return the color name for a 1-based index in the requested language ('en' or 'zh')."""
    _hex, cn, en = WINDOWS_COLORS[idx - 1]
    if lang == "zh":
        return cn
    return "-".join(part.capitalize() for part in en.split("-"))


def theme_folder(idx, dark=False, lang="en"):
    """Return the installed theme folder name for a 1-based index."""
    prefix = "Win10-Dark-" if dark else "Win10-"
    return "%s%02d-%s" % (prefix, idx, color_label(idx, lang))


def detect_lang():
    """Detect the user's display language from locale env vars ('zh' or 'en')."""
    import os
    for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.environ.get(key, "").strip()
        if not val:
            continue
        first = val.split(":")[0].lower().replace("_", "-")
        if first.startswith("zh") or first == "cn":
            return "zh"
        return "en"
    return "en"


def normalize_hex(value):
    """Return uppercase #RRGGBB for a hex string, or None."""
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) == 6 and all(c in "0123456789abcdefABCDEF" for c in v):
        return "#" + v.upper()
    return None


def resolve_color(value):
    """Resolve a hex code, 1-based index, Chinese name, English keyword, or 'default'/'none'."""
    if value is None:
        return DEFAULT_COLOR
    s = str(value).strip()
    low = s.lower()
    if low in ("default", "none", "off", "original", "恢复原色", "原色"):
        return None
    hx = normalize_hex(s)
    if hx:
        return hx
    if s.isdigit():
        idx = int(s)
        if 1 <= idx <= len(WINDOWS_COLORS):
            return WINDOWS_COLORS[idx - 1][0]
        raise ValueError("序号需在 1-%d 之间" % len(WINDOWS_COLORS))
    short_names = {
        "红": "#E81123", "蓝": "#0078D7", "绿": "#107C10", "黄": "#FFB900",
        "紫": "#8764B8", "橙": "#FF8C00", "灰": "#767676", "黑": "#4C4A48",
        "粉": "#EA005E", "青": "#00B7C3",
    }
    if low in short_names:
        return short_names[low]
    for hexval, cn, en in WINDOWS_COLORS:
        if low == cn.lower() or low == en or low == hexval.lower():
            return hexval
    raise ValueError("无法识别的颜色: %s" % s)


def contrast_text(hexval):
    """Return white or dark foreground for a given accent color (W3C AERT brightness)."""
    hx = normalize_hex(hexval)
    if not hx:
        return "#212121"
    r, g, b = (int(hx[i:i + 2], 16) for i in (1, 3, 5))
    brightness = (r * 299 + g * 587 + b * 114) / 1000
    return "#212121" if brightness >= 156 else "#FFFFFF"


if __name__ == "__main__":
    for i, (hx, cn, en) in enumerate(WINDOWS_COLORS, 1):
        print("%2d  %s  %-8s  %s" % (i, hx, cn, en))
