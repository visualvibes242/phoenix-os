#!/usr/bin/env python3
"""Génère les images (XPM) du thème de fenêtres xfwm4 « Phoenix ».

xfwm4 a besoin d'images pour la barre de titre, les bordures et les boutons :
un dossier ne contenant que `themerc` n'est pas un thème utilisable. Ce
générateur écrit tout le jeu à partir de la palette Phoenix, sans dépendance
(Python 3 standard). Usage : gen-xfwm4-theme.py DOSSIER_DU_THEME
"""
import math
import os
import sys

# Palette officielle Phoenix.
BG = (0x20, 0x26, 0x30)         # surface
BORDER_ACTIVE = (0x3A, 0x45, 0x52)
BORDER_INACTIVE = (0x30, 0x3B, 0x49)
GLYPH_ACTIVE = (0xE8, 0xED, 0xF3)
GLYPH_INACTIVE = (0x8B, 0x96, 0xA3)
HOVER = (0x30, 0x3B, 0x49)      # surface élevée
PRESSED = (0x3A, 0x45, 0x52)
ACCENT = (0xF0, 0x8A, 0x36)     # orange Phoenix
ACCENT_PRESSED = (0xD9, 0x77, 0x2B)
ON_ACCENT = (0x15, 0x19, 0x1F)

TITLE_H = 28
BTN = 24
SIDE_W = 4
BOTTOM_H = 5
TOP_R = 10
BOTTOM_R = 5
SS = 4  # sur-échantillonnage pour lisser les glyphes


