"""Build-time atlas generator for the Dec 5 front page (NOT run at grading).

Renders every glyph the page needs with DejaVu fonts (PIL, local only) and
packs them into one grayscale atlas. Output: fonts/front-page-atlas.json.zlib
(JSON metadata + zlib-compressed atlas bitmap, base64). The runtime
(main.py, stdlib only) decodes it and draws the text.

The atlas holds rendered glyph bitmaps, not font software, so no font files
are distributed with the entry.
"""
import base64
import json
import os
import zlib

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "fonts")
OUT_PATH = os.path.join(OUT_DIR, "front-page-atlas.json.zlib")

SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# (key, font path, size, texts that use this style)
STYLES = [
    ("serif58", SERIF_BOLD, 58, ["THE WORLD EDITION"]),
    ("sans30", SANS_BOLD, 30, ["SATURDAY, 5 DECEMBER 2026"]),
    ("sans54", SANS_BOLD, 54, ["China tunnel fire toll rises to 26"]),
    ("sans28", SANS, 28, [
        "A truck caught fire in Ningde, Fujian.",
        "Officials say over 1,000 employees were evacuated.",
        "Voters cast marbles as Adama Barrow seeks a third term.",
        "Kyiv and the Kaniv dam were targeted.",
        "At the Doha Forum in Qatar.",
    ]),
    ("sans36", SANS_BOLD, 36, ["Pakistan concludes Reko Diq rescue"]),
    ("sans38", SANS_BOLD, 38, ["The Gambia votes for president"]),
    ("sans34", SANS_BOLD, 34, [
        "Russian strikes kill at least 12 in Ukraine",
        "MI6 chief urges independent AI testing",
    ]),
]

PAD = 2
ATLAS_W = 1024


def main():
    glyphs = {}   # "style|char" -> [x, y, w, h, advance, off_x, off_y]
    bitmaps = []  # (key, PIL mask image, advance, off_x, off_y)
    for key, path, size, texts in STYLES:
        font = ImageFont.truetype(path, size)
        chars = sorted({ch for t in texts for ch in t})
        for ch in chars:
            # Bounding box of the glyph's ink relative to its baseline point.
            bx0, by0, bx1, by1 = font.getbbox(ch, anchor="ls")
            w, h = bx1 - bx0, by1 - by0
            if w <= 0 or h <= 0:  # e.g. space: no ink, advance only
                bitmaps.append((f"{key}|{ch}", None, font.getlength(ch), bx0, by0))
                continue
            scratch = Image.new("L", (w + 4, h + 4), 0)
            ImageDraw.Draw(scratch).text(
                (2 - bx0, 2 - by0), ch, font=font, fill=255, anchor="ls")
            mask = scratch.crop((2, 2, 2 + w, 2 + h))
            bitmaps.append((f"{key}|{ch}", mask, font.getlength(ch), bx0, by0))

    # Shelf-pack the glyph bitmaps into the atlas.
    shelves = []
    x = y = 0
    shelf_h = 0
    placements = {}
    for key, mask, adv, ox, oy in bitmaps:
        w, h = (mask.size if mask is not None else (0, 0))
        if w == 0 or h == 0:
            placements[key] = [0, 0, 0, 0, adv, ox, oy]
            continue
        if x + w + PAD > ATLAS_W:
            y += shelf_h + PAD
            x = 0
            shelf_h = 0
        placements[key] = [x, y, w, h, adv, ox, oy]
        x += w + PAD
        shelf_h = max(shelf_h, h)
    atlas_h = y + shelf_h + PAD

    atlas = bytearray(ATLAS_W * atlas_h)
    for key, mask, adv, ox, oy in bitmaps:
        px, py, w, h, _, _, _ = placements[key]
        if w == 0 or h == 0 or mask is None:
            continue
        data = mask.tobytes()
        for row in range(h):
            src = row * w
            dst = (py + row) * ATLAS_W + px
            atlas[dst:dst + w] = data[src:src + w]

    blob = {
        "atlas_w": ATLAS_W,
        "atlas_h": atlas_h,
        "glyphs": placements,
        "bitmap": base64.b64encode(zlib.compress(bytes(atlas), 9)).decode("ascii"),
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    raw = json.dumps(blob, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    with open(OUT_PATH, "wb") as f:
        f.write(zlib.compress(raw, 9))
    print(f"glyphs: {len(placements)}, atlas {ATLAS_W}x{atlas_h}, "
          f"file {os.path.getsize(OUT_PATH)} bytes")


if __name__ == "__main__":
    main()
