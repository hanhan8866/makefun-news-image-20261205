#!/usr/bin/env python3
"""Render The World Edition to a deterministic PNG using Python's standard library."""

import argparse
import base64
import json
import math
import os
import struct
import zlib
from pathlib import Path

from stories import (
    BASE_SCENES, BRIEFS, DATE, DOHA, EXTRA_SCENES, FOOTER,
    GAMBIA, GAMBIA_DECK, LEAD, LEAD_DECK, MASTHEAD, PAKISTAN, UKRAINE,
)

W = H = 1024
ROOT = Path(__file__).resolve().parent
ATLAS_PATH = ROOT / "fonts/front-page-atlas.json.zlib"

IVORY = (247, 242, 231)
INK = (24, 30, 39)
MUTED = (49, 58, 69)
RULE = (172, 170, 159)
COBALT = (26, 69, 151)
STEEL = (96, 111, 126)
SLATE = (47, 62, 82)
MIST = (211, 220, 224)
CLAY = (194, 107, 70)
SAND = (227, 193, 139)
MOSS = (88, 119, 104)


def load_atlas(path):
    with open(path, "rb") as f:
        blob = json.loads(zlib.decompress(f.read()).decode("utf-8"))
    bitmap = zlib.decompress(base64.b64decode(blob["bitmap"]))
    return {"w": blob["atlas_w"], "h": blob["atlas_h"],
            "glyphs": blob["glyphs"], "bitmap": bitmap}