def write_xpm(path, pixels):
    """pixels : liste de lignes ; chaque pixel est un tuple RGB ou None (transparent)."""
    h, w = len(pixels), len(pixels[0])
    colors = []
    for row in pixels:
        for p in row:
            if p not in colors:
                colors.append(p)
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    codes = {}
    for i, c in enumerate(colors):
        codes[c] = alphabet[i // len(alphabet)] + alphabet[i % len(alphabet)]
    name = os.path.splitext(os.path.basename(path))[0].replace("-", "_")
    lines = ["/* XPM */", "static char *%s[] = {" % name,
             '"%d %d %d 2",' % (w, h, len(colors))]
    for c in colors:
        spec = "None" if c is None else "#%02X%02X%02X" % c
        lines.append('"%s c %s",' % (codes[c], spec))
    for y, row in enumerate(pixels):
        end = "," if y < h - 1 else ""
        lines.append('"%s"%s' % ("".join(codes[p] for p in row), end))
    lines.append("};")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def grid(w, h, fn):
    return [[fn(x, y) for x in range(w)] for y in range(h)]


# ----------------------------------------------------------- cadre et titre
def top_corner(border, left):
    r = TOP_R
    def px(x, y):
        xx = x if left else (r - 1 - x)       # miroir pour le coin droit
        if y < r:
            d = math.hypot(xx + 0.5 - r, y + 0.5 - r)
            if d > r:
                return None
            if d > r - 1:
                return border
            return BG
        return border if xx == 0 else BG
    return grid(r, TITLE_H, px)


def title_tile(border):
    return grid(4, TITLE_H, lambda x, y: border if y == 0 else BG)


def side(border, left):
    def px(x, y):
        edge = 0 if left else SIDE_W - 1
        return border if x == edge else BG
    return grid(SIDE_W, 4, px)


def bottom(border):
    return grid(4, BOTTOM_H, lambda x, y: border if y == BOTTOM_H - 1 else BG)


def bottom_corner(border, left):
    r = BOTTOM_R
    def px(x, y):
        xx = x if left else (r - 1 - x)
        d = math.hypot(xx + 0.5 - r, y + 0.5)
        if d > r:
            return None
        if d > r - 1:
            return border
        return BG
    return grid(r, BOTTOM_H, px)


# ------------------------------------------------------------------ glyphes
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def stroke(points, width):
    """Couverture d'une polyligne ouverte de largeur donnée."""
    half = width / 2.0
    def inside(x, y):
        return any(seg_dist(x, y, *points[i], *points[i + 1]) <= half
                   for i in range(len(points) - 1))
    return inside


def union(*shapes):
    return lambda x, y: any(s(x, y) for s in shapes)


def rect_outline(x0, y0, x1, y1, width):
    return stroke([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], width)


def circle(cx, cy, r, ring=None):
    def inside(x, y):
        d = math.hypot(x - cx, y - cy)
        return d <= r and (ring is None or d >= r - ring)
    return inside


GLYPHS = {
    "close": union(stroke([(7.5, 7.5), (16.5, 16.5)], 2), stroke([(16.5, 7.5), (7.5, 16.5)], 2)),
    "maximize": rect_outline(7.5, 7.5, 16.5, 16.5, 2),
    "maximize-toggled": union(rect_outline(6.5, 9.5, 14.5, 17.5, 2),
                              stroke([(9.5, 6.5), (17.5, 6.5), (17.5, 14.5)], 2)),
    "hide": stroke([(7, 15.5), (17, 15.5)], 2),
    "shade": stroke([(7, 8.5), (17, 8.5)], 2),
    "shade-toggled": union(stroke([(7, 8.5), (17, 8.5)], 2), stroke([(7, 14.5), (17, 14.5)], 2)),
    "stick": circle(12, 12, 5, ring=2),
    "stick-toggled": circle(12, 12, 5),
    "menu": union(stroke([(7, 8), (17, 8)], 2), stroke([(7, 12), (17, 12)], 2),
                  stroke([(7, 16), (17, 16)], 2)),
}


def mix(bg, fg, a):
    return tuple(int(round(bg[i] + (fg[i] - bg[i]) * a)) for i in range(3))


def rounded_square(x, y, lo=1.0, hi=23.0, r=5.0):
    cx = min(max(x, lo + r), hi - r)
    cy = min(max(y, lo + r), hi - r)
    return math.hypot(x - cx, y - cy) <= r


def button(shape, bg, fg, plate):
    def px(x, y):
        # Couverture du glyphe par sur-échantillonnage.
        hits = 0
        plate_hits = 0
        for sy in range(SS):
            for sx in range(SS):
                fx = x + (sx + 0.5) / SS
                fy = y + (sy + 0.5) / SS
                if shape(fx, fy):
                    hits += 1
                if plate and rounded_square(fx, fy):
                    plate_hits += 1
        base = mix(BG, plate, plate_hits / float(SS * SS)) if plate else BG
        return mix(base, fg, hits / float(SS * SS))
    return grid(BTN, BTN, px)


def main(out):
    os.makedirs(out, exist_ok=True)
    for state, border in (("active", BORDER_ACTIVE), ("inactive", BORDER_INACTIVE)):
        write_xpm("%s/top-left-%s.xpm" % (out, state), top_corner(border, True))
        write_xpm("%s/top-right-%s.xpm" % (out, state), top_corner(border, False))
        write_xpm("%s/left-%s.xpm" % (out, state), side(border, True))
        write_xpm("%s/right-%s.xpm" % (out, state), side(border, False))
        write_xpm("%s/bottom-%s.xpm" % (out, state), bottom(border))
        write_xpm("%s/bottom-left-%s.xpm" % (out, state), bottom_corner(border, True))
        write_xpm("%s/bottom-right-%s.xpm" % (out, state), bottom_corner(border, False))
        for n in range(1, 6):
            write_xpm("%s/title-%d-%s.xpm" % (out, n, state), title_tile(border))
    for name, shape in GLYPHS.items():
        for state, fg, plate in (("active", GLYPH_ACTIVE, None),
                                 ("inactive", GLYPH_INACTIVE, None),
                                 ("prelight", GLYPH_ACTIVE, HOVER),
                                 ("pressed", GLYPH_ACTIVE, PRESSED)):
            if name == "close" and state == "prelight":
                fg, plate = ON_ACCENT, ACCENT
            if name == "close" and state == "pressed":
                fg, plate = ON_ACCENT, ACCENT_PRESSED
            write_xpm("%s/%s-%s.xpm" % (out, name, state), button(shape, BG, fg, plate))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: gen-xfwm4-theme.py DOSSIER_DU_THEME")
    main(sys.argv[1])
