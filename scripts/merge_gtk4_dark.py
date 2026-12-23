#!/usr/bin/env python3
"""Merge GTK4 light/dark stylesheets into one dual-mode gtk.css.

GTK 4.14+ and libadwaita 1.9+ no longer load gtk-dark.css; they only load
gtk.css and switch between light and dark via
@media (prefers-color-scheme: dark). Appending the opposite variant inside a
media query keeps both light and dark GTK4/libadwaita applications themed.
"""

import argparse
import os
import re
import sys

MARKER = "/* win10-gtk-theme: dual-mode GTK4 stylesheet */"
_KEYFRAMES = re.compile(r"@(?:-webkit-)?keyframes\s+[\w-]+\s*\{")
_CHARSET = re.compile(r"^\s*@charset\s+[^;]+;\s*")


def _strip_keyframes(css):
    """Remove top-level @keyframes blocks so they are not nested inside @media."""
    out = []
    i = 0
    while True:
        m = _KEYFRAMES.search(css, i)
        if not m:
            out.append(css[i:])
            break
        out.append(css[i:m.start()])
        depth = 1
        j = m.end()
        while j < len(css) and depth:
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
            j += 1
        i = j
    return "".join(out)


def _normalize(data):
    css = data.decode("utf-8").lstrip("\ufeff")
    css = _CHARSET.sub("", css, count=1)
    css = css.replace(MARKER, "")
    return css.replace("\r\n", "\n").strip() + "\n"


def merge(primary_bytes, dark_bytes, primary_scheme="light"):
    """Return merged gtk.css bytes, or None if primary is already merged."""
    if MARKER.encode("ascii") in primary_bytes:
        return None
    primary = _normalize(primary_bytes)
    other = _strip_keyframes(_normalize(dark_bytes))
    other_scheme = "dark" if primary_scheme == "light" else "light"
    indented = "\n".join(("  " + line) if line.strip() else line
                         for line in other.split("\n"))
    merged = ("%s\n%s\n@media (prefers-color-scheme: %s) {\n%s}\n"
              % (primary, MARKER, other_scheme, indented))
    if b"\r\n" in primary_bytes:
        merged = merged.replace("\n", "\r\n")
    return merged.encode("utf-8")


def main():
    p = argparse.ArgumentParser(description="合并 GTK4 亮/暗 CSS 为支持 media query 的双模式样式表")
    p.add_argument("gtk_css", help="主题 gtk-4.0/gtk.css 路径（主样式）")
    p.add_argument("dark_css", help="主题 gtk-4.0/gtk-dark.css 路径（深色样式）")
    p.add_argument("--primary", choices=("light", "dark"), default="light",
                   help="gtk.css 的默认配色 (默认 light)")
    args = p.parse_args()

    if not os.path.isfile(args.gtk_css) or not os.path.isfile(args.dark_css):
        p.error("找不到 gtk.css 或 gtk-dark.css")

    with open(args.gtk_css, "rb") as f:
        primary_bytes = f.read()
    with open(args.dark_css, "rb") as f:
        dark_bytes = f.read()

    result = merge(primary_bytes, dark_bytes, args.primary)
    if result is None:
        return 0
    tmp = args.gtk_css + ".tmp"
    with open(tmp, "wb") as f:
        f.write(result)
    os.replace(tmp, args.gtk_css)
    return 0


if __name__ == "__main__":
    sys.exit(main())