def write_png(path, w, h, rgb):
    """Deterministic PNG: filter-None scanlines, zlib level 9, no ancillary
    chunks, so two runs write identical bytes."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


class Canvas:
    """RGB canvas as a flat bytearray with alpha-blend drawing helpers."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.px), 3):
            self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w - 1, x1); y1 = min(self.h - 1, y1)
        r, g, b = color
        for y in range(y0, y1 + 1):
            base = (y * self.w + x0) * 3
            for x in range(x0, x1 + 1):
                i = base + (x - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def fill_ellipse(self, cx, cy, rx, ry, color):
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            x0 = int(math.ceil(cx - dx))
            x1 = int(math.floor(cx + dx))
            self.fill_rect(x0, y, x1, y, color)

    def text_width(self, atlas, style, text):
        total = 0.0
        for ch in text:
            g = atlas["glyphs"].get(style + "|" + ch)
            if g is None:
                raise ValueError(f"Missing glyph for {style}: {ch!r}")
            total += g[4]
        return total

    def draw_text(self, atlas, style, x, baseline, text, color):
        """Draw text at integer baseline; x may be float (advances accumulate
        in float, each glyph is placed at its rounded position)."""
        cx = float(x)
        for ch in text:
            g = atlas["glyphs"].get(style + "|" + ch)
            if g is None:
                raise ValueError(f"Missing glyph for {style}: {ch!r}")
            gx, gy, gw, gh, adv, ox, oy = g
            if gw and gh:
                px = int(round(cx)) + int(ox)
                py = int(baseline) + int(oy)
                self._blend_glyph(atlas, px, py, gx, gy, gw, gh, color)
            cx += adv
        return cx - x

    def _blend_glyph(self, atlas, px, py, gx, gy, gw, gh, color):
        aw = atlas["w"]
        bmp = atlas["bitmap"]
        r, g, b = color
        for row in range(gh):
            y = py + row
            if y < 0 or y >= self.h:
                continue
            src = (gy + row) * aw + gx
            dst = (y * self.w + px) * 3
            for col in range(gw):
                x = px + col
                if x < 0 or x >= self.w:
                    continue
                a = bmp[src + col]
                if a == 0:
                    continue
                if a == 255:
                    i = dst + col * 3
                    self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b
                else:
                    i = dst + col * 3
                    inv = 255 - a
                    self.px[i] = (a * r + inv * self.px[i]) // 255
                    self.px[i + 1] = (a * g + inv * self.px[i + 1]) // 255
                    self.px[i + 2] = (a * b + inv * self.px[i + 2]) // 255


class Scene:
    """Draw an illustration in a local 100 × 100 coordinate system."""

    def __init__(self, canvas, x, y, w, h):
        self.canvas = canvas
        self.x, self.y, self.w, self.h = x, y, w, h

    def point(self, x, y):
        return self.x + round(x * self.w / 100), self.y + round(y * self.h / 100)

    def rect(self, x, y, right, bottom, color):
        self.canvas.fill_rect(*self.point(x, y), *self.point(right, bottom), color)

    def ellipse(self, x, y, rx, ry, color):
        self.canvas.fill_ellipse(*self.point(x, y), max(1, round(rx * self.w / 100)),
                                 max(1, round(ry * self.h / 100)), color)

    def poly(self, points, color):
        vertices = [self.point(x, y) for x, y in points]
        edges = list(zip(vertices, vertices[1:] + vertices[:1]))
        for y in range(min(v[1] for v in vertices), max(v[1] for v in vertices)):
            intersections = []
            for (x0, y0), (x1, y1) in edges:
                if min(y0, y1) <= y < max(y0, y1):
                    intersections.append(x0 + (x1 - x0) * (y - y0) / (y1 - y0))
            intersections.sort()
            for left, right in zip(intersections[::2], intersections[1::2]):
                self.canvas.fill_rect(round(left), y, round(right), y, color)


def ballot(s):
    s.rect(44, 4, 78, 88, COBALT)
    s.rect(18, 53, 84, 87, STEEL)
    s.rect(24, 53, 47, 87, (161, 170, 180))
    s.ellipse(51, 87, 33, 9, STEEL)
    s.ellipse(51, 53, 33, 10, MIST)
    s.rect(19, 65, 83, 67, SLATE)
    s.rect(19, 77, 83, 79, SLATE)
    s.rect(45, 34, 57, 53, STEEL)
    s.rect(45, 34, 48, 53, MIST)
    s.ellipse(51, 34, 6, 3, INK)
    s.ellipse(51, 17, 8, 7, (170, 207, 231))
    s.ellipse(49, 15, 3, 2, (239, 249, 253))


def tunnel(s):
    # Rounded road tunnel with a center line and fire-lit truck.
    s.rect(0, 9, 100, 93, MIST)
    s.poly([(0, 62), (27, 21), (51, 9), (100, 58), (100, 92), (0, 92)], SAND)
    s.ellipse(51, 54, 37, 29, IVORY)
    s.rect(14, 54, 88, 91, IVORY)
    s.ellipse(51, 55, 28, 23, SLATE)
    s.rect(23, 55, 79, 91, SLATE)
    s.poly([(36, 73), (68, 73), (96, 92), (7, 92)], INK)
    s.poly([(50, 81), (54, 81), (57, 92), (48, 92)], IVORY)
    s.rect(31, 61, 53, 73, CLAY)
    s.rect(51, 65, 60, 73, SAND)
    s.ellipse(36, 73, 3, 3, INK)
    s.ellipse(54, 73, 3, 3, INK)
    s.poly([(34, 60), (38, 50), (40, 56), (45, 43), (49, 59)], (224, 144, 53))


def mine(s):
    # Open-pit benches and a mine headframe distinguish this from the highway arch.
    s.rect(0, 0, 100, 100, MIST)
    s.poly([(0, 58), (24, 39), (38, 59), (65, 35), (100, 53), (100, 100), (0, 100)], SAND)
    s.rect(0, 68, 100, 74, CLAY)
    s.rect(19, 78, 100, 84, CLAY)
    s.rect(43, 90, 100, 95, CLAY)
    s.poly([(56, 69), (66, 18), (72, 18), (64, 69)], SLATE)
    s.poly([(83, 69), (70, 18), (76, 18), (91, 69)], SLATE)
    s.rect(61, 14, 80, 20, SLATE)
    s.ellipse(71, 15, 8, 10, STEEL)
    s.rect(68, 25, 72, 65, SLATE)


def sampler(s):
    s.rect(1, 2, 100, 94, SLATE)
    s.poly([(0, 83), (24, 63), (44, 71), (65, 57), (88, 68), (100, 63), (100, 95), (0, 95)], STEEL)
    s.rect(36, 17, 62, 43, SAND)
    s.rect(9, 21, 36, 35, (116, 157, 210))
    s.rect(62, 21, 90, 35, (116, 157, 210))
    s.rect(47, 41, 51, 63, IVORY)
    s.ellipse(49, 64, 5, 4, IVORY)


def factory(s):
    s.rect(0, 2, 100, 95, MIST)
    s.rect(72, 9, 81, 55, STEEL)
    s.rect(88, 2, 96, 60, SLATE)
    s.poly([(4, 50), (28, 29), (28, 50), (52, 29), (52, 50), (74, 29), (74, 50), (98, 50), (98, 95), (4, 95)], SLATE)
    for x in (12, 30, 48, 66):
        s.rect(x, 62, x + 9, 72, SAND)
    s.rect(80, 69, 91, 94, MIST)


def race(s):
    s.rect(0, 66, 100, 96, STEEL)
    s.rect(5, 78, 20, 82, IVORY)
    s.rect(74, 78, 95, 82, IVORY)
    s.poly([(8, 61), (25, 58), (36, 43), (52, 41), (60, 53), (90, 58), (97, 65), (93, 72), (9, 72)], CLAY)
    s.rect(15, 45, 23, 61, SLATE)
    s.rect(6, 44, 30, 50, SLATE)
    s.ellipse(28, 70, 11, 13, INK)
    s.ellipse(77, 70, 11, 13, INK)
    s.ellipse(28, 70, 4, 5, MIST)
    s.ellipse(77, 70, 4, 5, MIST)


def road(s):
    s.rect(0, 0, 100, 95, MIST)
    s.poly([(0, 54), (37, 8), (69, 58), (100, 31), (100, 96), (0, 96)], MOSS)
    s.poly([(7, 82), (45, 61), (86, 59), (82, 67), (50, 70), (32, 95), (0, 95)], SLATE)
    s.poly([(37, 26), (53, 44), (58, 62), (75, 78), (66, 88), (52, 79), (42, 76)], SAND)
    s.rect(17, 69, 36, 73, CLAY)


def oil(s):
    s.rect(6, 2, 98, 96, SAND)
    s.rect(26, 15, 73, 82, SLATE)
    s.ellipse(50, 82, 24, 9, SLATE)
    s.ellipse(50, 15, 24, 10, STEEL)
    s.rect(28, 33, 71, 37, MIST)
    s.rect(28, 65, 71, 69, MIST)
    s.poly([(50, 38), (59, 53), (56, 59), (45, 59), (41, 53)], SAND)


def football(s):
    s.rect(0, 2, 100, 96, MOSS)
    s.rect(5, 8, 95, 89, IVORY)
    s.rect(8, 12, 92, 85, MOSS)
    s.rect(48, 10, 52, 88, IVORY)
    s.ellipse(50, 48, 13, 16, IVORY)
    s.ellipse(50, 48, 9, 11, MOSS)
    s.rect(8, 30, 25, 68, IVORY)
    s.rect(8, 35, 21, 63, MOSS)
    s.rect(75, 30, 92, 68, IVORY)
    s.rect(79, 35, 92, 63, MOSS)


SCENES = {
    "ballot": ballot, "tunnel": tunnel, "mine": mine,
    "sampler": sampler, "factory": factory, "race": race,
    "road": road, "oil": oil, "football": football,
}


def set_line(cv, atlas, style, text, x, baseline, right, color=INK):
    advance = cv.text_width(atlas, style, text)
    if x + math.ceil(advance) + 1 > right:
        raise ValueError(f"{style} overflows by {x + math.ceil(advance) + 1 - right}px: {text}")
    cv.draw_text(atlas, style, x, baseline, text, color)


def set_lines(cv, atlas, style, lines, x, baseline, right, leading, color=INK):
    for index, line in enumerate(lines):
        set_line(cv, atlas, style, line, x, baseline + index * leading, right, color)


def anchors(cv, atlas, dense):
    end = 320 if dense else 380
    split = end - 93
    cv.fill_rect(32, 80, 991, 82, COBALT)
    cv.fill_rect(624, 98, 625, end - 18, RULE)
    cv.fill_rect(32, split, 607, split, RULE)
    cv.fill_rect(327, split + 13, 328, end - 17, RULE)
    cv.fill_rect(647, split, 991, split, RULE)

    lead_y = 143 if dense else 157
    set_lines(cv, atlas, "serif52", LEAD, 32, lead_y, 541, 54)
    if not dense:
        set_line(cv, atlas, "sans24", LEAD_DECK, 34, 250, 602, MUTED)
    tunnel(Scene(cv, 546, 114, 61, 72 if dense else 90))

    set_lines(cv, atlas, "bold25", PAKISTAN, 34, split + 34, 282, 29)
    mine(Scene(cv, 287, split + 13, 31, 55))
    set_lines(cv, atlas, "bold25", UKRAINE, 337, split + 34, 618, 29)
    set_lines(cv, atlas, "bold25", DOHA, 647, split + 34, 992, 29)

    gambia_y = 116 if dense else 138
    gambia_leading = 27 if dense else 30
    gambia_deck_y = gambia_y + (83 if dense else 79)
    set_lines(cv, atlas, "serif28", GAMBIA, 647, gambia_y, 843, gambia_leading)
    set_lines(cv, atlas, "narrow22", GAMBIA_DECK, 647, gambia_deck_y, 872, 21, MUTED)
    ballot(Scene(cv, 852, 93 if dense else 98, 139, 128 if dense else 174))
    cv.fill_rect(32, end - 3, 991, end - 1, INK)


def briefs(cv, atlas, story_count, pictures):
    dense = story_count > 23
    top, height, rows = (320, 680, 8) if dense else (380, 600, 6)
    step = height // rows
    # 32px outer margins, 16px gutters, and about 309px per column.
    columns = ((32, 341), (357, 667), (683, 992))
    for div in (349, 675):
        cv.fill_rect(div, top + 8, div, top + height - 8, RULE)

    illustrated = BASE_SCENES | (EXTRA_SCENES if pictures == 9 else frozenset())
    for index, (line1, line2, art) in enumerate(BRIEFS[:story_count - 5]):
        row, col = divmod(index, 3)
        left, right = columns[col]
        y = top + row * step
        cv.fill_rect(left, y + 3, right - 1, y + 3, RULE)
        # Art occupies a measured strip alongside the first line. The second
        # line has the full width below it and remains at the same baseline.
        first_right = right - 4
        if art in illustrated:
            SCENES[art](Scene(cv, right - 56, y + 7, 52, 28))
            first_right = right - 63
        first_baseline = y + (34 if dense else 40)
        set_line(cv, atlas, "narrow24", line1, left + 2, first_baseline, first_right)
        set_line(cv, atlas, "narrow24", line2, left + 2, first_baseline + 28, right - 4, MUTED)
    assert story_count - 5 <= rows * len(columns)


def build_page(atlas, story_count, pictures):
    cv = Canvas(W, H, IVORY)
    cv.fill_rect(0, 0, W - 1, 79, INK)
    set_line(cv, atlas, "serif46", MASTHEAD, 31, 55, 654, IVORY)
    cv.fill_rect(655, 19, 656, 62, (100, 119, 149))
    set_line(cv, atlas, "bold20", DATE, 675, 35, 994, IVORY)
    set_line(cv, atlas, "narrow18", f"{story_count} STORIES  /  WORLD BRIEFING",
             675, 61, 994, (202, 216, 233))
    anchors(cv, atlas, story_count > 23)
    briefs(cv, atlas, story_count, pictures)
    footer = 1000 if story_count > 23 else 980
    cv.fill_rect(32, footer, 991, footer + 1, INK)
    set_line(cv, atlas, "narrow14", FOOTER, 33, footer + 17, 991, MUTED)
    return cv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stories", choices=range(20, 29), type=int, default=28)
    parser.add_argument("--pictures", choices=(6, 9), type=int, default=6)
    args = parser.parse_args()
    atlas = load_atlas(ATLAS_PATH)
    page = build_page(atlas, args.stories, args.pictures)
    destination = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / "entry.png"
    size = write_png(path, W, H, page.px)
    if size > 900 * 1024:
        raise ValueError(f"PNG exceeds the 900 KiB target: {size} bytes")
    print(f"{path}: {size} bytes, {W}×{H}")


if __name__ == "__main__":
    main()
