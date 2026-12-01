"""Exact text widths for Tinos (the Times New Roman stand in)."""
import os
from fontTools.ttLib import TTFont

_DIR = os.path.join(os.environ["FONTS_DIR"], "tinos", "files")
_FONTS = {}


def _font(bold):
    key = 700 if bold else 400
    if key not in _FONTS:
        t = TTFont(os.path.join(_DIR, f"tinos-latin-{key}-normal.woff2"))
        _FONTS[key] = (t.getBestCmap(), t["hmtx"], t["head"].unitsPerEm)
    return _FONTS[key]


def tw(s, size, bold=False):
    cmap, hmtx, upm = _font(bold)
    total = 0
    for ch in s:
        g = cmap.get(ord(ch)) or cmap.get(ord("n"))
        total += hmtx[g][0]
    return total * size / upm


def wrap_px(text, size, maxw, bold=False):
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = f"{cur} {w}" if cur else w
        if cur and tw(cand, size, bold) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines
