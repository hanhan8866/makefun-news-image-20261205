#!/usr/bin/env python3
"""World news front page for Saturday, 5 December 2026.

Draws the whole page in pure Python (standard library only) from a
pre-rendered glyph atlas (fonts/front-page-atlas.json.zlib) and writes a
deterministic 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (or /output).

Layout (1024 tall): masthead 100 / Fujian 155 / Reko Diq 110 /
Gambia 435 / bottom strip 224. Ivory paper, near-black ink, one cobalt
accent used only as a vertical band behind the Gambia voting drum.
"""
import base64
import json
import math
import os
import struct
import zlib

W, H = 1024, 1024

IVORY = (247, 242, 231)
INK = (26, 26, 26)
COBALT = (0, 71, 171)
METAL = (184, 184, 184)
METAL_DARK = (122, 122, 122)
METAL_LIGHT = (222, 222, 222)
TUBE_DARK = (26, 26, 26)

ATLAS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "fonts", "front-page-atlas.json.zlib")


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

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w - 1, x1); y1 = min(self.h - 1, y1)
        r, g, b = color
        for y in range(y0, y1 + 1):
            base = (y * self.w + x0) * 3
            for x in range(x0, x1 + 1):
                i = base + (x - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def blend_rect(self, x0, y0, x1, y1, color, alpha):
        """Fill with a constant alpha (0..255) over the existing pixels."""
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w - 1, x1); y1 = min(self.h - 1, y1)
        r, g, b = color
        inv = 255 - alpha
        for y in range(y0, y1 + 1):
            base = (y * self.w + x0) * 3
            for x in range(x0, x1 + 1):
                i = base + (x - x0) * 3
                self.px[i] = (alpha * r + inv * self.px[i]) // 255
                self.px[i + 1] = (alpha * g + inv * self.px[i + 1]) // 255
                self.px[i + 2] = (alpha * b + inv * self.px[i + 2]) // 255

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
            if g is not None:
                total += g[4]
        return total

    def draw_text(self, atlas, style, x, baseline, text, color):
        """Draw text at integer baseline; x may be float (advances accumulate
        in float, each glyph is placed at its rounded position)."""
        cx = float(x)
        for ch in text:
            g = atlas["glyphs"].get(style + "|" + ch)
            if g is None:
                continue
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

    def draw_text_centered(self, atlas, style, cx, baseline, text, color):
        w = self.text_width(atlas, style, text)
        self.draw_text(atlas, style, cx - w / 2.0, baseline, text, color)


# ----------------------------------------------------------------------
# Gambia illustration: a neutral metal voting drum with the short tube on
# top, a glass marble above the tube opening, and a solid vertical
# cobalt-blue band behind the drum. Handless by design: the marble and
# the tube are drawn cleanly, with clear space between them.
# ----------------------------------------------------------------------

def draw_gambia_illustration(cv):
    # Illustration area: x 388..988, y 365..800. The drum assembly is
    # centred on the illustration area (centre x = 688).
    # Cobalt band: 20% of the illustration width, centred behind the drum.
    cv.fill_rect(628, 365, 748, 800, COBALT)

    drum_cx = 688
    drum_rx = 150
    lid_cy = 600
    lid_ry = 16
    bot_cy = 782

    # --- drum body: per-column shading, taller at the centre -----------
    # (cylinder: the lid's front edge and the bottom rim are ellipses
    # with the same ry, so the side height is constant).
    for x in range(drum_cx - drum_rx, drum_cx + drum_rx + 1):
        t = (x - drum_cx) / drum_rx
        s = math.sqrt(max(0.0, 1.0 - t * t))
        y_top = int(round(lid_cy + lid_ry * s))
        y_bot = int(round(bot_cy + lid_ry * s))
        nx = (x - (drum_cx - drum_rx)) / (2.0 * drum_rx)
        # Light from the left: highlight left of centre, darker edges.
        f = 0.55 + 0.45 * math.exp(-(((nx - 0.32) / 0.38) ** 2))
        base = int(round(METAL[0] * f))
        for y in range(y_top, y_bot + 1):
            shade = base
            # Two rolled hoops around the drum, following its curvature.
            if (abs(y - round(670 + lid_ry * s)) <= 1
                    or abs(y - round(735 + lid_ry * s)) <= 1):
                shade = int(round(shade * 0.78))
            i = (y * cv.w + x) * 3
            cv.px[i] = shade
            cv.px[i + 1] = shade
            cv.px[i + 2] = shade

    # --- lid: full ellipse, slightly darker than the body --------------
    cv.fill_ellipse(drum_cx, lid_cy, drum_rx, lid_ry,
                    (int(METAL[0] * 0.82),) * 3)
    # Lid rim: thin darker outline along the lid's front edge.
    for x in range(drum_cx - drum_rx, drum_cx + drum_rx + 1):
        t = (x - drum_cx) / drum_rx
        s = math.sqrt(max(0.0, 1.0 - t * t))
        y = int(round(lid_cy + lid_ry * s))
        cv.set(x, y, METAL_DARK)
        cv.set(x, y - 1, METAL_DARK)

    # --- tube: short vertical pipe on the lid, opening facing up -------
    tube_x0, tube_x1 = 666, 710
    tube_top = 500
    cv.fill_rect(tube_x0, tube_top, tube_x1, lid_cy, (150, 150, 150))
    cv.fill_rect(tube_x0, tube_top, tube_x0 + 5, lid_cy, METAL_LIGHT)
    cv.fill_rect(tube_x1 - 5, tube_top, tube_x1, lid_cy, METAL_DARK)
    # Tube opening: dark ellipse (the hole the marble drops into).
    cv.fill_ellipse(drum_cx, tube_top, 22, 7, TUBE_DARK)
    cv.fill_ellipse(drum_cx, tube_top, 16, 4, (8, 8, 8))

    # --- glass marble: above the tube, clear space below it ------------
    marble_cx, marble_cy, marble_r = drum_cx, 425, 32
    for y in range(marble_cy - marble_r, marble_cy + marble_r + 1):
        for x in range(marble_cx - marble_r, marble_cx + marble_r + 1):
            dx = (x - marble_cx) / marble_r
            dy = (y - marble_cy) / marble_r
            d2 = dx * dx + dy * dy
            if d2 > 1.0:
                continue
            d = math.sqrt(d2)
            # Pale glass: deeper blue toward the rim, near-white at centre.
            t = d ** 1.4
            r = int(round(235 + (150 - 235) * t))
            g = int(round(242 + (190 - 242) * t))
            b = int(round(250 + (225 - 250) * t))
            # White highlight, up-left of centre.
            hx, hy = (x - (marble_cx - 12)) / 11.0, (y - (marble_cy - 13)) / 11.0
            hd = hx * hx + hy * hy
            if hd < 1.0:
                k = 1.0 - hd
                r = int(round(r + (255 - r) * k * 0.9))
                g = int(round(g + (255 - g) * k * 0.9))
                b = int(round(b + (255 - b) * k * 0.9))
            # Rim darkening for definition against the ivory.
            if d > 0.93:
                r = int(round(r * 0.72))
                g = int(round(g * 0.78))
                b = int(round(b * 0.85))
            i = (y * cv.w + x) * 3
            cv.px[i], cv.px[i + 1], cv.px[i + 2] = r, g, b


