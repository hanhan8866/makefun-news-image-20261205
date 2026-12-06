"""Build the runtime atlas using the bundled DejaVu glyph masks."""

import base64
import json
import sys
import zlib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import stories

WIDTH = 1024
PAD = 2


def characters_by_style():
    groups = (
        ("serif46", (stories.MASTHEAD,)),
        ("serif52", stories.LEAD),
        ("serif28", stories.GAMBIA),
        ("bold25", (*stories.PAKISTAN, *stories.UKRAINE, *stories.DOHA)),
        ("bold20", (stories.DATE,)),
        ("sans24", (stories.LEAD_DECK,)),
        ("narrow24", tuple(line for brief in stories.BRIEFS for line in brief[:2])),
        ("narrow22", stories.GAMBIA_DECK),
        ("narrow18", ("0123456789 STORIES  /  WORLD BRIEFING",)),
        ("narrow14", (stories.FOOTER,)),
    )
    chars = defaultdict(set)
    for style, lines in groups:
        chars[style].update("".join(lines))
    return sorted(f"{style}|{ch}" for style, group in chars.items() for ch in group)


def build_atlas(fonts):
    keys = characters_by_style()
    masks = json.loads(zlib.decompress((fonts / "glyph-masks.json.zlib").read_bytes()))
    missing = set(keys) - masks.keys()
    if missing:
        raise ValueError(f"Missing glyph masks: {', '.join(sorted(missing))}")
    x = y = shelf = 0
    placements = {}
    for key in keys:
        w, h, advance, offset_x, offset_y, _ = masks[key]
        if not w or not h:
            placements[key] = [0, 0, 0, 0, advance, offset_x, offset_y]
            continue
        if x + w + PAD > WIDTH:
            x = 0
            y += shelf + PAD
            shelf = 0
        placements[key] = [x, y, w, h, advance, offset_x, offset_y]
        x += w + PAD
        shelf = max(shelf, h)
    height = y + shelf + PAD
    bitmap = bytearray(WIDTH * height)
    for key, (x, y, w, h, *_metrics) in placements.items():
        mask = base64.b64decode(masks[key][-1], validate=True)
        if len(mask) != w * h:
            raise ValueError(f"Incorrect bitmap size for {key}")
        for row in range(h):
            offset = (y + row) * WIDTH + x
            bitmap[offset:offset + w] = mask[row * w:(row + 1) * w]
    payload = {
        "atlas_w": WIDTH,
        "atlas_h": height,
        "glyphs": placements,
        "bitmap": base64.b64encode(zlib.compress(bitmap, 9)).decode("ascii"),
    }
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    out = fonts / "front-page-atlas.json.zlib"
    out.write_bytes(zlib.compress(raw, 9))
    print(f"{len(keys)} glyphs in {WIDTH}×{height} atlas: {out.stat().st_size} bytes")


if __name__ == "__main__":
    build_atlas(ROOT / "fonts")