# ----------------------------------------------------------------------
# Page composition. All text is the settled copy, in the settled order.
# ----------------------------------------------------------------------

MARGIN = 36
RIGHT = W - MARGIN


def rule(cv, y):
    cv.fill_rect(MARGIN, y, RIGHT, y + 1, INK)


def build_page(atlas):
    cv = Canvas(W, H, IVORY)

    # --- masthead block (0..100) ---------------------------------------
    cv.draw_text_centered(atlas, "serif58", W / 2, 50,
                          "THE WORLD EDITION", INK)
    # Date as a separate high-contrast line: black band, ivory type.
    cv.fill_rect(0, 60, W - 1, 97, INK)
    cv.draw_text_centered(atlas, "sans30", W / 2, 88,
                          "SATURDAY, 5 DECEMBER 2026", IVORY)
    rule(cv, 100)

    # --- Fujian, the lead (100..255): largest type, no red -------------
    cv.draw_text(atlas, "sans54", MARGIN, 158,
                 "China tunnel fire toll", INK)
    cv.draw_text(atlas, "sans54", MARGIN, 216, "rises to 26", INK)
    cv.draw_text(atlas, "sans28", MARGIN, 247,
                 "A truck caught fire in Ningde, Fujian.", INK)
    rule(cv, 255)

    # --- Reko Diq (255..365) -------------------------------------------
    cv.draw_text(atlas, "sans36", MARGIN, 302,
                 "Hostages held at Pakistan's Reko Diq mine", INK)
    cv.draw_text(atlas, "sans28", MARGIN, 344,
                 "Rescue operation underway in Balochistan.", INK)
    rule(cv, 365)

    # --- The Gambia (365..800) -----------------------------------------
    # Left column: headline (38px) above deck (28px), aligned with the
    # marble and tube of the illustration on the right.
    cv.draw_text(atlas, "sans38", MARGIN, 415, "The Gambia", INK)
    cv.draw_text(atlas, "sans38", MARGIN, 461, "votes for", INK)
    cv.draw_text(atlas, "sans38", MARGIN, 507, "president", INK)
    cv.draw_text(atlas, "sans28", MARGIN, 560,
                 "Voters cast marbles as", INK)
    cv.draw_text(atlas, "sans28", MARGIN, 594,
                 "Adama Barrow seeks a", INK)
    cv.draw_text(atlas, "sans28", MARGIN, 628, "third term.", INK)
    draw_gambia_illustration(cv)
    rule(cv, 800)

    # --- bottom strip (800..1024): two stories side by side ------------
    cv.fill_rect(512, 812, 513, 1012, INK)
    cv.draw_text(atlas, "sans34", MARGIN, 862, "Russian strikes kill", INK)
    cv.draw_text(atlas, "sans34", MARGIN, 903, "four in Ukraine", INK)
    cv.draw_text(atlas, "sans28", MARGIN, 948,
                 "Kyiv and the Kaniv dam", INK)
    cv.draw_text(atlas, "sans28", MARGIN, 982, "were targeted.", INK)
    cv.draw_text(atlas, "sans34", 536, 862, "MI6 chief urges", INK)
    cv.draw_text(atlas, "sans34", 536, 903, "independent AI testing", INK)
    cv.draw_text(atlas, "sans28", 536, 948,
                 "At the Doha Forum in Qatar.", INK)
    rule(cv, 1018)

    return cv


def main():
    atlas = load_atlas(ATLAS_PATH)
    cv = build_page(atlas)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, W, H, cv.px)
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
